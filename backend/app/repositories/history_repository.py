from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models.history import ResumeHistory


class HistoryRepository:
    """Data access repository for ResumeHistory records."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def create(
        self,
        *,
        user_id: str,
        filename: str,
        job_description: str,
        tone: str,
        match_score: int,
        ats_score: int,
        model_used: str,
        response_json: str,
    ) -> ResumeHistory:
        snippet = " ".join(job_description.split())[:180]
        item = ResumeHistory(
            user_id=user_id,
            filename=filename,
            job_description_snippet=snippet,
            job_description=job_description,
            tone=tone,
            match_score=match_score,
            ats_score=ats_score,
            model_used=model_used,
            response_json=response_json,
        )
        self._db.add(item)
        self._db.commit()
        self._db.refresh(item)
        return item

    def list_by_user(self, user_id: str, limit: int = 25) -> list[ResumeHistory]:
        stmt = (
            select(ResumeHistory)
            .where(ResumeHistory.user_id == user_id)
            .order_by(desc(ResumeHistory.created_at))
            .limit(limit)
        )
        return list(self._db.scalars(stmt).all())

    def get_by_id_for_user(self, history_id: str, user_id: str) -> ResumeHistory | None:
        stmt = select(ResumeHistory).where(
            ResumeHistory.id == history_id,
            ResumeHistory.user_id == user_id,
        )
        return self._db.scalar(stmt)

    def delete_for_user(self, history_id: str, user_id: str) -> bool:
        item = self.get_by_id_for_user(history_id, user_id)
        if item is None:
            return False
        self._db.delete(item)
        self._db.commit()
        return True
