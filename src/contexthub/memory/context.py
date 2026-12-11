"""One eligibility and context assembly path for applications and evaluations."""

from dataclasses import dataclass, replace
import json

from .contracts import material, split_ref
from .public import MemoryContextItem, MemoryContextResult
from .retriever import answer_purpose


class ContextBudgetError(ValueError):
    pass


def answer_context(materials, purpose):
    if purpose in ("answer", "policy"):
        result = {
            "purpose": purpose,
            "memories": [
                {"text": m["text"], "type": "fact"}
                for m in materials
                if m["status"] == "fresh" and m["type"] == "fact"
            ],
        }
        result["conditional_rules"] = [
            {"text": m["text"], **({"affected_fact_states": m["affected_fact_states"]}
                                  if "affected_fact_states" in m else {})}
            for m in materials
            if m["status"] == "fresh" and m["type"] == "rule"
        ]
        return result
    return {
        "purpose": purpose,
        "time_note": "Dates in statement text are fact-time evidence. created_in_session and timestamp only describe ingestion order, not effective dates.",
        "memories": [
            {k: v for k, v in m.items() if k not in ("ref", "basis_refs")}
            for m in materials
        ],
    }


@dataclass
class ContextSelection:
    mode: str
    materials: list[dict]
    rendered: str
    budget_exhausted: bool = False


class ContextBuilder:
    def __init__(self, store, retriever, *, selector=None):
        self.store, self.retriever = store, retriever
        self.selector = selector

    async def rule_states(self, hits, context):
        """Carry existing stale endpoint state, not extra retrieved assertions.

        A fresh rule can mention an obsolete value. Keep the rule and its text,
        but expose the maintained fact's status to both selection and answering.
        Only direct affected endpoints are read; no search or graph traversal.
        """
        ids = {uid for hit in hits if hit.memory["type"] == "rule"
               for uid in hit.memory["affected_matter_ids"]}
        if not ids:
            return hits
        rows = await self.store.current_rows(
            context.trace, ids, through_session=context.session_seq,
        )
        stale = {row["memory_id"]: row for row in rows
                 if row["type"] == "fact" and row["accepted"]
                 and row["status"] == "stale" and not row["invalidated"]}
        result = []
        for hit in hits:
            states = [
                {"text": stale[uid]["text"], "status": "stale",
                 "status_reason": stale[uid]["status_reason"]}
                for uid in hit.memory["affected_matter_ids"] if uid in stale
            ] if hit.memory["type"] == "rule" else []
            result.append(replace(hit, memory={**hit.memory, "affected_fact_states": states})
                          if states else hit)
        return result

    async def build(self, query, ctx, *, mode, max_chars, reader_prompt, as_of):
        selection = await self.select(query, ctx, mode=mode, max_chars=max_chars)
        return await self.result(selection, ctx)

    async def select(self, question, context, *, mode="auto", max_chars=None):
        purpose = answer_purpose(question) if mode == "auto" else mode
        if purpose not in ("answer", "policy", "history"):
            raise ValueError("invalid context mode")
        if max_chars is not None and max_chars < 1:
            raise ContextBudgetError("positive character budget required")

        def render(items):
            return json.dumps(
                answer_context(items, purpose), default=str, ensure_ascii=False
            )

        materials, exhausted = [], False
        rendered = render(materials)
        if max_chars is not None and len(rendered) > max_chars:
            raise ContextBudgetError(
                "context budget is smaller than the empty context envelope"
            )
        if context.session_seq:
            hits = await self.retriever.search(
                question,
                context,
                through_session=context.session_seq,
                purpose=purpose,
                **({"candidate_union": True} if self.selector else {}),
            )
            if purpose in ("answer", "policy"):
                hits = await self.rule_states(hits, context)
            if self.selector:
                hits = await self.selector.select(question, hits, context, purpose=purpose)
            for hit in hits:
                candidate = material(hit.memory)
                trial = render([*materials, candidate])
                if max_chars is not None and len(trial) > max_chars:
                    exhausted = True
                    break  # Preserve ranking and whole assertions, never cut a rule in half.
                materials.append(candidate)
                rendered = trial
        return ContextSelection(purpose, materials, rendered, exhausted)

    async def sources(self, scope, ref, cutoff):
        pending, seen, sessions, messages = [ref], set(), set(), set()
        while pending:
            current = pending.pop()
            if current in seen:
                continue
            seen.add(current)
            row = await self.store.read_ref(scope, current)
            if row is None or row["status"] == "deleted" or row["invalidated"]:
                continue
            if row["created_in_session"] > cutoff:
                continue
            if row["origin"] == "derived":
                pending.extend(row["basis_refs"])
            else:
                record = await self.store.sources(scope, *split_ref(current))
                if record:
                    sessions.update(s for s in record["session_seq"] if s <= cutoff)
                    messages.update((m["session_seq"], m["message_no"])
                                    for m in record["message_refs"] if m["session_seq"] <= cutoff)
        return sorted(sessions), [dict(session_seq=s, message_no=n) for s, n in sorted(messages)]

    async def source_sessions(self, scope, ref, cutoff):
        sessions, _ = await self.sources(scope, ref, cutoff)
        return sessions

    async def result(self, selection, context):
        items = []
        for m in selection.materials:
            sessions, messages = await self.sources(context.trace, m["ref"], context.session_seq)
            items.append(MemoryContextItem(
                **{k: m[k] for k in ("ref", "text", "type", "origin", "status",
                                     "temporal_scope", "basis_refs")},
                source_sessions=sessions, source_messages=messages,
            ))
        return MemoryContextResult(
            namespace=context.trace.namespace, sequence=context.session_seq,
            mode=selection.mode, context=selection.rendered,
            budget_exhausted=selection.budget_exhausted, items=items,
        )
