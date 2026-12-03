import itertools
from logging import getLogger

from src.data_collection.repo.repo import Repo
from src.github_client.exceptions import GitHubClientError
from src.github_client.github_client import GitHubClient
from src.persistance.database import Database

_logger = getLogger(__name__)


class CommitCollectionService:
    def __init__(self, database: Database, gh_client: GitHubClient) -> None:
        self.database = database
        self.gh_client = gh_client

    def collect(self, repos: list[Repo]) -> None:
        _logger.info("Started commit data collection ...")

        for repo in repos:
            with self.database.session() as session:
                if self.database.commit_updates.is_finished(session, repo.id):
                    _logger.info(
                        "Commit collection for '%s' already done, skipping this repo ...",
                        repo.name,
                    )
                    continue

                start_page = (
                    self.database.commit_updates.get_last_checkpoint(session, repo.id)
                    + 1
                )

            _logger.info("Processing commits for '%s' ...", repo.name)

            for page in itertools.count(start_page):
                try:
                    commits = self.gh_client.commits.get(
                        repo.owner_login, repo.name, page=page
                    )
                except GitHubClientError:
                    _logger.exception(
                        "Request failed for '%s'; stopping commits collection for this repo.",
                        repo.name,
                    )
                    break

                with self.database.session() as session:
                    if not commits:
                        self.database.commit_updates.set_finished(
                            session, repo.id, True
                        )
                        break

                    for commit in commits:
                        self.database.commit.save_commit(session, commit, repo.id)

                    self.database.commit_updates.save_checkpoint(session, repo.id, page)
                    session.commit()

                _logger.info(
                    "Processed %s commits for '%s', continuing...",
                    len(commits),
                    repo.name,
                )

            _logger.info("Finished processing commits for '%s'.", repo.name)

        _logger.info("Finished collecting commit data.")
