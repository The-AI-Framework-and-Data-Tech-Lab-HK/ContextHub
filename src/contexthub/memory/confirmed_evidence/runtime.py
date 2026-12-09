"""Build the December 7 evidence context directly from an application memory scope."""

from copy import deepcopy
import httpx

from ..context import ContextBuilder, ContextBudgetError
from ..retriever import answer_purpose
from ..contracts import ref_of
from ..public import MemoryContextItem, MemoryContextResult
from . import policy
from .compact_jev import encode
from .dated_lookup import transactions, plan_dated, search_dated, rule_pattern
from .owner_lookup import plan_owner
from .peers import add_peers
from .selector import select_question, RAW_FORMAT, InsufficientPositions
from .sources import load_sources, top_sessions


class ConfirmedEvidenceContext(ContextBuilder):
    async def build(self, query, ctx, *, mode, max_chars, reader_prompt, as_of):
        purpose = answer_purpose(query) if mode == "auto" else mode
        if purpose not in ("answer", "policy", "history"):
            raise ValueError("invalid context mode")
        if max_chars is not None and max_chars < 1:
            raise ContextBudgetError("positive character budget required")
        render = reader_prompt or (lambda e: f"Evidence:\n{e}\n\nQuestion: {query}")
        return await confirmed_context(
            self, query, ctx, purpose, max_chars, render, as_of
        )


async def confirmed_context(
    builder, question, ctx, purpose, max_chars, reader_prompt, as_of
):
    selector, retriever = builder.selector, builder.retriever

    def result(status, **values):
        return MemoryContextResult(
            namespace=ctx.trace.namespace,
            sequence=ctx.session_seq,
            mode=purpose,
            status=status,
            budget_exhausted=status == "budget_exhausted",
            **({"items": [], "context": ""} | values),
        )

    async def ask(stage, body):
        call = ctx.make(stage, {"request": body}, selector.retry, price=selector.price)
        try:
            return await selector.client.evaluate(body, call=call)
        except httpx.HTTPStatusError as exc:
            response = exc.response
            if (
                response.status_code == 400
                and response.json().get("detail", {}).get("error_type")
                == "max_tokens_exceeded"
            ):
                raise OverflowError("Jev full-state token limit") from exc
            raise

    if not ctx.session_seq:
        return result("empty")
    hits = await retriever.search(
        question,
        ctx,
        through_session=ctx.session_seq,
        purpose=purpose,
        candidate_union=True,
    )
    if not hits:
        return result("insufficient_positions")
    if purpose in ("answer", "policy"):
        hits = await builder.rule_states(hits, ctx)
    sessions, events, records, atoms, eligible, groups = await load_sources(
        ctx, purpose
    )
    payload, labels = await selector.prepare(question, hits, ctx)
    scores = {ref_of(h.memory): h.score for h in hits}
    rules = [
        (k, m[1], m[2])
        for k, r in eligible["answer"].items()
        if r["type"] == "rule" and (m := rule_pattern.search(r["text"]))
    ]

    async def lookup(state, facts, local_labels):
        hint = state["query_target"]
        options = transactions(question, hint, local_labels, atoms, events, rules)
        chosen = None
        if options:
            plan, chosen = await plan_dated(
                selector.target_resolver, question, hint, facts, ctx, options, atoms
            )
        else:
            indexed = {label: h.memory["entities"] for label, h in local_labels.items()}
            plan = await plan_owner(
                selector.target_resolver, question, hint, facts, ctx, indexed
            )
        if not plan:
            return None, []
        if chosen:
            found = await search_dated(
                plan.entity, chosen, atoms, events, ctx, selector.LOOKUP_LIMIT
            )
        else:
            found = await retriever.lookup_facts(
                plan.entity,
                plan.relation,
                ctx,
                purpose=purpose,
                limit=selector.LOOKUP_LIMIT,
            )
        return plan, found

    async def candidates(enrich):
        body, local = deepcopy(payload), labels.copy()
        if "query_target" in body["state"]:
            _, returned = await selector.add_lookup(
                body,
                local,
                hits,
                retriever,
                ctx,
                purpose,
                lookup=lookup if enrich else None,
            )
            if enrich:
                await add_peers(
                    body,
                    local,
                    returned,
                    eligible[purpose],
                    groups,
                    builder,
                    ctx,
                    purpose,
                )
        body = encode(body)
        refs = {label: ref_of(h.memory) for label, h in local.items()}
        complements = [
            [refs[l] for l in row.split()[1:]]
            for row in body["state"].get("groups", ())
            if row.startswith("C ")
        ]
        return dict(body=body, refs=refs, groups=complements, scores=scores)

    reference = await candidates(False)
    if len(reference["refs"]) < 15:
        return result("insufficient_positions")
    try:
        decisions = await ask("reference_rank", reference["body"])
    except OverflowError as exc:
        if str(exc) != "Jev full-state token limit":
            raise
        return result("jev_input_overflow")
    rank = policy.ranked(reference["body"], reference["refs"], scores, decisions)
    slots = policy.nonoverlap_pack(
        list(dict.fromkeys(rank["reserved"] + rank["ranked"])),
        set(map(frozenset, reference["groups"])),
    )
    if len(slots) < 15:
        return result("insufficient_positions")
    evidence = policy.make_context(slots, atoms)
    prompt = reader_prompt(evidence)
    if prompt.count(evidence) != 1:
        raise ValueError("The reader prompt must include the evidence exactly once")
    cap = dict(
        refs=slots,
        cap=policy.tokens(evidence),
        prompt_tokens_cap=policy.tokens(prompt),
        template={"messages": [{"role": "user", "content": prompt}]},
    )
    data = await candidates(True)
    covered = {eid for ref in data["refs"].values() for eid in atoms[ref]["ids"]}
    chosen_sessions = top_sessions(sessions, question, as_of)
    data["bm25_sessions"] = [s[0]["session_id"] for s in chosen_sessions]
    state = data["body"]["state"]
    state["memory_format"] += RAW_FORMAT
    for i, eid in enumerate(sorted(e["id"] for s in chosen_sessions for e in s), 1):
        if eid not in covered:
            label, e = f"E{i}", events[eid]
            data["refs"][label] = "raw:" + eid
            state["memories"][label] = f"{e['time']} | {e['source']} | {e['text']}"
            data["body"]["questions"][label] = selector.usefulness(label)
    try:
        picked = await select_question(data, atoms, cap, ask)
    except InsufficientPositions:
        return result("insufficient_positions")
    except OverflowError as exc:
        if str(exc) != "Jev full-state token limit":
            raise
        return result("jev_input_overflow")
    packet = picked["packet"]
    # Strip only the reader wrapper; the selected text includes affected rule states.
    prefix, suffix = prompt.split(evidence)
    full = packet["request"]["messages"][0]["content"]
    rendered = full[len(prefix) : len(full) - len(suffix)]
    if max_chars is not None and len(rendered) > max_chars:
        return result("budget_exhausted", route=picked["route"])
    items = []
    for slot in packet["slots"]:
        for ref in slot:
            atom = atoms[ref]
            pos = [events[e]["position"] for e in atom["ids"]]
            metadata = (
                dict(
                    type="event",
                    origin="source",
                    status="fresh",
                    temporal_scope="historical",
                    basis_refs=[],
                )
                if ref.startswith("raw:")
                else {
                    k: records[ref][k]
                    for k in (
                        "type",
                        "origin",
                        "status",
                        "temporal_scope",
                        "basis_refs",
                    )
                }
            )
            items.append(
                MemoryContextItem(
                    ref=ref,
                    text=atom["text"],
                    source_event_ids=atom["ids"],
                    source_sessions=sorted({seq for seq, _ in pos}),
                    source_messages=[
                        dict(session_seq=seq, message_no=n) for seq, n in pos
                    ],
                    **metadata,
                )
            )
    return result(
        "confirmed",
        route=picked["route"],
        context=rendered,
        items=items,
        slots=packet["slots"],
    )
