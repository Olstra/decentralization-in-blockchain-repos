import logging

from pydantic import ValidationError
from sqlmodel import Session, select

from src.data_collection.pull_request.models.pull_request import PullRequest
from src.data_collection.pull_request.models.pull_request_review import (
    PullRequestReview,
)

_logger = logging.getLogger(__name__)


class PullRequestRepository:
    @staticmethod
    def save_pull_request(
        session: Session,
        data: dict,
        repo_id: int,
    ) -> None:
        pr_number = data["number"]

        existing = session.exec(
            select(PullRequest.number).where(
                PullRequest.repo_id == repo_id,
                PullRequest.number == pr_number,
            )
        ).first()

        if existing is not None:
            _logger.warning(
                "Pull request #%s already exists for repo_id=%s; skipping.",
                pr_number,
                repo_id,
            )
            return
        try:
            pull_request = PullRequest.model_validate(
                {"source": data, "repo_id": repo_id}
            )
        except ValidationError:
            _logger.exception("Invalid pr data=%s for repo_id=%s", data, repo_id)
            raise

        session.add(pull_request)

    @staticmethod
    def get_pull_requests_for_repo(session: Session, repo_id: int) -> list[PullRequest]:
        statement = select(PullRequest).where(PullRequest.repo_id == repo_id)
        return list(session.exec(statement).all())

    @staticmethod
    def update_reviews(
        session: Session,
        repo_id: int,
        pr_number: int,
        reviews: list[PullRequestReview],
    ) -> None:
        pull_request = session.exec(
            select(PullRequest).where(
                PullRequest.repo_id == repo_id,
                PullRequest.number == pr_number,
            )
        ).first()

        if pull_request is None:
            _logger.warning(
                "Pull request #%s not found for repo_id=%s; reviews were not saved.",
                pr_number,
                repo_id,
            )
            return

        pull_request.reviewers_ids = [review.user_id for review in reviews]
        pull_request.reviewers_logins = [review.user_login for review in reviews]
        session.add(pull_request)
