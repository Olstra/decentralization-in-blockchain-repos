from typing import Any

from githubkit import GitHub

from src.github_client.base_client import BaseClient


class CommitClient(BaseClient):
    def __init__(self, github: GitHub) -> None:
        self._github = github

    def get(
        self,
        owner: str,
        repo_name: str,
        *,
        page: int,
        per_page: int = 100,
    ) -> list[dict[str, Any]]:  # TODO: use return type from GH toolkit
        response = self._request(
            lambda: self._github.rest.repos.list_commits(
                owner,
                repo_name,
                page=page,
                per_page=per_page,
            )
        )
        return [item.model_dump(mode="json") for item in response.parsed_data]
