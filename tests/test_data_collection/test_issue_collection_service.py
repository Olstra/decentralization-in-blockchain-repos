from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import Mock, call

from src.data_collection.issue.issue_collection_service import IssueCollectionService
from src.data_collection.repo.repo import Repo


def test_collect_saves_first_comment_timestamp_from_graphql_page() -> None:
    issue_data = {
        "number": 42,
        "comments": {
            "totalCount": 2,
            "nodes": [
                {"createdAt": "2020-01-03T00:00:00Z"},
                {"createdAt": "2020-01-02T00:00:00Z"},
            ],
        },
    }
    session = Mock()

    @contextmanager
    def database_session():
        yield session

    database = SimpleNamespace(
        session=database_session,
        issue=SimpleNamespace(save_issues=Mock()),
        issue_updates=SimpleNamespace(
            is_finished=Mock(return_value=False),
            get_last_checkpoint=Mock(return_value=None),
            save_checkpoint=Mock(),
            set_finished=Mock(),
        ),
    )
    github = SimpleNamespace(
        issues=SimpleNamespace(
            get=Mock(
                return_value={
                    "repository": {
                        "issues": {
                            "nodes": [issue_data],
                            "pageInfo": {
                                "hasNextPage": False,
                                "endCursor": "cursor",
                            },
                        }
                    }
                }
            )
        )
    )
    repo = Repo(
        id=7,
        name="example",
        owner_login="owner",
        api_url="https://api.github.com/repos/owner/example",
    )

    IssueCollectionService(database, github).collect([repo])

    database.issue.save_issues.assert_called_once_with(
        session,
        [(issue_data, "2020-01-02T00:00:00Z")],
        repo.id,
    )
    database.issue_updates.set_finished.assert_called_once_with(session, repo.id, True)
    assert github.issues.get.call_args_list == [call("owner", "example", after=None)]
