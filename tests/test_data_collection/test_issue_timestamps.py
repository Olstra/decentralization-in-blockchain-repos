from src.data_collection.issue.repositories.issue_repository import IssueRepository


def test_timestamps_use_latest_commit_reference() -> None:
    first_comment_at = "2020-01-02T00:00:00Z"
    data = {
        "createdAt": "2020-01-01T00:00:00Z",
        "closedAt": None,
        "timelineItems": {
            "nodes": [
                {
                    "__typename": "ReferencedEvent",
                    "createdAt": "2017-12-05T13:28:15Z",
                    "commit": {"oid": "first-commit"},
                },
                {
                    "__typename": "ReferencedEvent",
                    "createdAt": "2019-10-30T18:02:58Z",
                    "commit": {"oid": "latest-commit"},
                },
                {
                    "__typename": "CrossReferencedEvent",
                    "createdAt": "2020-05-17T12:09:49Z",
                    "source": {
                        "__typename": "PullRequest",
                        "mergedAt": "2020-05-17T12:09:49Z",
                    },
                },
                {
                    "__typename": "ReferencedEvent",
                    "createdAt": "2021-06-07T15:05:41Z",
                    "commit": None,
                },
            ]
        },
    }

    timestamps = IssueRepository._extract_timestamps(data, first_comment_at)

    assert timestamps[2] == first_comment_at
    assert timestamps[4] == "2019-10-30T18:02:58Z"
