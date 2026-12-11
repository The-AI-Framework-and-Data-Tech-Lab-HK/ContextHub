"""Routing checks at the same SDK/HTTP and Python boundaries the agents use."""
from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from pydantic import ValidationError

from contexthub.models.context import ContextType
from contexthub.models.search import SearchRequest, SearchResponse
from contexthub.retrieval.candidates import MemoryQuery
from .helpers import add, session
from .test_application import client_for, engine_for


@pytest.mark.asyncio
async def test_memory_miss_never_opens_platform_session(env, monkeypatch):
    engine = engine_for(env)
    tool = engine.search_tool
    searches = []
    search = tool.search

    async def observed(request, context):
        searches.append(request)
        return await search(request, context)

    def unexpected_document_session(*args):
        pytest.fail("Memory-only query opened a platform session")

    monkeypatch.setattr(tool, "search", observed)
    tool.repo = SimpleNamespace(session=unexpected_document_session)
    tool.platform = object()
    async with client_for(env, engine) as client:
        empty = await client.search("report", source="memory", namespace=env.trace.namespace)
        assert empty.total == 0
        context = await session(env, 1)
        await env.store.record(context, "session.complete", {})
        miss = await client.search("patents", source="memory", namespace=env.trace.namespace)
        assert miss.total == 0
    await engine.context(env.trace, "patents")
    assert any(isinstance(query, MemoryQuery) for query in searches)


@pytest.mark.asyncio
async def test_documents_and_both_keep_separate_ranks_and_identity_scope(env):
    engine = engine_for(env)
    tool = engine.search_tool
    context = await session(env, 1)
    ref = await add(env, context, "Submit the report by Friday")
    await env.store.record(context, "session.complete", {})
    document_requests = []

    @asynccontextmanager
    async def platform_session(account):
        assert account == env.trace.tenant_id
        yield object()

    async def documents(db, request, ctx):
        assert request.context_type == [ContextType.RESOURCE]
        document_requests.append(request.query)
        return SearchResponse(retrieval_id="doc-search", results=[dict(
            uri="ctx://team/reports", context_type="resource", scope="team",
            score=0.8, version=1, status="active", snippet="Reports due on Friday",
        )], total=1)

    tool.repo = SimpleNamespace(session=platform_session)
    tool.platform = SimpleNamespace(search=documents)
    native = tool.memory.retrieve
    tool.memory.retrieve = AsyncMock(wraps=native)
    async with client_for(env, engine) as client:
        docs = await client.search("report", source="documents")
        assert docs.total == 1 and not docs.memory_results
        tool.memory.retrieve.assert_not_awaited()
        both = await client.search("report", source="both", namespace=env.trace.namespace, top_k=1)
        assert both.total == 2
        assert [r.uri for r in both.results] == ["ctx://team/reports"]
        assert [h.ref for h in both.memory_results] == [ref]
        tool.memory.retrieve.assert_awaited_once()
    for identity in ({"owner_id": "different-agent"}, {"tenant_id": "different-account"}):
        async with client_for(env, engine, **identity) as client:
            other = await client.search("report", source="memory", namespace=env.trace.namespace)
            assert other.total == 0
    assert document_requests == ["report", "report"]


@pytest.mark.parametrize("options", [
    {"source": "memory"},
    {"source": "both"},
    {"source": "documents", "namespace": "private"},
    {"source": "memory", "namespace": "private", "include_stale": True},
    {"source": "both", "namespace": "private", "context_type": ["skill"]},
])
def test_invalid_search_scope_is_rejected(options):
    with pytest.raises(ValidationError):
        SearchRequest(query="deadline", **options)
