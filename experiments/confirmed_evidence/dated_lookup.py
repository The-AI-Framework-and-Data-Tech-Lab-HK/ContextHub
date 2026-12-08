"""Add one source-dated branch to the existing missing-premise call, on the frozen engine."""

from contextvars import ContextVar
import json
import re

from contexthub.memory.model_io import validated_completion, OutputValidationFailed
from contexthub.memory.query_target import LookupRequest, LookupDecision
from contexthub.memory.retriever import SearchHit, allowed_cte
from contexthub.memory.schemas import normalize_entities

audit = ContextVar("audit")
from contexthub.memory.contracts import ref_of

charge = re.compile(r"\b(?:is booked for|cost|charged|paid) (\d+(?:\.\d+)?) ([A-Z]{2,5})\b")
rule_pattern = re.compile(
    r"\bin ([A-Z]{2,5}) using the (.+?) in force on the day of (?:that|the) charge\b"
)
asof_note = """There is still only one lookup. The dated_records below cite real transaction records and the policies requiring a value as of that transaction. If converting a particular foreign charge is needed to answer the original question, choose the transaction for the correct trip AND expense. For a total, any included foreign charge can anchor the lookup. Prefer this lookup when the date-specific rate is needed, even if an undated or later rate appears in the facts. Never substitute the report date, question cutoff, trip dates, or the purchase of another item. Confirm subject and scope from the question and cited facts. When the rule applies and its dated transaction is relevant, return {"dated_record":"D1"} using a supplied key. Otherwise use the ordinary lookup or null format above."""


class DatedLookup(LookupRequest):
    as_of: str
    rule: str
    date_evidence: str


def transactions(question, hint, labels, atoms, events, rules):
    if not re.search(
        r"\b(claimable|claim|claims|reimburse\w*|convert\w*|exchange rate)\b", question, re.I
    ):
        return {}
    if not re.search(
        r"\b(total|amounts?|how much|margin|exceed\w*|rate|convert\w*)\b", question, re.I
    ):
        return {}
    basis = [
        labels[b].memory["text"]
        for target in hint["targets"]
        for b in target["basis"]
        if b in labels
    ]
    names = set(
        re.findall(
            r"\b[A-Z][a-z]{2,}\b",
            " ".join([question, *basis, *(t["name"] for t in hint["targets"])]),
        )
    )
    names -= {
        "The",
        "For",
        "Trip",
        "Conference",
        "Workshop",
        "Finance",
        "March",
        "June",
        "August",
        "October",
        "September",
        "July",
        "January",
        "February",
        "April",
        "May",
        "November",
        "December",
        "Vera",
        "Condition",
        "Outcome",
    }
    options = {}
    for label, hit in labels.items():
        if hit.memory["type"] != "fact":
            continue
        ref = ref_of(hit.memory)
        for eid in atoms[ref]["ids"]:
            event = events[eid]
            match = charge.search(event["text"])
            if not match or not names.intersection(
                re.findall(r"\b[A-Z][a-z]{2,}\b", event["text"])
            ):
                continue
            amount, unit = match.groups()
            if not re.search(r"\b" + re.escape(amount + " " + unit) + r"\b", hit.memory["text"]):
                continue
            if re.search(
                r"\b(?:yesterday|last week|previously|will|estimate|quoted|cancelled|canceled)\b",
                event["text"],
                re.I,
            ):
                continue
            for rule, settlement, attribute in rules:
                if unit == settlement or any(
                    o["source"] == eid and o["rule"] == rule for o in options.values()
                ):
                    continue
                options["D" + str(len(options) + 1)] = dict(
                    anchor=label,
                    entity=unit,
                    attribute=attribute,
                    settlement=settlement,
                    date=event["time"][:10],
                    recorded_at=event["time"],
                    source=eid,
                    text=event["text"],
                    rule=rule,
                )
    return options


def install(engine, rules, atoms, events):
    selector = engine.contexts.selector
    retriever = engine.contexts.retriever
    original_add, original_plan = selector.add_lookup, selector.target_resolver.plan_lookup
    normal_search, original_record = retriever.lookup_facts, engine.store.record

    async def add(payload, labels, hits, retriever, context, purpose):
        state = payload["state"]
        audit.get()["options"] = transactions(
            state["question"], state["query_target"], labels, atoms, events, rules
        )
        return await original_add(payload, labels, hits, retriever, context, purpose)

    async def plan(question, hint, facts, context):
        d = audit.get()
        if not d["options"]:
            return await original_plan(question, hint, facts, context)
        options = d["options"]
        payload = dict(
            question=question,
            query_target=hint,
            anchor_facts=facts,
            rules={rule: atoms[rule]["text"] for rule in {o["rule"] for o in options.values()}},
            dated_records=options,
        )

        def dated(o):
            d["chosen"] = o
            return DatedLookup(
                anchor=o["anchor"],
                entity=o["entity"],
                as_of=o["date"],
                rule=atoms[o["rule"]]["text"],
                date_evidence=o["recorded_at"] + " " + o["text"],
                relation=f"{o['attribute']} for {o['entity']} to {o['settlement']} in force on {o['date']}",
            )

        def validate(raw):
            data = json.loads(raw)
            if isinstance(data, dict) and set(data) == {"dated_record"}:
                key = data["dated_record"]
                if not isinstance(key, str) or key not in options:
                    raise ValueError("Select a supplied dated_record")
                return dated(options[key])
            normal = LookupDecision.model_validate(data).lookup
            if normal and (
                normal.anchor not in facts
                or normal.entity.casefold() not in facts[normal.anchor].casefold()
            ):
                raise ValueError("Use an entity copied from a supplied ordinary anchor fact")
            # The original lookup schema can express the same instruction in prose.
            if normal:
                match = [
                    o
                    for o in options.values()
                    if o["anchor"] == normal.anchor
                    and o["attribute"].casefold() in normal.relation.casefold()
                    and o["date"] in normal.relation
                    and re.search(
                        r"\b" + re.escape(o["entity"]) + r"\b",
                        normal.relation + " " + normal.entity,
                    )
                ]
                if len(match) == 1:
                    return dated(match[0])
            return normal

        try:
            resolver = selector.target_resolver
            return await validated_completion(
                resolver.chat,
                context,
                stage="evidence_lookup",
                log_stage="evidence_lookup",
                rendered=context.store.prompts.text("evidence_lookup")
                + "\n"
                + asof_note
                + "\n"
                + json.dumps(payload, ensure_ascii=False),
                retry=resolver.retry,
                price=None,
                validate=validate,
            )
        except OutputValidationFailed:
            return None

    async def search(entity, relation, context, *, purpose, limit):
        d = audit.get()
        o = d.get("chosen")
        if not o:
            return await normal_search(entity, relation, context, purpose=purpose, limit=limit)
        assert entity == o["entity"]
        # Look up only the requested currency. The event ledger supplies published/effective dates,
        # independently of ingestion timestamps and subsequent stale flags.
        async with engine.store.pool.acquire() as conn:
            rows = await conn.fetch(
                allowed_cte("history")
                + " SELECT * FROM allowed WHERE type='fact' AND entities && $5::text[]",
                *context.trace.args,
                context.session_seq,
                normalize_entities([entity]),
            )
        authority = {events[e]["source"] for e in atoms[o["rule"]]["ids"]}
        assertion = re.compile(
            r"^1 "
            + re.escape(entity)
            + r"\b.*?converts to (\d+(?:\.\d+)?) "
            + re.escape(o["settlement"])
            + r"\b"
        )
        candidates = []
        for row in rows:
            ref = ref_of(row)
            m = assertion.search(row["text"])
            if not m:
                continue
            for eid in atoms[ref]["ids"]:
                event = events[eid]
                if event["source"] not in authority:
                    continue
                clause = next(
                    (s for s in event["text"].split(";") if re.search(r"\b1 " + entity + r"\b", s)),
                    None,
                )
                if not clause or not re.search(
                    r"converts to " + re.escape(m[1] + " " + o["settlement"]) + r"\b", clause
                ):
                    continue
                effective = re.search(r"as of (\d{4}-\d{2}-\d{2})", row["text"])
                start = effective[1] if effective else event["time"][:10]
                if start <= o["date"] and event["time"] <= o["recorded_at"]:
                    candidates.append((start, event["time"], ref, row))
        latest = max((v[:2] for v in candidates), default=None)
        found = {v[2]: v[3] for v in candidates if v[:2] == latest}
        d["historical_refs"] = sorted(found)
        return [SearchHit(dict(found[k]), 0.0, ("entity_lookup",)) for k in sorted(found)[:limit]]

    async def record(context, stage, payload, **kwargs):
        d = audit.get(None)
        if d is not None:
            if stage == "context_selection.output":
                d.update(ranked=payload["ranked_refs"], reserved=payload.get("reserved_refs", []))
            if stage == "evidence_lookup.model_attempt":
                d["planner_attempts"] = d.get("planner_attempts", 0) + 1
            if stage == "evidence_lookup.results":
                d["lookup"] = payload
        return await original_record(context, stage, payload, **kwargs)

    selector.add_lookup = add
    selector.target_resolver.plan_lookup = plan
    retriever.lookup_facts = search
    engine.store.record = record
