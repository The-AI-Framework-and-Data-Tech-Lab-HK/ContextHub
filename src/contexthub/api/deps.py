"""FastAPI dependencies: RequestContext assembly and DB session."""

from __future__ import annotations

from collections.abc import AsyncIterator

from fastapi import Depends, Header, Request

from contexthub.db.repository import ScopedRepo
from contexthub.models.request import RequestContext
from contexthub.services.acl_service import ACLService
from contexthub.services.audit_service import AuditService
from contexthub.services.context_service import ContextService
from contexthub.services.indexer_service import IndexerService
from contexthub.services.lifecycle_service import LifecycleService
from contexthub.services.lifecycle_scheduler import LifecycleScheduler
from contexthub.services.memory_service import MemoryService
from contexthub.retrieval.candidates import CandidateSearch
from contexthub.services.retrieval_service import RetrievalService
from contexthub.services.skill_service import SkillService
from contexthub.services.masking_service import MaskingService
from contexthub.store.context_store import ContextStore
from contexthub.services.catalog_sync_service import CatalogSyncService
from contexthub.services.feedback_service import FeedbackService
from contexthub.services.document_ingester import LongDocumentIngester
from contexthub.services.share_service import ShareService
from contexthub.enforcement.service import EnforcementService


async def get_request_context(
    x_account_id: str = Header(..., alias="X-Account-Id"),
    x_agent_id: str = Header(..., alias="X-Agent-Id"),
    if_match: int | None = Header(None, alias="If-Match"),
) -> RequestContext:
    return RequestContext(
        account_id=x_account_id,
        agent_id=x_agent_id,
        expected_version=if_match,
    )


async def get_db(
    request: Request,
    ctx: RequestContext = Depends(get_request_context),
) -> AsyncIterator[ScopedRepo]:
    async with request.app.state.repo.session(ctx.account_id) as db:
        yield db


def get_context_service(request: Request) -> ContextService:
    return request.app.state.context_service


def get_context_store(request: Request) -> ContextStore:
    return request.app.state.context_store


def get_acl_service(request: Request) -> ACLService:
    return request.app.state.acl_service


def get_memory_service(request: Request) -> MemoryService:
    return request.app.state.memory_service


def get_skill_service(request: Request) -> SkillService:
    return request.app.state.skill_service


def get_candidate_search(request: Request) -> CandidateSearch:
    return request.app.state.candidate_search


def get_retrieval_service(request: Request) -> RetrievalService:
    return request.app.state.retrieval_service


def get_indexer_service(request: Request) -> IndexerService:
    return request.app.state.indexer_service


def get_lifecycle_service(request: Request) -> LifecycleService:
    return request.app.state.lifecycle_service


def get_lifecycle_scheduler(request: Request) -> LifecycleScheduler | None:
    return getattr(request.app.state, "lifecycle_scheduler", None)


def get_masking_service(request: Request) -> MaskingService:
    return request.app.state.masking_service


def get_catalog_sync_service(request: Request) -> CatalogSyncService:
    return request.app.state.catalog_sync_service


def get_audit_service(request: Request) -> AuditService:
    return request.app.state.audit_service


def get_share_service(request: Request) -> ShareService:
    return request.app.state.share_service


def get_feedback_service(request: Request) -> FeedbackService:
    return request.app.state.feedback_service


def get_document_ingester(request: Request) -> LongDocumentIngester:
    return request.app.state.document_ingester


def get_enforcement_service(request: Request) -> EnforcementService:
    return request.app.state.enforcement_service


def get_memory_engine(request: Request):
    from contexthub.errors import ServiceUnavailableError
    engine = getattr(request.app.state, "memory_engine", None)
    if engine is None:
        raise ServiceUnavailableError("memory_disabled")
    return engine
