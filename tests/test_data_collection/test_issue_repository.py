from sqlalchemy import event
from sqlmodel import Session, SQLModel, create_engine, select

import src.persistance.tables  # noqa: F401
from src.data_collection.issue.models.issue import Issue
from src.data_collection.issue.repositories.issue_repository import IssueRepository


def test_save_issues_uses_one_lookup_for_a_page() -> None:
    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(engine)
    issue_selects = 0

    def count_issue_selects(
        connection, cursor, statement, parameters, context, executemany
    ):
        nonlocal issue_selects
        if (
            statement.lstrip().upper().startswith("SELECT")
            and "FROM issues" in statement
        ):
            issue_selects += 1

    event.listen(engine, "before_cursor_execute", count_issue_selects)
    issue_records = [
        (
            {
                "id": f"issue-{number}",
                "number": number,
                "title": f"Issue {number}",
                "state": "OPEN",
                "createdAt": "2020-01-01T00:00:00Z",
                "closedAt": None,
            },
            None,
        )
        for number in (1, 2, 3)
    ]

    with Session(engine) as session:
        saved = IssueRepository.save_issues(session, issue_records, repo_id=7)
        assert issue_selects == 1

        session.commit()

        assert [issue.number for issue in saved] == [1, 2, 3]
        assert [
            issue.number
            for issue in session.exec(
                select(Issue).where(Issue.repo_id == 7).order_by(Issue.number)
            ).all()
        ] == [1, 2, 3]

    event.remove(engine, "before_cursor_execute", count_issue_selects)


def test_get_closed_issues_for_repo_excludes_open_issues() -> None:
    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(engine)

    with Session(engine) as session:
        session.add_all(
            [
                Issue(
                    github_id="closed",
                    number=1,
                    repo_id=7,
                    title="Closed",
                    state="CLOSED",
                    opened_at="2020-01-01T00:00:00Z",
                    closed_at="2020-01-02T00:00:00Z",
                ),
                Issue(
                    github_id="open",
                    number=2,
                    repo_id=7,
                    title="Open",
                    state="OPEN",
                    opened_at="2020-01-01T00:00:00Z",
                    closed_at=None,
                ),
            ]
        )
        session.commit()

        issues = IssueRepository.get_closed_issues_for_repo(session, repo_id=7)

        assert [issue.number for issue in issues] == [1]
