"""Candidate coverage, typed judgments and shared answer selection on real PG."""

import json
from uuid import UUID

import httpx
import pytest

from contexthub.llm.jev_client import JevClient
from contexthub.memory.context import ContextBuilder
from contexthub.memory.contracts import ref_of
from contexthub.memory.jev_context_selector import JevContextSelector
from contexthub.memory.retriever import SearchHit, fuse
from contexthub.memory.schemas import RetrievalConfig
from integrations.memebench.memory_research.cli import decision_retry_policy
from integrations.memebench.memory_research.runner import MemoryAnswerer
from .helpers import add, row, session


def candidate(i, version=1):
    return dict(memory_id=UUID(int=i), version=version, timestamp=None,
                created_in_session=1)


def test_union_keeps_single_channel_tail_and_exact_versions():
    text = [candidate(i) for i in range(1, 21)]
    vector = [candidate(i) for i in range(11, 31)]
    entity = [candidate(30), candidate(31), candidate(1, 2)]
    cfg = RetrievalConfig(text_k=20, vector_k=20, hybrid_limit=20,
                          entity_k=10, rrf_c=60, topic_similarity_threshold=.8)
    baseline = fuse(text, vector, entity, "answer", cfg)
    union = fuse(text, vector, entity, "answer", cfg, candidate_union=True)
    assert len(union) == 32 > len(baseline)
    assert len({ref_of(h.memory) for h in union}) == len(union)
    assert {ref_of(h.memory) for h in union} == {ref_of(r) for r in text+vector+entity}
    last = next(h for h in union if h.memory["memory_id"] == UUID(int=30))
    assert last.channels == ("vector", "entity")


@pytest.mark.asyncio
async def test_typed_selection_cap_threshold_audit_and_unchanged_assertions(env):
    context = await session(env, 1)
    refs = [await add(env, context, f"Record {i}: the event's organizer is person {i}.")
            for i in range(18)]
    hits = [SearchHit(await row(env, r), i / 100, ("entity",)) for i, r in enumerate(refs)]
    requests = []

    def handler(request):
        payload = json.loads(request.content)
        requests.append(payload)
        assert set(payload["state"]) == {"policy", "question", "memories"}
        assert all(set(m) == {"text", "type", "status", "temporal_scope"}
                   for m in payload["state"]["memories"].values())
        return httpx.Response(200, json={"model": "jev-1.13.0", "answers": {
            label: {"type": "noul", "noul": .49 if label == "M1" else .8}
            for label in payload["questions"]},
            "usage": {"input_tokens": 100, "output_tokens": 18}})

    client = JevClient("fixture", transport=httpx.MockTransport(handler))
    selector = JevContextSelector(client, retry=decision_retry_policy("jev"))
    try:
        chosen = await selector.select("Who organizes the event?", hits, context, purpose="answer")
        assert len(chosen) == 15
        excluded = sorted(hits, key=lambda h: ref_of(h.memory))[0]
        assert excluded not in chosen
        assert chosen == sorted([h for h in hits if h is not excluded], key=lambda h: -h.score)[:15]
        assert all(any(h is original for original in hits) for h in chosen)
        assert await selector.select("Anything?", [], context, purpose="answer") == []
        assert len(requests) == 1
        async with env.store.pool.acquire() as conn:
            records = await conn.fetch("SELECT payload FROM memory_steps WHERE tenant_id=$1 AND stage='context_selection.output'", env.trace.tenant_id)
        assert records[0]["payload"]["selected_refs"] == [ref_of(h.memory) for h in chosen]
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_live_union_eligibility_and_shared_meme_context(env):
    context = await session(env, 1)
    for i in range(25):
        await add(env, context, f"Workshop organizer {i}", type="rule" if i == 0 else "fact")
    for status in ("deleted", "stale"):
        await add(env, context, "Workshop excluded", status=status)
    await add(env, context, "Workshop unaccepted", accepted=False)
    await add(env, context, "Workshop historical", scope="historical")
    baseline = await env.retriever.search("Workshop", context, through_session=1, purpose="answer")
    union = await env.retriever.search("Workshop", context, through_session=1, purpose="answer", candidate_union=True)
    assert {ref_of(h.memory) for h in baseline} <= {ref_of(h.memory) for h in union}
    assert all(h.memory["status"] == "fresh" and h.memory["accepted"]
               and h.memory["temporal_scope"] == "current" for h in union)

    class Selector:
        async def select(self, question, hits, context, *, purpose):
            assert {ref_of(h.memory) for h in hits} == {ref_of(h.memory) for h in union}
            return hits[-3:]

    contexts = ContextBuilder(env.store, env.retriever, selector=Selector())
    answerer = MemoryAnswerer(env.store, env.retriever, None, None, contexts=contexts)
    assert answerer.contexts is contexts
    selection = await answerer.contexts.select("Workshop", context)
    assert [m["ref"] for m in selection.materials] == [ref_of(h.memory) for h in union[-3:]]
    with pytest.raises(ValueError, match="only for answering"):
        await env.retriever.search("Workshop", context, through_session=1, purpose="p2", candidate_union=True)
