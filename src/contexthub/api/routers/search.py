"""Search visible platform contexts and/or the caller's managed memory."""
from fastapi import APIRouter, Depends

from contexthub.api.deps import get_candidate_search, get_request_context
from contexthub.retrieval.candidates import CandidateSearch
from contexthub.models.request import RequestContext
from contexthub.models.search import SearchRequest, SearchResponse

router = APIRouter(prefix="/api/v1", tags=["search"])


@router.post("/search")
async def search(
    body: SearchRequest,
    service: CandidateSearch = Depends(get_candidate_search),
    ctx: RequestContext = Depends(get_request_context),
) -> SearchResponse:
    return await service.search(body, ctx)
