from datetime import datetime

from pydantic import BaseModel

from app.schemas.resume import CustomizeResumeResponse


class HistorySummaryItem(BaseModel):
    """Lightweight history entry for listing saved runs."""

    id: str
    filename: str
    job_description_snippet: str
    tone: str
    match_score: int
    ats_score: int
    created_at: datetime


class HistoryDetailResponse(BaseModel):
    """Full saved resume customization entry."""

    id: str
    created_at: datetime
    tone: str
    job_description: str
    result: CustomizeResumeResponse
