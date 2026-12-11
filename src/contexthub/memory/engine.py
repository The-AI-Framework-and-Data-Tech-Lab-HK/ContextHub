"""Shared application memory runtime; owns no benchmark answers or scoring."""

from .calls import CallContext
from .context import ContextBuilder
from .public import MemoryIngestResult
from contexthub.errors import ConflictError


class MemoryEngine:
    def __init__(self, pipeline, *, context_selector=None, context_builder=ContextBuilder):
        self.pipeline = pipeline
        self.search_tool = pipeline.retriever.search_tool
        self.store = pipeline.store
        self.contexts = context_builder(self.store, pipeline.retriever, selector=context_selector)
        self.code_version = pipeline.code_version
        self._resources = None

    async def close(self):
        if self._resources is not None:
            await self._resources.aclose()

    async def ingest(
        self, scope, sequence, messages, *, timestamp=None, timeout_seconds=1800
    ):
        async with self.store.lease(scope):
            latest = await self.store.latest_session(scope)
            if sequence != latest + 1:
                raise ConflictError(f"expected_memory_sequence:{latest + 1}")
            await self.store.require_complete(scope, latest)
            refs = await self.pipeline.ingest(
                scope,
                sequence,
                messages,
                timestamp=timestamp,
                timeout_seconds=timeout_seconds,
            )
            return MemoryIngestResult(
                namespace=scope.namespace,
                sequence=sequence,
                memory_refs=[f"{uid}:{version}" for uid, version in refs],
            )

    async def context(self, scope, query, *, mode="auto", max_chars=None, reader_prompt=None, as_of=None):
        async with self.store.read_session(scope) as sequence:
            context = CallContext(self.store, scope, sequence, self.code_version)
            return await self.contexts.build(query, context, mode=mode, max_chars=max_chars,
                                             reader_prompt=reader_prompt, as_of=as_of)
