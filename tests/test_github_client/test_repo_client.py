from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from src.github_client.repo_client import RepoClient


@pytest.mark.parametrize(
    ("count_method", "api", "endpoint", "expected_params"),
    [
        ("count_commits", "repos", "list_commits", {"per_page": 1}),
        ("count_contributors", "repos", "list_contributors", {"per_page": 1}),
        (
            "count_pull_requests",
            "pulls",
            "list",
            {"per_page": 1, "state": "all"},
        ),
    ],
)
def test_repo_client_counts_by_last_page(
    count_method: str,
    api: str,
    endpoint: str,
    expected_params: dict[str, int | str],
) -> None:
    total_count = 500
    response = SimpleNamespace(
        raw_response=SimpleNamespace(
            links={
                "last": {
                    "url": (
                        "https://api.github.com/repos/example/project/items"
                        f"?page={total_count}&per_page=1"
                    )
                }
            }
        ),
        parsed_data=[{}],
    )
    list_endpoint = Mock(return_value=response)
    repos_api = SimpleNamespace(
        list_commits=Mock(),
        list_contributors=Mock(),
    )
    pulls_api = SimpleNamespace(list=Mock())
    selected_api = repos_api if api == "repos" else pulls_api
    setattr(selected_api, endpoint, list_endpoint)
    github = SimpleNamespace(rest=SimpleNamespace(repos=repos_api, pulls=pulls_api))

    count = getattr(RepoClient(github), count_method)("example", "project")

    assert count == total_count
    list_endpoint.assert_called_once_with("example", "project", **expected_params)


@pytest.mark.parametrize(
    ("count_method", "expected_params"),
    [
        ("count_commits", {"per_page": 1}),
        ("count_contributors", {"per_page": 1}),
        ("count_pull_requests", {"per_page": 1, "state": "all"}),
    ],
)
def test_repo_client_counts_zero_entities(
    count_method: str,
    expected_params: dict[str, int | str],
) -> None:
    response = SimpleNamespace(
        raw_response=SimpleNamespace(links={}),
        parsed_data=[],
    )
    list_endpoint = Mock(return_value=response)
    github = SimpleNamespace(
        rest=SimpleNamespace(
            repos=SimpleNamespace(
                list_commits=list_endpoint,
                list_contributors=list_endpoint,
            ),
            pulls=SimpleNamespace(list=list_endpoint),
        )
    )

    count = getattr(RepoClient(github), count_method)("example", "project")

    assert count == 0
    list_endpoint.assert_called_once_with("example", "project", **expected_params)


def test_repo_client_counts_single_page_without_last_link() -> None:
    response = SimpleNamespace(
        raw_response=SimpleNamespace(links={}),
        parsed_data=[{}, {}, {}],
    )
    list_endpoint = Mock(return_value=response)
    github = SimpleNamespace(
        rest=SimpleNamespace(
            repos=SimpleNamespace(
                list_commits=list_endpoint,
                list_contributors=Mock(),
            ),
            pulls=SimpleNamespace(list=Mock()),
        )
    )

    count = RepoClient(github).count_commits("example", "project")

    assert count == 3
    list_endpoint.assert_called_once_with("example", "project", per_page=1)
