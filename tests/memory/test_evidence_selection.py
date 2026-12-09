"""Exercise the reader's evidence selection using a small, invented library log."""

import json

import pytest

from contexthub.memory.confirmed_evidence import policy
from contexthub.memory.confirmed_evidence.compact_jev import FORMAT
from contexthub.memory.confirmed_evidence.selector import RAW_FORMAT, select_question


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "route", ["strict", "rank_input_overflow", "initial_budget_overflow"]
)
async def test_library_pickup_context(route):
    question = "Where should I collect my reserved book on Sunday?"
    texts = {
        "M1": "Collect reservations at the pickup desk.",
        "M2": "The pickup desk is on the first floor.",
        "E1": "Use the east entrance during repairs.",
        **{f"M{i}": f"Shelf {i} was inventoried." for i in range(3, 16)},
        "M16": "On Sundays the pickup desk moves to the lobby.",
    }
    refs = {label: ("raw:log-E1" if label == "E1" else label) for label in texts}
    atoms = {
        ref: dict(
            text=texts[label],
            time="2026-01-01",
            ids=[f"log-{label}"],
            provenance="library",
        )
        for label, ref in refs.items()
    }
    stale = [{"status": "stale", "text": "The pickup desk is in the basement."}]
    inputs = dict(
        body=dict(
            model="jev-1.13.0",
            state=dict(
                question=question,
                memories=texts,
                memory_format=FORMAT + RAW_FORMAT,
                memory_overrides={
                    "M1": {"type": "rule", "affected_fact_states": stale}
                },
            ),
            questions={label: {"type": "noul"} for label in texts},
        ),
        refs=refs,
        scores={},
        groups=[["M1", "M2"]],
        bm25_sessions=["library"],
    )
    # Two complementary memories occupy one position in the 15-position packet.
    memory_slots = [["M1", "M2"], *[[f"M{i}"] for i in range(3, 17)]]
    reference = policy.make_context(memory_slots, atoms)
    template = {"messages": [{"role": "user", "content": f"{question}\n{reference}"}]}
    cap = dict(refs=memory_slots, template=template, cap=2000, prompt_tokens_cap=2000)
    if route == "initial_budget_overflow":
        cap["prompt_tokens_cap"] = 1

    calls = []

    async def decide(stage, body):
        calls.append(stage)
        if stage == "strict_rank" and route == "rank_input_overflow":
            raise OverflowError("Jev full-state token limit")
        if stage.endswith("_rank"):
            assert ("E1" in body["state"]["memories"]) == (stage == "strict_rank")
            return {
                label: {"noul": 1 / rank}
                for rank, label in enumerate(body["questions"], 1)
            }
        current = body["state"]["current"]
        rule = next(row for row in current.values() if row["source"] == ["log-M1"])
        assert rule["affected_fact_states"] == stale
        # Review restores the Sunday exception when the initial ranking misses it.
        return {
            **{
                k: {"choice": "anchor" if row is rule else "ordinary"}
                for k, row in current.items()
            },
            **{
                k: {"choice": "include" if row["text"] == texts["M16"] else "skip"}
                for k, row in body["state"]["found"].items()
            },
        }

    result = await select_question(inputs, atoms, cap, decide)
    packet = result["packet"]
    assert result["route"] == route
    if route == "strict":
        assert calls == ["strict_rank", "strict_review"]
        assert packet["added"] == ["M16"]
        assert packet["anchors"] == ["M1"]
        expected = [memory_slots[0], ["raw:log-E1"], *memory_slots[1:-2], ["M16"]]
    else:
        assert calls == ["strict_rank", "memory_rank", "memory_review"]
        expected = memory_slots
    assert packet["slots"] == expected
    assert set(packet["sources"]) == {
        eid for slot in expected for ref in slot for eid in atoms[ref]["ids"]
    }
    prompt = packet["request"]["messages"][0]["content"]
    assert prompt.startswith(question)
    assert "affected_fact_states: " + json.dumps(stale) in prompt
    assert (texts["E1"] in prompt) == (route == "strict")
