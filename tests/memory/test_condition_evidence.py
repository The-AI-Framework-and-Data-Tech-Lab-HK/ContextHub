"""Condition decisions cite changes from the same call, before any mutation."""

import pytest

from contexthub.memory.contracts import DirectDecision
from contexthub.memory.model_io import OutputValidationFailed
from contexthub.memory.storage import SCOPE
from .helpers import add, condition_facts, condition_trigger, input_of, link, pending, row, session, trigger_response


async def setup_changes(env):
    c1 = await session(env, 1)
    rule = await add(
        env, c1, "If owner or policy changes, recipients may change.", type="rule"
    )
    owner = await add(env, c1, "Owner Wang")
    targets = [
        await add(env, c1, text)
        for text in ("Primary recipient Wang", "Backup recipient Wang")
    ]
    c2 = await session(env, 2)
    _, policy_changes = await env.executor.apply_direct(
        pending(c2, "Delivery policy changed to express"),
        DirectDecision(action="new", target_ref=None),
        c2,
    )
    _, owner_changes = await env.executor.apply_direct(
        pending(c2, "Owner Li"),
        DirectDecision(action="update", target_ref=owner),
        c2,
    )
    await link(env, rule, sources=[owner, f"{policy_changes[0]['after']['memory_id']}:1"], targets=targets)
    return c2, targets, policy_changes + owner_changes


@pytest.mark.asyncio
async def test_selected_change_ids_survive_correction_and_are_logged(env):
    c, targets, changes = await setup_changes(env)
    seen = []

    def response(payload):
        data = input_of(payload)
        seen.append(data)
        return {
            "triggers": [
                condition_trigger(
                    data, r["ref"],
                    evidence_refs=["C99"] if len(seen) == 1 else ["C1", "C2"],
                )
                for r in condition_facts(data)
            ]
        }

    def corrected(payload):
        # Validation failure must not have applied any selected target yet.
        return response(payload)

    env.responses.extend([response, corrected])
    affected = await env.executor.check_conditions(changes, set(), c)
    assert len(affected) == 2 and seen[0] == seen[1]
    assert (
        seen[0]["changes"][0]["after"]["text"] == "Delivery policy changed to express"
    )
    assert seen[0]["changes"][1]["after"]["text"] == "Owner Li"
    for target in targets:
        assert (await row(env, target))["status"] == "stale"
    async with env.store.pool.acquire() as conn:
        logs = await conn.fetch(
            f"SELECT stage,payload FROM memory_steps WHERE {SCOPE} ORDER BY step_id",
            *env.trace.args,
        )
    decision = next(
        r["payload"]["result"] for r in logs if r["stage"] == "p2_conditions.output"
    )
    assert {t["fact_ref"] for t in decision["triggers"]} == set(targets)
    assert all(t["evidence_refs"] == ["C1", "C2"] for t in decision["triggers"])
    error_index = next(
        i for i, r in enumerate(logs) if r["stage"] == "p2_conditions.validation_error"
    )
    output_index = next(
        i for i, r in enumerate(logs) if r["stage"] == "p2_conditions.output"
    )
    assert not any(
        r["stage"] == "p2.memory_change" for r in logs[error_index:output_index]
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "fault",
    [
        "missing_changes",
        "empty_changes",
        "unknown_change",
        "fact_as_change",
        "duplicate_changes",
        "duplicate_fact",
        "change_as_fact",
        "unknown_fact",
        "old_format",
    ],
)
async def test_invalid_condition_evidence_never_marks_targets_stale(env, fault):
    c, targets, changes = await setup_changes(env)

    def bad(payload):
        data = input_of(payload)
        ref = condition_facts(data)[0]["ref"]
        trigger = condition_trigger(data, ref, ["C1"])
        if fault == "old_format":
            return {"stale_refs": [ref]}
        if fault == "missing_changes":
            del trigger["evidence_refs"]
        elif fault == "empty_changes":
            trigger["evidence_refs"] = []
        elif fault == "unknown_change":
            trigger["evidence_refs"] = ["C99"]
        elif fault == "fact_as_change":
            trigger["evidence_refs"] = [ref]
        elif fault == "duplicate_changes":
            trigger["evidence_refs"] = ["C1", "C1"]
        elif fault == "change_as_fact":
            trigger["fact_ref"] = "C1"
        elif fault == "unknown_fact":
            trigger["fact_ref"] = "M999"
        return {
            "triggers": [trigger, trigger] if fault == "duplicate_fact" else [trigger]
        }

    env.responses.extend([bad, bad])
    with pytest.raises(OutputValidationFailed):
        await env.executor.check_conditions(changes, set(), c)
    assert len(env.prompts) == 2
    for target in targets:
        assert (await row(env, target))["status"] == "fresh"


@pytest.mark.asyncio
async def test_empty_triggers_leave_bound_facts_fresh(env):
    c, targets, changes = await setup_changes(env)
    env.responses.append({"triggers": []})
    assert await env.executor.check_conditions(changes, set(), c) == []
    for target in targets:
        assert (await row(env, target))["status"] == "fresh"


@pytest.mark.asyncio
async def test_rule_arrival_cannot_invalidate_approver_but_reported_lead_change_can(env):
    c1 = await session(env, 1)
    lead = await add(env, c1, "The team's lead is Seokjin Kang.")
    approver = await add(env, c1, "The approval authority is VP Taehyun Kim.")
    c2 = await session(env, 2)
    rule, arrival = await env.executor.apply_direct(
        pending(c2, "If the team lead changes, then the approval authority will be Director Hyunwoo Nam.", type="rule"),
        DirectDecision(action="new", target_ref=None), c2,
    )
    await link(env, rule, sources=[lead], targets=[approver])

    def cite_rule(payload):
        data = input_of(payload)
        assert not data["changes"] and not data["checks"][0]["change_ids"]
        check = data["checks"][0]
        return {"triggers": [condition_trigger(data, check["facts"][0]["ref"], [check["rule"]["ref"]])]}

    env.responses.extend([cite_rule, {"triggers": []}])
    assert await env.executor.check_conditions(arrival, set(), c2) == []
    assert (await row(env, approver))["status"] == "fresh"

    c3 = await session(env, 3)
    new_lead, change = await env.executor.apply_direct(
        pending(c3, "Yuna Park is the new team lead."),
        DirectDecision(action="new", target_ref=None), c3,
    )
    await link(env, rule, sources=[lead, new_lead], targets=[approver])
    env.responses.append(trigger_response(["The approval authority is VP Taehyun Kim."], ["C1"]))
    assert await env.executor.check_conditions(change, set(), c3)
    assert (await row(env, approver))["status"] == "stale"
    evidence = await env.store.latest_repair_evidence(env.trace, approver)
    assert evidence["target"] == approver
    assert evidence["proofs"] == [{"rule": rule, "source_refs": [], "changes": evidence["changes"]}]
    assert evidence["changes"] == [{"operation": "new", "before": None, "after": new_lead}]


@pytest.mark.asyncio
async def test_shared_target_cannot_borrow_another_rules_factual_evidence(env):
    c = await session(env, 1)
    lead = await add(env, c, "Team lead Kim")
    shift = await add(env, c, "Day shift")
    target = await add(env, c, "Approver Lee")
    r1 = await add(env, c, "If the lead changes, change the approver.", type="rule")
    r2 = await add(env, c, "If the shift changes, change the approver.", type="rule")
    await link(env, r1, sources=[lead], targets=[target])
    await link(env, r2, sources=[shift], targets=[target])
    c2 = await session(env, 2)
    _, change = await env.executor.apply_direct(
        pending(c2, "Night shift"), DirectDecision(action="update", target_ref=shift), c2,
    )

    def borrow(payload):
        data = input_of(payload)
        check = next(check for check in data["checks"] if "lead changes" in check["rule"]["text"])
        assert check["change_ids"] == []
        return {"triggers": [dict(rule_ref=check["rule"]["ref"], fact_ref=check["facts"][0]["ref"],
                                  evidence_refs=["C1"])]}

    env.responses.extend([borrow, borrow])
    with pytest.raises(OutputValidationFailed):
        await env.executor.check_conditions(change, set(), c2, binding_refs=[r1])
    assert (await row(env, target))["status"] == "fresh"

    # Both rules can independently justify the same target without duplicating the write.
    _, lead_change = await env.executor.apply_direct(
        pending(c2, "Team lead Morgan"), DirectDecision(action="update", target_ref=lead), c2,
    )

    def cite_both(payload):
        data = input_of(payload)
        return {"triggers": [
            dict(rule_ref=check["rule"]["ref"], fact_ref=check["facts"][0]["ref"],
                 evidence_refs=check["change_ids"])
            for check in data["checks"]
        ]}

    env.responses.append(cite_both)
    affected = await env.executor.check_conditions(change + lead_change, set(), c2)
    assert len(affected) == 1
    saved = await env.store.latest_repair_evidence(env.trace, target)
    assert {proof["rule"] for proof in saved["proofs"]} == {r1, r2}
    assert len(saved["changes"]) == 2
