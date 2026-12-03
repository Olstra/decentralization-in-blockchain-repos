from abc import ABC, abstractmethod
from datetime import datetime
from zoneinfo import ZoneInfo

from sqlmodel import Session, select

from src.data_collection.update_status.update_status import UpdateStatus


class UpdateStatusRepository[UpdateStatusT: UpdateStatus](ABC):
    @property
    @abstractmethod
    def model(self) -> type[UpdateStatusT]:
        """Return the status model this repository persists."""
        raise NotImplementedError

    def get_last_checkpoint(self, session: Session, repo_id: int) -> int:
        update = self.get_update(session, repo_id)
        return update.last_checkpoint if update else 0

    def is_finished(self, session: Session, repo_id: int) -> bool:
        update = self.get_update(session, repo_id)
        return bool(update and update.collection_finished)

    def set_finished(self, session: Session, repo_id: int, finished: bool) -> None:
        update = self.get_update(session, repo_id)
        if update is None:
            update = self.model(repo_id=repo_id)

        update.collection_finished = finished
        update.last_updated_at = datetime.now(ZoneInfo("Europe/Zurich")).isoformat()

        self._save(session, update)

    def save_checkpoint(
        self,
        session: Session,
        repo_id: int,
        page: int,
        finished: bool | None = None,
    ) -> None:
        update = self.get_update(session, repo_id)
        if update is None:
            update = self.model(repo_id=repo_id)

        update.last_checkpoint = page
        if finished is not None:
            update.collection_finished = finished

        self._save(session, update)

    def get_update(self, session: Session, repo_id: int) -> UpdateStatusT | None:
        statement = select(self.model).where(self.model.repo_id == repo_id)
        return session.exec(statement).first()

    @staticmethod
    def _save(session: Session, update: UpdateStatus) -> None:
        session.add(update)
        session.commit()
