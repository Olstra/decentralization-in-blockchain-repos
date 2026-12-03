from datetime import datetime
from logging import getLogger
from zoneinfo import ZoneInfo

from sqlmodel import Session

from src.data_collection.repo.repo import Repo
from src.github_client.exceptions import GitHubNotFound, GitHubResourceConflict
from src.github_client.github_client import GitHubClient

_logger = getLogger(__name__)


class RepoCollectionService:
    def __init__(self, gh_client: GitHubClient) -> None:
        self.gh_client = gh_client

    def collect(self, repos_to_update: list[Repo], session: Session) -> None:
        _logger.info("Started repository data collection ...")

        for repo in repos_to_update:
            _logger.info("Processing data for '%s' ...", repo.name)

            try:
                data = self._fetch_repo_data(repo)
            except (GitHubResourceConflict, GitHubNotFound) as exc:
                repo.repo_data_last_updated_at = datetime.now(
                    ZoneInfo("Europe/Zurich")
                ).isoformat(timespec="seconds")
                session.add(repo)
                session.commit()
                _logger.warning("Skipping repository '%s': %s", repo.name, exc)
                continue

            # TODO: add exception handling here too
            mapped = Repo.model_validate(data)

            repo.sqlmodel_update(mapped.model_dump(exclude_unset=True, exclude={"id"}))

            session.add(repo)
            session.commit()

            _logger.info("Saved data for '%s'.", repo.name)

        _logger.info("Finished repository data collection.")

    def _fetch_repo_data(self, repo: Repo) -> dict:
        full_repository = self.gh_client.repos.get(repo.owner_login, repo.name)
        source = full_repository.model_dump(mode="json")

        return {
            "source": source,
            "commit_count": self.gh_client.repos.count_commits(
                repo.owner_login, repo.name
            ),
            "contributors_count": self.gh_client.repos.count_contributors(
                repo.owner_login, repo.name
            ),
            "pull_request_count": self.gh_client.repos.count_pull_requests(
                repo.owner_login, repo.name
            ),
            "repo_data_last_updated_at": datetime.now(
                ZoneInfo("Europe/Zurich")
            ).isoformat(timespec="seconds"),
        }
