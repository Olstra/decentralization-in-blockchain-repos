import requests
from githubkit import GitHub

from src.github_client.base_client import BaseClient


class PullRequestClient(BaseClient):
    def __init__(self, github: GitHub, token: str) -> None:
        self._github = github
        self._token = token

    def get(
        self,
        owner: str,
        repo_name: str,
        page: int,
        per_page: int = 100,
    ) -> list[dict]:
        """
        Do to this error we're avoiding the API call through the github kit library here:
        pydantic_core._pydantic_core.ValidationError: 2 validation errors for list[PullRequestSimple]
        auto_merge.enabled_by
            Input should be an object [type=model_type, input_value=None, input_type=NoneType]
            For further information visit https://errors.pydantic.dev/2.14/v/model_type
        TODO: see why the model validation over the PullRequestSimple class is throwing this error
        """
        url = f"https://api.github.com/repos/{owner}/{repo_name}/pulls"

        response = requests.get(
            url,
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {self._token}",
                "X-GitHub-Api-Version": "2022-11-28",
            },
            params={
                "state": "all",
                "page": page,
                "per_page": per_page,
            },
            timeout=30,
        )
        response.raise_for_status()

        return response.json()

    def get_reviews(
        self,
        owner: str,
        repo_name: str,
        pull_number: int,
        *,
        page: int,
        per_page: int = 100,
    ) -> list[dict]:
        response = self._request(
            lambda: self._github.rest.pulls.list_reviews(
                owner,
                repo_name,
                pull_number,
                page=page,
                per_page=per_page,
            )
        )
        return [item.model_dump(mode="json") for item in response.parsed_data]
