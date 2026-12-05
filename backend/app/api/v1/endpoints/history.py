from fastapi import APIRouter, Response, status

from app.api.deps import CurrentUserDep, HistoryRepoDep
from app.core.exceptions import NotFoundError
from app.schemas.history import HistoryDetailResponse, HistorySummaryItem
from app.schemas.resume import CustomizeResumeResponse

router = APIRouter()


@router.get(
    "",
    response_model=list[HistorySummaryItem],
    summary="List saved resume customizations for the signed-in user",
)
def list_history(
    current_user: CurrentUserDep,
    history_repo: HistoryRepoDep,
) -> list[HistorySummaryItem]:
    """Return saved resume tailoring runs ordered newest-first."""
    items = history_repo.list_by_user(current_user.id)
    return [
        HistorySummaryItem(
            id=item.id,
            filename=item.filename,
            job_description_snippet=item.job_description_snippet,
            tone=item.tone,
            match_score=item.match_score,
            ats_score=item.ats_score,
            created_at=item.created_at,
        )
        for item in items
    ]


@router.get(
    "/{history_id}",
    response_model=HistoryDetailResponse,
    summary="Get a saved resume customization by ID",
)
def get_history_detail(
    history_id: str,
    current_user: CurrentUserDep,
    history_repo: HistoryRepoDep,
) -> HistoryDetailResponse:
    """Return full saved customization details for the authenticated user."""
    item = history_repo.get_by_id_for_user(history_id, current_user.id)
    if item is None:
        raise NotFoundError("Saved resume history item not found.")

    parsed_result = CustomizeResumeResponse.model_validate_json(item.response_json)
    return HistoryDetailResponse(
        id=item.id,
        created_at=item.created_at,
        tone=item.tone,
        job_description=item.job_description,
        result=parsed_result,
    )


@router.delete(
    "/{history_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a saved resume customization",
)
def delete_history_item(
    history_id: str,
    current_user: CurrentUserDep,
    history_repo: HistoryRepoDep,
) -> Response:
    """Delete a saved history item owned by the authenticated user."""
    deleted = history_repo.delete_for_user(history_id, current_user.id)
    if not deleted:
        raise NotFoundError("Saved resume history item not found.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
