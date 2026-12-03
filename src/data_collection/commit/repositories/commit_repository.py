import logging

from pydantic import ValidationError
from sqlmodel import Session, select

from src.data_collection.commit.models.commit import Commit

_logger = logging.getLogger(__name__)


class CommitRepository:
    @staticmethod
    def get_hashes_for_repo(session: Session, repo_id: int) -> set[str]:
        stmt = select(Commit.hash).where(Commit.repo_id == repo_id)
        return set(session.exec(stmt).all())

    @staticmethod
    def save_commit(session: Session, data: dict, repo_id: int) -> None:
        # TODO: separate API DTO from Application model 'data' vs Commit obj
        commit_hash = data["sha"]

        existing = session.exec(
            select(Commit.id).where(
                Commit.repo_id == repo_id,
                Commit.hash == commit_hash,
            )
        ).first()

        if existing is not None:
            _logger.warning(
                "Commit %s already exists for repo_id=%s; skipping.",
                commit_hash,
                repo_id,
            )
            return

        try:
            commit = Commit.model_validate(
                {"source": data["commit"], "hash": commit_hash, "repo_id": repo_id}
            )
        except ValidationError:
            _logger.exception("Invalid commit data=%s for repo_id=%s", data, repo_id)
            raise

        session.add(commit)

    @staticmethod
    def commit(session: Session) -> None:
        session.commit()

    @staticmethod
    def get_commits_for_repo(session: Session, repo_id: int) -> list[Commit]:
        stmt = select(Commit).where(Commit.repo_id == repo_id)
        return list(session.exec(stmt).all())

    @staticmethod
    def get_all_commits(session: Session) -> list[Commit]:
        stmt = select(Commit)
        return list(session.exec(stmt).all())
