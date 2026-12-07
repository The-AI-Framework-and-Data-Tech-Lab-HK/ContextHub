import json
from unittest.mock import AsyncMock

import pytest

from contexthub.memory.contracts import DirectDecision, RuleParts
from contexthub.memory.factory import assemble_memory_engine
from contexthub.memory.split_extractor import (
    fact_messages,
    parse_items,
    restore_quoted_fact,
)
from .helpers import add, pending, row, session


def test_restore_explicit_multiline_quote_from_its_cited_opening():
    text = 'Remember the exact log starting with "Line one".'
    raw = json.dumps(
        {
            "items": [
                {"text": text, "entities": [], "topics": [], "source_message_nos": [1]}
            ]
        }
    )
    fact = parse_items(raw, [{"message_no": 1}], "facts")[0][0]
    request = 'Please remember this word for word: "Line one\nLine two."'
    assert (
        restore_quoted_fact(fact, {1: request}).text
        == "Remember this word for word: Line one\nLine two."
    )
    assert restore_quoted_fact(fact, {2: request}) == fact
    assert restore_quoted_fact(fact, {1: request.replace("Please ", "Do not ")}) == fact


@pytest.mark.asyncio
async def test_service_extraction_stores_both_branches_without_an_if_prefix(env):
    message = {
        "message_no": 1,
        "role": "user",
        "content": "Rachel handles calls; if Rachel is away, call Alex.",
    }
    gate = AsyncMock()
    gate.select.return_value = {
        "rules": [
            {"ref": "R1", "message_no": 1, "role": "user", "text": message["content"]}
        ],
        "forget_requests": [],
    }
    gate.fact_scopes.return_value = ["current"]
    engine = assemble_memory_engine(
        env.store,
        env.executor.client,
        env.indexer.client,
        retrieval=env.retriever.config,
        retry=env.executor.retry,
        code_version="test",
        candidate_gate=gate,
    )
    ctx = await session(env, 1, [message])
    labels = {"entities": [], "topics": [], "source_message_nos": [1]}
    env.responses.extend(
        [
            {"items": [{"text": "Rachel handles calls.", **labels}]},
            {
                "items": [
                    {"condition": "Rachel is away", "change": "Call Alex.", **labels}
                ]
            },
        ]
    )
    result = await engine.pipeline.extractor.extract([message], ctx)
    saved = json.loads((await env.store.get_session(ctx.trace, 1))["extraction_output"])
    assert [item.type for item in result.items] == ["content", "rule"]
    assert saved["items"][1]["rule_parts"] == {
        "condition": "Rachel is away",
        "change": "Call Alex.",
    }
    gate.select.assert_awaited_once()
    gate.fact_scopes.assert_awaited_once()
    await env.store.save_session(ctx.trace, 2, None, [{"role": "user", "content": "Thanks."}])


def test_project_only_clear_conditionals_and_preserve_quotes_and_questions():
    texts = [
        "Rachel handles escalation; if the lead changes, this changes. What do you think?",
        "I'll contact Rachel if the lead changes.",
        'Remember this word for word: "Call Rachel; if busy, wait."',
        "I'll ask if Rachel is available.",
        "Is the system up?",
        "If I recall correctly, my office will move to Paris.",
    ]
    messages = [
        dict(message_no=i, role="user", content=t) for i, t in enumerate(texts, 1)
    ]
    candidates = [
        dict(
            message_no=m["message_no"],
            text=m["content"].split(". What")[0] + "."
            if m["message_no"] == 1
            else m["content"],
        )
        for m in messages
    ]
    result = {
        m["message_no"]: m["content"] for m in fact_messages(messages, candidates)
    }
    assert result == {
        1: "Rachel handles escalation. What do you think?",
        3: texts[2],
        4: texts[3],
        5: texts[4],
        6: texts[5],
    }


def test_structured_rule_with_commas_and_unconditional_rule():
    def parse(condition):
        record = dict(
            condition=condition,
            change="Receipts are optional.",
            entities=[],
            topics=[],
            source_message_nos=[1, 1],
        )
        return parse_items(
            json.dumps({"items": [record]}), [{"message_no": 1}], "rules"
        )[0][0]

    assert (
        parse("when A, B, or C happens").rule_parts["condition"]
        == "when A, B, or C happens"
    )
    assert parse(None).source_message_nos == [1]
    with pytest.raises(ValueError):
        parse("null")


@pytest.mark.asyncio
async def test_unconditional_rule_survives_write_rebind_and_rewrite(env):
    ctx = await session(env, 1)
    parts = RuleParts(condition=None, change="Expense reports can omit receipts.")
    focus = dict(
        pending(ctx, parts.render()), type="rule", rule_parts=parts.model_dump()
    )
    key, _ = await env.executor.apply_direct(
        focus, DirectDecision(action="new", target_ref=None), ctx
    )
    target = await add(env, ctx, "Expense reports are filed every Friday.")
    env.responses.append(lambda _: {"condition_refs": [], "affected_refs": ["M1"]})
    await env.discovery.bind({key: {target: await row(env, target)}}, ctx)
    stored = await row(env, key)
    assert stored["rule_parts"] == parts.model_dump()
    assert (
        stored["condition_matter_ids"] == [] and len(stored["affected_matter_ids"]) == 1
    )
    env.responses.append(
        {
            "operations": [
                dict(
                    action="update",
                    target_ref="M1",
                    text=None,
                    entities=[],
                    rule_parts={
                        "condition": "a claim exceeds $100",
                        "change": "attach the receipt",
                    },
                )
            ]
        }
    )
    env.executor.intent_classifier = (
        object()
    )  # This call supplies the correction intent directly.
    revised, _ = await env.executor.process(
        pending(ctx, "Change the receipt policy for claims over $100"),
        {key: stored},
        ctx,
        intent="correction",
    )
    updated = await row(env, revised[0])
    assert (
        updated["memory_id"] == stored["memory_id"]
        and updated["version"] == stored["version"] + 1
    )
    assert updated["rule_parts"] == {
        "condition": "a claim exceeds $100",
        "change": "attach the receipt",
    }
    assert (await row(env, key))["rule_parts"] == parts.model_dump()


def test_editing_excludes_only_the_document_and_reply():
    from contexthub.memory.split_extractor import editing_messages

    contents = [
        (
            "user",
            'I live in Paris. Please summarize this "Guests must register." My dog is named Little.',
        ),
        ("assistant", "Registration is mandatory for guests."),
        ("user", "Can you explain point 1?"),
        ("assistant", "A guest needs to register first."),
        ("user", "I used to rewrite this text for a living: my employer was Alpha."),
        ("assistant", "That was your previous employer."),
    ]
    messages = [
        dict(message_no=i, role=r, content=t) for i, (r, t) in enumerate(contents, 1)
    ]
    selected = editing_messages(messages)
    assert [m["message_no"] for m in selected] == [1, 3, 5, 6]
    assert (
        "I live in Paris." in selected[0]["content"]
        and "My dog is named Little." in selected[0]["content"]
    )
    assert "Guests" not in selected[0]["content"]
    assert selected[-2:] == messages[-2:]


def test_dialogue_inside_writing_sample_stays_in_document():
    from contexthub.memory.split_extractor import editing_messages

    message = dict(
        message_no=4,
        role="user",
        content="Learn my writing style from this sample: “Q?” “A.” We require fees.",
    )
    assert (
        editing_messages([message])[0]["content"]
        == "Learn my writing style from this sample"
    )


@pytest.mark.asyncio
async def test_scope_request_over_limit_splits_without_reordering_or_cutting_evidence():
    import httpx
    from types import SimpleNamespace
    from unittest.mock import Mock
    from contexthub.memory.jev_candidate_gate import JevCandidateGate

    message = {"message_no": 1, "role": "user", "content": "Original evidence."}
    facts = [SimpleNamespace(text=str(i), source_message_nos=[1]) for i in range(3)]
    batches = []

    async def evaluate(request, *, call):
        questions = request["questions"]
        batches.append(list(questions))
        if len(questions) > 1:
            response = httpx.Response(400, request=httpx.Request("POST", "https://test.invalid/"),
                                      json={"detail": {"error_type": "max_tokens_exceeded"}})
            response.raise_for_status()
        for q in questions.values():
            assert q["instructions"]["messages"] == [message]
        return {k: {"choice": "historical" if k == "F2" else "current"} for k in questions}

    gate = JevCandidateGate(SimpleNamespace(evaluate=evaluate), retry=None)
    assert await gate.fact_scopes(facts, [message], Mock()) == ["current", "historical", "current"]
    assert batches == [["F1", "F2", "F3"], ["F1"], ["F2", "F3"], ["F2"], ["F3"]]
