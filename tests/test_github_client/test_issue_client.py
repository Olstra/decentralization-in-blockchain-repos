from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import Mock

from githubkit import GitHub

from src.github_client.issue_client import ISSUES_TIMELINE_QUERY, IssueClient


def test_get_requests_50_issues_and_the_first_comment() -> None:
    graphql = Mock(return_value={"repository": {}})
    github = SimpleNamespace(graphql=graphql)

    IssueClient(cast(GitHub[Any], github)).get("owner", "repo")

    graphql.assert_called_once_with(
        ISSUES_TIMELINE_QUERY,
        variables={"owner": "owner", "name": "repo", "after": None},
    )
    assert "first: 50" in ISSUES_TIMELINE_QUERY
    assert "comments(first: 100)" in ISSUES_TIMELINE_QUERY
    assert "totalCount" in ISSUES_TIMELINE_QUERY


def test_get_first_comment_timestamp_uses_rest_for_large_comment_lists() -> None:
    created_at = datetime(2020, 1, 2, tzinfo=UTC)
    list_comments = Mock(
        return_value=SimpleNamespace(
            parsed_data=[SimpleNamespace(created_at=created_at)]
        )
    )
    github = SimpleNamespace(
        rest=SimpleNamespace(issues=SimpleNamespace(list_comments=list_comments))
    )

    timestamp = IssueClient(cast(GitHub[Any], github)).get_first_comment_timestamp(
        "owner",
        "repo",
        42,
    )

    assert timestamp == "2020-01-02T00:00:00Z"
    list_comments.assert_called_once_with("owner", "repo", 42, per_page=1)
