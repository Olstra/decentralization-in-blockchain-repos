from githubkit import GitHub
from githubkit_schemas.v2026_03_10.models import FullRepository

from src.data_collection.repo.repo import Repo
from src.github_client.base_client import BaseClient


class RepoClient(BaseClient):
    def __init__(self, github: GitHub) -> None:
        self._github = github

    def get(self, owner: str, repo_name: str) -> FullRepository:
        response = self._request(
            self._github.rest.repos.get,
            owner,
            repo_name,
        )
        return response.parsed_data

    def search(self, query: str, *, per_page: int = 100) -> list[Repo]:
        response = self._request(
            self._github.rest.search.repos,
            q=query,
            sort="stars",
            order="desc",
            per_page=per_page,
        )
        return [
            Repo.model_validate(
                {
                    "source": item.model_dump(mode="json"),
                    "category": "Non Blockchain",
                }
            )
            for item in response.parsed_data.items
        ]

    def count_commits(self, owner: str, repo_name: str) -> int:
        return self._count_paginated_entities(
            self._github.rest.repos.list_commits,
            owner,
            repo_name,
        )

    def count_contributors(self, owner: str, repo_name: str) -> int:
        return self._count_paginated_entities(
            self._github.rest.repos.list_contributors,
            owner,
            repo_name,
        )

    def count_pull_requests(self, owner: str, repo_name: str) -> int:
        return self._count_paginated_entities(
            self._github.rest.pulls.list,
            owner,
            repo_name,
            params={"state": "all"},
        )
