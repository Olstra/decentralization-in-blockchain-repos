from sqlmodel import Session, select

from src.data_collection.issue.models.issue_update import IssueUpdates


class IssueUpdatesRepository:
    @staticmethod
    def _get_or_create(session: Session, repo_id: int) -> IssueUpdates:
        updates = session.exec(
            select(IssueUpdates).where(IssueUpdates.repo_id == repo_id)
        ).first()

        if updates is None:
            updates = IssueUpdates(repo_id=repo_id)
            session.add(updates)
            session.flush()

        return updates

    @staticmethod
    def get_last_checkpoint(session: Session, repo_id: int) -> str | None:
        updates = session.exec(
            select(IssueUpdates).where(IssueUpdates.repo_id == repo_id)
        ).first()
        return updates.last_checkpoint if updates else None

    @staticmethod
    def save_checkpoint(
        session: Session,
        repo_id: int,
        cursor: str,
    ) -> None:
        updates = IssueUpdatesRepository._get_or_create(session, repo_id)
        updates.last_checkpoint = cursor

    @staticmethod
    def set_finished(
        session: Session,
        repo_id: int,
        finished: bool,
    ) -> None:
        updates = IssueUpdatesRepository._get_or_create(session, repo_id)
        updates.collection_finished = finished

    @staticmethod
    def is_finished(session: Session, repo_id: int) -> bool:
        updates = session.exec(
            select(IssueUpdates).where(IssueUpdates.repo_id == repo_id)
        ).first()
        return updates.collection_finished if updates else False
