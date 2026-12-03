import itertools
from logging import getLogger

from src.data_collection.pull_request.models.pull_request_review import (
    PullRequestReview,
)
from src.data_collection.repo.repo import Repo
from src.github_client.exceptions import GitHubClientError
from src.github_client.github_client import GitHubClient
from src.persistance.database import Database

_logger = getLogger(__name__)


class ReviewCollectionService:
    def __init__(self, database: Database, gh_client: GitHubClient) -> None:
        self.database = database
        self.gh_client = gh_client

    def collect(self, repos: list[Repo]) -> None:
        _logger.info("Started pull request reviewer data collection ...")

        for repo in repos:
            self._collect_repo(repo)

        _logger.info("Finished pull request reviewer data collection.")

    def _collect_repo(self, repo: Repo) -> None:
        _logger.info(
            "Collecting reviewers for repo=%s repo_id=%s ...", repo.name, repo.id
        )

        with self.database.session() as session:
            if self.database.pull_request_reviews_updates.is_finished(session, repo.id):
                _logger.info(
                    "Skipped reviewer collection for '%s'; already marked finished.",
                    repo.name,
                )
                return

            pull_requests = self.database.pull_request.get_pull_requests_for_repo(
                session, repo.id
            )

            for pr in pull_requests:
                if pr.reviewers_logins:
                    continue

                reviewers = self._get_approvers(repo, pr.number)
                if not reviewers:
                    _logger.info(
                        "No reviewers found for PR #%s in '%s'. Continuing ...",
                        pr.number,
                        repo.name,
                    )
                    continue

                self.database.pull_request.update_reviews(
                    session, repo.id, pr.number, reviewers
                )

                _logger.info(
                    "Added %s reviewers for PR #%s in '%s'.",
                    len(reviewers),
                    pr.number,
                    repo.name,
                )

            self.database.pull_request_reviews_updates.set_finished(
                session, repo.id, True
            )
            _logger.info("Finished collecting reviewers for '%s'.", repo.name)

    def _get_approvers(
        self, repo: Repo, pr_number: int
    ) -> list[PullRequestReview] | None:
        approvers: list[PullRequestReview] = []

        for page in itertools.count(1):
            try:
                reviews = self.gh_client.pull_requests.get_reviews(
                    repo.owner_login,
                    repo.name,
                    pr_number,
                    page=page,
                )
            except GitHubClientError:
                _logger.exception(
                    "Failed to fetch reviews for PR #%s in '%s'.",
                    pr_number,
                    repo.name,
                )
                return None

            if not reviews:
                break

            approvers.extend(self._parse_approvers(reviews))

        return approvers

    @staticmethod
    def _parse_approvers(reviews: list[dict]) -> list[PullRequestReview]:
        result = []

        if reviews:
            for r in reviews:
                user = r.get("user")
                if (
                    r.get("state") == "APPROVED"
                    and user
                    and user.get("id") is not None
                    and user.get("login") is not None
                ):
                    result.append(
                        PullRequestReview(user_id=user["id"], user_login=user["login"])
                    )

        return result
