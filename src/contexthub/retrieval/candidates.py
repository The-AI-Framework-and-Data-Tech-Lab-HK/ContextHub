"""Candidate search shared by application tools and in-process memory engines."""

from collections.abc import Collection, Sequence
from dataclasses import dataclass
from uuid import UUID, uuid4

from contexthub.errors import ServiceUnavailableError
from contexthub.memory.schemas import MemoryScope
from contexthub.models.context import ContextType
from contexthub.models.search import SearchRequest, SearchResponse


@dataclass(frozen=True)
class MemoryQuery:
    text: str
    purpose: str
    through_session: int
    entities: Sequence[str] = ()
    exclude_session: bool = False
    memory_type: str | None = None
    accepted_only: bool = False
    exclude_id: UUID | str | None = None
    limit: int | None = None
    exclude_refs: Collection[str] = ()
    query_vector: str | None = None
    topics: Sequence[str] = ()
    candidate_union: bool = False
    grounded_entity: str | None = None


class CandidateSearch:
    """Each branch owns its storage, eligibility checks and ranking."""

    def __init__(self, *, memory=None, platform=None, repo=None):
        self.memory = memory
        self.platform = platform
        self.repo = repo

    async def search(self, request: MemoryQuery | SearchRequest, context):
        if isinstance(request, MemoryQuery):
            if self.memory is None:
                raise ServiceUnavailableError("memory_disabled")
            return await self.memory.retrieve(request, context)
        memory_hits = []
        if request.source in ("memory", "both"):
            if self.memory is None:
                raise ServiceUnavailableError("memory_disabled")
            scope = MemoryScope(tenant_id=context.account_id, owner_id=context.agent_id,
                                namespace=request.namespace)
            memory_hits = await self.memory.search_current(scope, request.query, request.top_k)
            if request.source == "memory":
                return SearchResponse(results=[], total=len(memory_hits), memory_results=memory_hits,
                                      retrieval_id=str(uuid4()))
        if self.platform is None:
            raise ServiceUnavailableError("platform_search_disabled")
        if request.source in ("documents", "both"):
            request = request.model_copy(update={"context_type": [ContextType.RESOURCE]})
        async with self.repo.session(context.account_id) as db:
            result = await self.platform.search(db, request, context)
        result.memory_results = memory_hits
        result.total += len(memory_hits)
        return result
