"""SDK-owned Pydantic models mirroring ContextHub server response shapes.

These models are independent of the server codebase — they are derived from
the server's actual HTTP response contracts, not re-exported from it.
"""

from __future__ import annotations

import enum
from datetime import datetime
from uuid import UUID
from typing import Literal

from pydantic import BaseModel, Field, ConfigDict


# ── Enums (mirroring server enums) ──────────────────────────────────────


class ContextLevel(str, enum.Enum):
    L0 = "L0"
    L1 = "L1"
    L2 = "L2"


class ContextType(str, enum.Enum):
    TABLE_SCHEMA = "table_schema"
    SKILL = "skill"
    MEMORY = "memory"
    RESOURCE = "resource"


class Scope(str, enum.Enum):
    DATALAKE = "datalake"
    TEAM = "team"
    AGENT = "agent"
    USER = "user"


class ContextStatus(str, enum.Enum):
    ACTIVE = "active"
    STALE = "stale"
    ARCHIVED = "archived"
    DELETED = "deleted"
    PENDING_REVIEW = "pending_review"


class SkillVersionStatus(str, enum.Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    DEPRECATED = "deprecated"


class FeedbackOutcome(str, enum.Enum):
    ADOPTED = "adopted"
    IGNORED = "ignored"
    CORRECTED = "corrected"
    IRRELEVANT = "irrelevant"


# ── Context models ──────────────────────────────────────────────────────


class ContextRecord(BaseModel):
    """Full context record as returned by create/update endpoints."""

    id: UUID
    uri: str
    context_type: ContextType
    scope: Scope
    owner_space: str | None = None
    account_id: str
    l0_content: str | None = None
    l1_content: str | None = None
    l2_content: str | None = None
    file_path: str | None = None
    status: ContextStatus = ContextStatus.ACTIVE
    version: int = 1
    tags: list[str] = Field(default_factory=list)
    created_at: datetime | None = None
    updated_at: datetime | None = None
    last_accessed_at: datetime | None = None
    stale_at: datetime | None = None
    archived_at: datetime | None = None
    deleted_at: datetime | None = None
    active_count: int = 0
    adopted_count: int = 0
    ignored_count: int = 0


class ContextReadResult(BaseModel):
    """Non-skill context read result."""

    uri: str
    level: ContextLevel
    content: str


class ResolvedSkillReadResult(BaseModel):
    """Skill context read result with version resolution."""

    uri: str
    version: int
    content: str
    status: SkillVersionStatus
    advisory: str | None = None


class ContextStat(BaseModel):
    """Context stat information."""

    id: UUID
    uri: str
    context_type: ContextType
    scope: Scope
    owner_space: str | None = None
    status: ContextStatus
    version: int
    tags: list[str] = Field(default_factory=list)
    active_count: int
    adopted_count: int
    ignored_count: int
    created_at: datetime | None = None
    updated_at: datetime | None = None
    last_accessed_at: datetime | None = None


class DependencyRecord(BaseModel):
    """A dependency entry returned by /contexts/{uri}/deps."""

    dep_type: str
    pinned_version: int | None = None
    dependent_uri: str
    dependency_uri: str


# ── Search models ───────────────────────────────────────────────────────


class SearchResult(BaseModel):
    uri: str
    context_type: ContextType
    scope: Scope
    owner_space: str | None = None
    score: float
    l0_content: str | None = None
    l1_content: str | None = None
    l2_content: str | None = None
    status: ContextStatus
    version: int
    validity_status: str = "fresh"
    tags: list[str] = Field(default_factory=list)
    snippet: str | None = None
    section_id: int | None = None
    # Half-open character range [start, end) in the versioned extracted original.
    snippet_offset: tuple[int, int] | None = None
    retrieval_strategy: str | None = None


class StaleNotice(BaseModel):
    """Why a matching node was withheld, so the caller can say so.

    ``stale_content`` is a superseded prior value, never a servable one.
    """

    uri: str
    validity_status: str
    reason: str | None = None
    stale_content: str | None = None
    version: int | None = None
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
    stale_notices: list[StaleNotice] = Field(default_factory=list)


# ── Feedback / quality models (Phase 3) ─────────────────────────────────


class ContextFeedbackRecord(BaseModel):
    id: int
    context_id: UUID
    retrieval_id: str
    actor: str
    retrieved_at: datetime | None = None
    outcome: FeedbackOutcome
    metadata: dict | None = None
    account_id: str
    created_at: datetime | None = None


class QualityReportItem(BaseModel):
    context_id: UUID
    uri: str
    context_type: str
    scope: str
    active_count: int
    adopted_count: int
    ignored_count: int
    adoption_rate: float
    quality_score: float


class QualityReport(BaseModel):
    items: list[QualityReportItem]
    total: int
    min_active_count: int
    max_adoption_rate: float


# ── Lifecycle models (Phase 3) ──────────────────────────────────────────


class LifecyclePolicyRecord(BaseModel):
    context_type: ContextType
    scope: Scope
    stale_after_days: int = 0
    archive_after_days: int = 0
    delete_after_days: int = 0
    account_id: str
    updated_at: datetime | None = None


class LifecycleTransitionResult(BaseModel):
    ok: bool
    context_uri: str
    target_status: ContextStatus


class OkResult(BaseModel):
    ok: bool


# ── Document models (Phase 3) ───────────────────────────────────────────


class DocumentSectionSummary(BaseModel):
    section_id: int
    parent_id: int | None = None
    title: str
    depth: int
    summary: str | None = None
    start_offset: int | None = None
    end_offset: int | None = None
    token_count: int | None = None


class DocumentIngestResponse(BaseModel):
    context_id: UUID
    uri: str
    section_count: int
    file_path: str


class DocumentSectionReadResult(BaseModel):
    context_id: UUID
    section_id: int
    title: str
    content: str
    start_offset: int | None = None
    end_offset: int | None = None


# ── Memory models ───────────────────────────────────────────────────────


class MemoryRecord(BaseModel):
    """Memory summary as returned by GET /api/v1/memories."""

    uri: str
    l0_content: str | None = None
    status: ContextStatus
    version: int
    tags: list[str] = Field(default_factory=list)
    created_at: datetime | None = None
    updated_at: datetime | None = None


# ── Skill models ────────────────────────────────────────────────────────


class SkillVersionRecord(BaseModel):
    skill_id: UUID
    version: int
    content: str
    changelog: str | None = None
    is_breaking: bool = False
    status: SkillVersionStatus = SkillVersionStatus.DRAFT
    published_by: str | None = None
    published_at: datetime | None = None


class SkillSubscriptionRecord(BaseModel):
    id: int | None = None
    agent_id: str
    skill_id: UUID
    pinned_version: int | None = None
    account_id: str
    created_at: datetime | None = None


# ── Policy / ACL models (Phase 2) ───────────────────────────────────────


class PolicyEffect(str, enum.Enum):
    ALLOW = "allow"
    DENY = "deny"


class PolicyAction(str, enum.Enum):
    READ = "read"
    WRITE = "write"
    ADMIN = "admin"


class AccessPolicyRecord(BaseModel):
    """ACL policy as returned by Admin API."""

    id: UUID
    resource_uri_pattern: str
    principal: str
    effect: PolicyEffect
    actions: list[PolicyAction]
    conditions: dict | None = None
    field_masks: list[str] | None = None
    priority: int = 0
    account_id: str
    created_at: datetime | None = None
    updated_at: datetime | None = None
    created_by: str | None = None


# ── Audit models (Phase 2) ──────────────────────────────────────────────


class AuditAction(str, enum.Enum):
    WRITE = "write"
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    PROMOTE = "promote"
    PUBLISH = "publish"
    ACCESS_DENIED = "access_denied"
    POLICY_CHANGE = "policy_change"
    LIFECYCLE_TRANSITION = "lifecycle_transition"
    ENFORCEMENT = "enforcement"
    READ = "read"
    SEARCH = "search"
    LS = "ls"
    STAT = "stat"
    FEEDBACK = "feedback"


class AuditResult(str, enum.Enum):
    SUCCESS = "success"
    DENIED = "denied"
    ERROR = "error"


class AuditEntryRecord(BaseModel):
    """Audit log entry as returned by Admin API."""

    id: UUID
    timestamp: datetime | None = None
    actor: str
    action: AuditAction
    resource_uri: str | None = None
    context_used: list[str] | None = None
    result: AuditResult
    metadata: dict | None = None
    account_id: str
    ip_address: str | None = None
    request_id: UUID | None = None



# Managed memory public API; no server dependency.


class MemorySourceEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(min_length=1)
    session_id: str = Field(min_length=1)
    time: str | None = None
    source: str
    speaker: str
    text: str


class MemoryMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")
    role: Literal["user", "assistant", "system", "tool"]
    content: str = Field(min_length=1)
    timestamp: str | None = None
    source_event: MemorySourceEvent | None = None


class MemoryIngestRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    namespace: str = Field(min_length=1, max_length=200)
    sequence: int = Field(ge=1)
    messages: list[MemoryMessage] = Field(min_length=1)
    timestamp: str | None = None


class MemoryIngestResult(BaseModel):
    namespace: str
    sequence: int
    status: Literal["complete"] = "complete"
    memory_refs: list[str]


class MemoryContextRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    namespace: str = Field(min_length=1, max_length=200)
    query: str = Field(min_length=1)
    mode: Literal["auto", "answer", "policy", "history"] = "auto"
    max_chars: int | None = Field(default=None, ge=1)


class MemorySourceMessage(BaseModel):
    session_seq: int = Field(ge=1)
    message_no: int = Field(ge=1)


class MemoryContextItem(BaseModel):
    ref: str
    text: str
    type: Literal["fact", "rule", "event"]
    origin: Literal["extracted", "derived", "source"]
    status: Literal["fresh", "stale"]
    temporal_scope: Literal["current", "historical"]
    source_sessions: list[int]
    source_event_ids: list[str] = Field(default_factory=list)
    source_messages: list[MemorySourceMessage]
    basis_refs: list[str]


class MemoryContextResult(BaseModel):
    status: Literal["confirmed", "empty", "insufficient_positions", "budget_exhausted", "jev_input_overflow"] | None = None
    route: Literal["strict", "rank_input_overflow", "initial_budget_overflow"] | None = None
    slots: list[list[str]] = Field(default_factory=list)
    namespace: str
    sequence: int
    mode: Literal["answer", "policy", "history"]
    context: str
    items: list[MemoryContextItem]
    budget_exhausted: bool
