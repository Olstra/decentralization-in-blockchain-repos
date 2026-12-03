import itertools
from logging import getLogger

from src.data_collection.pull_request.services.review_collection_service import (
    ReviewCollectionService,
)
from src.data_collection.repo.repo import Repo
from src.github_client.exceptions import GitHubClientError
from src.github_client.github_client import GitHubClient
from src.persistance.database import Database

_logger = getLogger(__name__)


class PullRequestCollectionService:
    def __init__(self, database: Database, gh_client: GitHubClient) -> None:
        self.database = database
        self.gh_client = gh_client
        self.review_collection_service = ReviewCollectionService(database, gh_client)

    def collect(self, repos: list[Repo]) -> None:
        _logger.info("Started pull request data collection ...")

        for repo in repos:
            with self.database.session() as session:
                if self.database.pull_request_updates.is_finished(session, repo.id):
                    _logger.info(
                        "Pull request collection for '%s' already done, skipping this repo ...",
                        repo.name,
                    )
                    continue

                start_page = (
                    self.database.pull_request_updates.get_last_checkpoint(
                        session, repo.id
                    )
                    + 1
                )

            _logger.info("Processing pull requests for '%s' ...", repo.name)

            for page in itertools.count(start_page):
                try:
                    pull_requests = self.gh_client.pull_requests.get(
                        owner=repo.owner_login,
                        repo_name=repo.name,
                        page=page,
                    )
                except GitHubClientError:
                    _logger.exception(
                        "Failed to fetch pull requests for '%s'.", repo.name
                    )
                    break

                with self.database.session() as session:
                    if not pull_requests:
                        self.database.pull_request_updates.set_finished(
                            session, repo.id, True
                        )
                        session.commit()
                        break

                    for pull_request in pull_requests:
                        self.database.pull_request.save_pull_request(
                            session, pull_request, repo.id
                        )

                    self.database.pull_request_updates.save_checkpoint(
                        session, repo.id, page
                    )
                    session.commit()
                    _logger.info(
                        "Processed %s pull requests for '%s', continuing...",
                        len(pull_requests),
                        repo.name,
                    )

            _logger.info("Finished processing pull requests for '%s'.", repo.name)

        _logger.info("Finished collecting pull request data.")

    def collect_reviewers(self, repos: list[Repo]) -> None:
        self.review_collection_service.collect(repos)
