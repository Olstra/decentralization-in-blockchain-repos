from importlib.resources import files
from typing import Any

from githubkit import GitHub

from src.github_client.base_client import BaseClient

ISSUES_TIMELINE_QUERY = (
    files("src.github_client")
    .joinpath("issues_timeline.graphql")
    .read_text(encoding="utf-8")
)


class IssueClient(BaseClient):
    def __init__(self, github: GitHub) -> None:
        self._github = github

    def get(
        self,
        owner: str,
        repo_name: str,
        *,
        after: str | None = None,
    ) -> dict[str, Any]:
        return self._request(
            lambda: self._github.graphql(
                ISSUES_TIMELINE_QUERY,
                variables={
                    "owner": owner,
                    "name": repo_name,
                    "after": after,
                },
            )
        )

    def get_first_comment_timestamp(
        self,
        owner: str,
        repo_name: str,
        issue_number: int,
    ) -> str | None:
        response = self._request(
            lambda: self._github.rest.issues.list_comments(
                owner,
                repo_name,
                issue_number,
                per_page=1,
            )
        )
        comments = response.parsed_data
        return (
            comments[0].created_at.isoformat().replace("+00:00", "Z")
            if comments
            else None
        )
