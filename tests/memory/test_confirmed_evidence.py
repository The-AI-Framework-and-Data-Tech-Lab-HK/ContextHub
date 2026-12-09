"""Application evidence selection from persisted sources, without any experiment import."""

from dataclasses import replace
from types import SimpleNamespace
from uuid import UUID

import pytest

from contexthub.memory.confirmed_evidence.runtime import ConfirmedEvidenceContext
from contexthub.memory.confirmed_evidence.sources import load_sources, top_sessions
from contexthub.memory.jev_context_selector import JevContextSelector
from contexthub.memory.storage import SCOPE
from .helpers import add, session


@pytest.mark.asyncio
async def test_source_metadata_is_scoped_and_forgetting_hides_original_event(env):
    msg = dict(
        role="user",
        content="indexed text",
        timestamp="2026-06-01T10:00:00",
        source_event=dict(
            id="one",
            session_id="june",
            time="2026-06-01 10:00",
            speaker="sam",
            source="ledger",
            text="original text",
        ),
    )
    numbered = await env.store.save_session(env.trace, 1, None, [msg])
    assert "source_event" not in numbered[0]
    ref = await add(env, env.context, "stored fact")
    uid = UUID(ref.split(":")[0])
    async with env.store.pool.acquire() as conn:
        await conn.execute(
            f"UPDATE memory_sources SET message_refs=$5 WHERE {SCOPE} AND memory_id=$4",
            *env.trace.args,
            uid,
            [dict(session_seq=1, message_no=1)],
        )
    other = env.trace.model_copy(update={"owner_id": "other"})
    await env.store.save_session(other, 1, None, [dict(msg, content="another owner")])
    batches, events, _, atoms, _, _ = await load_sources(env.context, "answer")
    assert events["one"]["content"] == "indexed text"
    assert atoms[ref]["time"] == "2026-06-01T10:00:00"
    assert atoms["raw:one"]["time"] == "2026-06-01 10:00"
    assert top_sessions(batches, "indexed", "2026-06-01T09:59:00Z") == []
    assert len(top_sessions(batches, "indexed", "2026-06-01T10:00:00Z")) == 1
    await env.store.forget(env.trace, uid, "user requested deletion")
    batches, *_ = await load_sources(env.context, "answer")
    assert not top_sessions(batches, "original", None)


@pytest.mark.asyncio
async def test_default_context_returns_whole_positions_and_honors_caller_budget(env):
    ctx = await session(
        env, 1, [dict(role="user", content=f"account record {i}") for i in range(16)]
    )
    refs = [await add(env, ctx, f"Account fact {i}") for i in range(16)]
    async with env.store.pool.acquire() as conn:
        for n, ref in enumerate(refs, 1):
            await conn.execute(
                f"UPDATE memory_sources SET message_refs=$5 WHERE {SCOPE} AND memory_id=$4",
                *env.trace.args,
                UUID(ref.split(":")[0]),
                [dict(session_seq=1, message_no=n)],
            )

    async def decide(body, *, call):
        return {
            key: (
                {"noul": 1.0}
                if spec["type"] == "noul"
                else {"choice": "ordinary" if key.startswith("I") else "skip"}
            )
            for key, spec in body["questions"].items()
        }

    selector = JevContextSelector(
        SimpleNamespace(evaluate=decide), retry=env.executor.retry
    )
    retriever = type(env.retriever)(
        env.store,
        env.indexer,
        env.retriever.config.model_copy(update={"text_k": 20, "vector_k": 20}),
    )
    builder = ConfirmedEvidenceContext(env.store, retriever, selector=selector)
    opts = dict(mode="auto", max_chars=None, reader_prompt=None, as_of=None)
    empty = await builder.build("which account?", replace(ctx, session_seq=0), **opts)
    assert empty.status == "empty"
    out = await builder.build("which account?", ctx, **opts)
    assert out.status == "confirmed" and out.route == "strict"
    assert len(out.slots) == len(out.items) == 15
    assert len({e for item in out.items for e in item.source_event_ids}) == 15
    assert "event_ids=[" in out.context
    limited = await builder.build("which account?", ctx, **(opts | {"max_chars": 1}))
    assert limited.status == "budget_exhausted" and limited.budget_exhausted
    assert limited.context == "" and not limited.items
