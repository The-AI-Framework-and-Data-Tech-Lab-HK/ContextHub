"""Search and tools request/response models."""

from typing import Literal

from pydantic import BaseModel, Field, model_validator

from contexthub.models.context import ContextLevel, ContextType, Scope


class SearchRequest(BaseModel):
    query: str
    source: Literal["contexts", "documents", "memory", "both"] = "contexts"
    namespace: str | None = Field(default=None, min_length=1, max_length=200)
    scope: list[Scope] | None = None
    context_type: list[ContextType] | None = None
    top_k: int = Field(default=10, ge=1, le=100)
    level: ContextLevel = ContextLevel.L1
    # Original-document passage fusion only; outer context-type fusion is separate.
    original_fusion: Literal["rrf", "weighted"] = "weighted"
    # Unsafe/debug reads are explicit. Normal retrieval serves only fresh,
    # current versions.
    include_stale: bool = False
    # Explain what was withheld instead of silently dropping it. Withheld nodes
    # never enter ``results``; they are reported separately as notices, so the
    # caller can say "this is no longer reliable" instead of showing a hole.
    # Has no effect when ``include_stale`` is set (then nothing is withheld).
    include_stale_notices: bool = False

    @model_validator(mode="after")
    def validate_source(self):
        if (self.source in ("memory", "both")) != (self.namespace is not None):
            raise ValueError("Supply namespace exactly when searching managed memory")
        if self.source == "memory" and (self.scope or self.context_type or self.include_stale or self.include_stale_notices):
            raise ValueError("Platform filters apply only to platform results")
        if self.source in ("documents", "both") and self.context_type not in (None, [ContextType.RESOURCE]):
            raise ValueError("Document search requires resource context type")
        return self


class SearchResult(BaseModel):
    uri: str
    context_type: str
    scope: str
    owner_space: str | None = None
    score: float
    l0_content: str | None = None
    l1_content: str | None = None
    l2_content: str | None = None
    status: str
    version: int
    validity_status: str = "fresh"
    tags: list[str] = Field(default_factory=list)
    snippet: str | None = None
    section_id: int | None = None
    # Half-open character range [start, end) in the versioned extracted original.
    snippet_offset: tuple[int, int] | None = None
    retrieval_strategy: str | None = None


class StaleNotice(BaseModel):
    """A node that was withheld because it is no longer valid, plus why.

    ``stale_content`` is the withheld node's own body — the value that *used* to
    be served.  It is reported as a superseded prior value, never as a servable
    result: it stays out of ``SearchResponse.results`` and is only ever rendered
    behind an explicit "no longer reliable" framing.
    """

    uri: str
    validity_status: str
    reason: str | None = None
    stale_content: str | None = None
    version: int | None = None
    # The nearest upstream node whose change invalidated this one: for a
    # multi-hop closure this is the immediate predecessor, not the original
    # root.  Absent when no unresolved invalidation names an upstream, or when
    # the caller cannot read that upstream.
    source_uri: str | None = None
    source_content: str | None = None


class MemorySearchHit(BaseModel):
    namespace: str
    ref: str
    version: int
    text: str
    type: Literal["fact", "rule"]
    score: float
    created_in_session: int
    basis_refs: list[str]


class SearchResponse(BaseModel):
    memory_results: list[MemorySearchHit] = Field(default_factory=list)
    results: list[SearchResult]
    total: int
    retrieval_id: str = Field(min_length=1)
    trace: dict = Field(default_factory=dict)
    # Populated only when the request set ``include_stale_notices``.
    stale_notices: list[StaleNotice] = Field(default_factory=list)


class ToolLsRequest(BaseModel):
    path: str
    include_stale: bool = False


class ToolReadRequest(BaseModel):
    uri: str
    level: ContextLevel = ContextLevel.L1
    version: int | None = None
    include_stale: bool = False


class ToolGrepRequest(BaseModel):
    query: str
    scope: list[Scope] | None = None
    context_type: list[ContextType] | None = None
    top_k: int = Field(default=5, ge=1, le=50)


class ToolStatRequest(BaseModel):
    uri: str
