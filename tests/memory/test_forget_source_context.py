"""Original cited messages support retrieval without authorizing broad deletion."""
from unittest.mock import AsyncMock

import pytest

from .helpers import add, input_of, pending, row, session, targets_response


@pytest.mark.asyncio
async def test_forget_pronoun_uses_cited_source_and_preserves_exclusion(env, monkeypatch):
    messages = [
        {"role": "user", "content": "The lab address is lab.example/room. Please forget that address, but keep billing.example/account."},
        {"role": "user", "content": "My other address is studio.example/desk."},
    ]
    ctx = await session(env, 1, messages)
    lab = await add(env, ctx, "The lab address is lab.example/room.")
    billing = await add(env, ctx, "The billing address is billing.example/account.")
    studio = await add(env, ctx, "The studio address is studio.example/desk.")
    invented = await add(env, ctx, "The old address is invented.example/house.")
    focus = dict(pending(ctx, "Please forget that address.", type="forget_request"),
                 entities=["lab.example/room", "billing.example/account", "studio.example/desk", "invented.example/house"])
    # No semantic hits: a referent absent from the condensed request must still
    # be found through its cited original message, but not an uncited message.
    monkeypatch.setattr(env.retriever, "search", AsyncMock(return_value=[]))

    def select(payload):
        data = input_of(payload)
        assert data["request"]["source_messages"] == [dict(message_no=1, **messages[0])]
        assert {r["text"] for r in data["candidates"]} == {
            "The lab address is lab.example/room.", "The billing address is billing.example/account.",
        }
        assert (data["request"]["text"]) == focus["text"]
        # Source entities are candidates, not automatic deletion targets.
        return targets_response(["The lab address is lab.example/room."])(payload)

    env.responses.append(select)
    await env.executor.process(focus, {}, ctx)
    assert (await row(env, lab))["status"] == "deleted"
    for ref in [billing, studio, invented]:
        assert (await row(env, ref))["status"] == "fresh"
    assert len(env.prompts) == 1 and not env.responses


@pytest.mark.asyncio
async def test_cross_message_ambiguous_referent_is_not_forced_to_a_candidate(env, monkeypatch):
    messages = [
        {"role": "user", "content": "North Lab and South Lab have different addresses."},
        {"role": "assistant", "content": "Which address should I retain?"},
        {"role": "user", "content": "Forget that address."},
    ]
    ctx = await session(env, 1, messages)
    north = await add(env, ctx, "North Lab is at 18 River Street.")
    south = await add(env, ctx, "South Lab is at 42 Hill Street.")
    focus = dict(pending(ctx, "Forget that address.", type="forget_request"),
                 entities=["North Lab", "South Lab"], source_message_nos=[1, 2, 3])
    monkeypatch.setattr(env.retriever, "search", AsyncMock(return_value=[]))

    def unresolved(payload):
        data = input_of(payload)
        assert data["request"]["source_messages"] == [dict(message_no=i, **m) for i, m in enumerate(messages, 1)]
        assert len(data["candidates"]) == 2
        return {"target_refs": []}

    env.responses.append(unresolved)
    accepted, changes = await env.executor.process(focus, {}, ctx)
    assert accepted == changes == []
    assert (await row(env, north))["status"] == (await row(env, south))["status"] == "fresh"
    assert len(env.prompts) == 1 and not env.responses
