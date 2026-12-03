import logging

from sqlmodel import Session, select

from src.data_collection.commit.models.commit import Commit

_logger = logging.getLogger(__name__)


class CommitDataQualityError(ValueError):
    pass


class CommitDataQualityService:
    def run_quality_checks(self, session: Session, repo_id: int | None = None) -> None:
        _logger.info("Running 'commit' quality checks ...")

        self._check_for_commits_without_author(session, repo_id)

        _logger.info("All 'commit' quality checks passed.")

    @staticmethod
    def _check_for_commits_without_author(
        session: Session, repo_id: int | None = None
    ) -> None:
        stmt = select(Commit).where(
            Commit.author_name.is_(None),
            Commit.author_email.is_(None),
        )

        if repo_id is not None:
            stmt = stmt.where(Commit.repo_id == repo_id)

        result = list(session.exec(stmt).all())

        if result:
            commit_details = [
                f"hash={commit.hash}, repo_id={commit.repo_id}" for commit in result
            ]
            message = (
                f"Found {len(result)} commit(s) without author name and email: "
                + "; ".join(commit_details)
            )
            _logger.error(message)
            raise CommitDataQualityError(message)
