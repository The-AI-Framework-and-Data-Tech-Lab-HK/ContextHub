"""Judge evidence usefulness, then select unchanged memories under one budget."""

from itertools import islice

from contexthub.llm.jev_client import JEV_MODEL
from .contracts import ref_of


class JevContextSelector:
    MAX_ITEMS = 15
    MIN_USEFULNESS = 0.5
    LOOKUP_LIMIT = 6

    def __init__(self, client, *, retry, price=None, target_resolver=None):
        self.client, self.retry, self.price = client, retry, price
        self.target_resolver = target_resolver

    @staticmethod
    def usefulness(label):
        return {"type": "noul", "instructions": (
            "Apply state.policy to state.question and state.memories. "
            f"Does memory {label} provide useful evidence for answering "
            "the question, by itself or together with other supplied memories?"
        )}

    async def add_lookup(self, payload, labels, hits, retriever, context, purpose, lookup=None):
        state = payload["state"]
        hint = state["query_target"]
        by_ref = {ref_of(hit.memory): label for label, hit in labels.items()}
        basis = [m for target in hint["targets"] for m in target["basis"]]
        ranked_facts = (by_ref[ref_of(h.memory)] for h in hits if h.memory["type"] == "fact")
        # Keep the resolver's cited premises and a small retrieval-ranked sample.
        anchor_labels = dict.fromkeys([*basis, *islice(ranked_facts, self.MAX_ITEMS)])
        facts = {m: state["memories"][m]["text"] for m in anchor_labels}
        if lookup is None:
            plan = await self.target_resolver.plan_lookup(state["question"], hint, facts, context)
            found = await retriever.lookup_facts(
                plan.entity, plan.relation, context, purpose=purpose, limit=self.LOOKUP_LIMIT,
            ) if plan else []
        else:
            plan, found = await lookup(state, facts, labels)
        if plan is None:
            return {}, set()
        checks = {}
        added = []
        for hit in found:
            key = ref_of(hit.memory)
            label = by_ref.get(key)
            if label is None:
                label = f"M{len(labels) + 1}"
                labels[label] = hit
                by_ref[key] = label
                state["memories"][label] = {k: hit.memory[k] for k in ("text", "type", "status", "temporal_scope")}
                payload["questions"][label] = self.usefulness(label)
                added.append(label)
            if label != plan.anchor:
                checks[f"V{len(checks) + 1}"] = label
        state["evidence_lookup"] = {**plan.model_dump(), "matches": list(checks.values())}
        if checks:
            payload["questions"]["Anchor"] = {"type": "noul", "instructions": (
                f"Does {plan.anchor} establish the starting premise tying the entity in "
                "state.evidence_lookup to the subject and scope of the ORIGINAL state.question? "
                "A shared name, an unsupported match, or an ambiguous identification is insufficient."
            )}
            for check, label in checks.items():
                payload["questions"][check] = {"type": "noul", "instructions": (
                    f"Read {plan.anchor} and {label}. Does {label} independently establish the requested "
                    "next relationship for the correct entity, scope and time, so that this pair advances "
                    "the ORIGINAL state.question? Reject topical matches, scope changes, unresolved "
                    "contradictions and duplicate restatements of the anchor."
                )}
        await context.store.record(context, "evidence_lookup.results", {
            "anchor": plan.anchor, "entity": plan.entity, "relation": plan.relation,
            "matches": list(checks.values()), "added": added,
        })
        return checks, {ref_of(hit.memory) for hit in found}

    async def prepare(self, question, hits, context):
        # Opaque local labels; neither retrieval ranks nor benchmark labels enter JEV.
        candidates = sorted(hits, key=lambda hit: ref_of(hit.memory))
        labels = {f"M{i}": hit for i, hit in enumerate(candidates, 1)}
        payload = {
            "model": JEV_MODEL,
            "state": {
                "policy": context.store.prompts.text("context_selection_jev"),
                "question": question,
                "memories": {
                    label: {**{key: hit.memory[key] for key in
                               ("text", "type", "status", "temporal_scope")},
                            **({"affected_fact_states": hit.memory["affected_fact_states"]}
                               if "affected_fact_states" in hit.memory else {})}
                    for label, hit in labels.items()
                },
            },
            "questions": {label: self.usefulness(label) for label in labels},
        }
        # Use the same opaque labels as the individual judgments. Evidence from
        # two versions of a time series can matter jointly; score each version.
        relations = {}
        for label, hit in labels.items():
            for group_id, kind in hit.memory.get("group_types", {}).items():
                relations.setdefault(group_id, {"type": kind, "members": []})["members"].append(label)
        if relations:
            payload["state"]["groups"] = list(relations.values())
            payload["state"]["policy"] += (
                "\nUse the supplied relationships when judging each version. "
                "Check which conditions, dates or conflicting claims matter to this question."
            )
        if self.target_resolver is not None:
            state = payload["state"]
            hint = await self.target_resolver.resolve(question, state["memories"], context)
            if hint is not None:
                state["query_target"] = hint
                state["policy"] += (
                    "\nUse query_target to interpret the original question. Verify each proposed "
                    "subject against its cited memories. Prefer evidence about the matching subject "
                    "and requested records, including facts that identify the subject. Retain applicable "
                    "general rules, other plausible subjects and evidence that challenges the hint."
                )
        return payload, labels

    async def select(self, question, hits, context, *, purpose):
        if not hits:
            return []
        payload, labels = await self.prepare(question, hits, context)
        await context.store.record(context, "context_selection.input", {
            "request": payload, "purpose": purpose,
            "reference_map": {label: ref_of(hit.memory) for label, hit in labels.items()},
            "max_items": self.MAX_ITEMS, "min_usefulness": self.MIN_USEFULNESS,
        })
        call = context.make("context_selection", {"request": payload}, self.retry, price=self.price)
        answers = await self.client.evaluate(payload, call=call)
        ranked = sorted(labels, key=lambda label: (
            -answers[label]["noul"], -labels[label].score, ref_of(labels[label].memory),
        ))
        selected = [label for label in ranked
                    if answers[label]["noul"] >= self.MIN_USEFULNESS][:self.MAX_ITEMS]
        await context.store.record(context, "context_selection.output", {
            "call_id": str(call.identity.call_id), "answers": answers,
            "ranked_refs": [ref_of(labels[label].memory) for label in ranked],
            "selected_refs": [ref_of(labels[label].memory) for label in selected],
        })
        return [labels[label] for label in selected]
