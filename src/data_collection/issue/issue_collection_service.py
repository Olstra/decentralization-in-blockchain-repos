import logging

from src.data_collection.repo.repo import Repo
from src.github_client.exceptions import GitHubClientError
from src.github_client.github_client import GitHubClient
from src.persistance.database import Database

_logger = logging.getLogger(__name__)


class IssueCollectionService:
    def __init__(self, database: Database, gh_client: GitHubClient) -> None:
        self.database = database
        self.gh_client = gh_client

    def collect(self, repos: list[Repo]) -> None:
        _logger.info("Started issue data collection.")

        for repo in repos:
            with self.database.session() as session:
                if self.database.issue_updates.is_finished(session, repo.id):
                    _logger.info(
                        "Issue collection for '%s' is already done; skipping.",
                        repo.name,
                    )
                    continue

                after = self.database.issue_updates.get_last_checkpoint(
                    session,
                    repo.id,
                )

            _logger.info("Processing issues for '%s'.", repo.name)

            while True:
                try:
                    page = self.gh_client.issues.get(
                        repo.owner_login,
                        repo.name,
                        after=after,
                    )
                except GitHubClientError:
                    _logger.exception(
                        "Request failed for '%s'; stopping collection for this repo.",
                        repo.name,
                    )
                    break

                repository_data = page.get("repository")
                if repository_data is None:
                    _logger.error(
                        "GraphQL response has no repository data for '%s'.",
                        repo.name,
                    )
                    break

                issues_connection = repository_data["issues"]
                issues = issues_connection.get("nodes") or []
                page_info = issues_connection["pageInfo"]
                has_next_page = page_info["hasNextPage"]
                next_cursor = page_info.get("endCursor")

                issue_records = []
                try:
                    for issue_data in issues:
                        comments_connection = issue_data.get("comments") or {}
                        comments = comments_connection.get("nodes") or []
                        if comments_connection.get("totalCount", 0) > len(comments):
                            first_comment_at = (
                                self.gh_client.issues.get_first_comment_timestamp(
                                    repo.owner_login,
                                    repo.name,
                                    issue_data["number"],
                                )
                            )
                        else:
                            timestamps = [
                                comment["createdAt"]
                                for comment in comments
                                if comment and comment.get("createdAt")
                            ]
                            first_comment_at = min(timestamps) if timestamps else None
                        issue_records.append((issue_data, first_comment_at))
                except GitHubClientError:
                    _logger.exception(
                        "Could not read first comment timestamps for '%s'; "
                        "stopping collection for this repo.",
                        repo.name,
                    )
                    break

                with self.database.session() as session:
                    self.database.issue.save_issues(session, issue_records, repo.id)

                    if next_cursor is not None:
                        self.database.issue_updates.save_checkpoint(
                            session,
                            repo.id,
                            next_cursor,
                        )

                    if not has_next_page:
                        self.database.issue_updates.set_finished(
                            session,
                            repo.id,
                            True,
                        )

                    session.commit()

                _logger.info(
                    "Processed %s issues for '%s'.",
                    len(issues),
                    repo.name,
                )

                if not has_next_page:
                    break

                if next_cursor is None or next_cursor == after:
                    _logger.error(
                        "Issue pagination returned no advancing cursor for '%s'; "
                        "stopping collection.",
                        repo.name,
                    )
                    break

                after = next_cursor

            _logger.info("Finished processing issues for '%s'.", repo.name)

        _logger.info("Finished issue data collection.")
