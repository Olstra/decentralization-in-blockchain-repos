from datetime import datetime
from zoneinfo import ZoneInfo

from sqlmodel import Session, select

from src.data_collection.pull_request.models.pull_request_reviews_updates import (
    PullRequestReviewsUpdates,
)


class PullRequestReviewsUpdatesRepository:
    @staticmethod
    def is_finished(session: Session, repo_id: int) -> bool:
        update = PullRequestReviewsUpdatesRepository.get_update(session, repo_id)
        return bool(update and update.collection_finished)

    @staticmethod
    def set_finished(session: Session, repo_id: int, finished: bool) -> None:
        update = PullRequestReviewsUpdatesRepository.get_update(session, repo_id)
        if update is None:
            update = PullRequestReviewsUpdates(repo_id=repo_id)

        update.collection_finished = finished
        update.last_updated_at = datetime.now(ZoneInfo("Europe/Zurich")).isoformat()
        session.add(update)

    @staticmethod
    def get_update(session: Session, repo_id: int) -> PullRequestReviewsUpdates | None:
        statement = select(PullRequestReviewsUpdates).where(
            PullRequestReviewsUpdates.repo_id == repo_id
        )
        return session.exec(statement).first()
