import logging
from datetime import datetime

from sqlmodel import Session, select

from src.data_collection.issue.models.issue import Issue

_logger = logging.getLogger(__name__)


class IssueRepository:
    @staticmethod
    def save_issue(
        session: Session,
        data: dict,
        repo_id: int,
        first_comment_at: str | None,
    ) -> Issue:
        return IssueRepository.save_issues(
            session,
            [(data, first_comment_at)],
            repo_id,
        )[0]

    @staticmethod
    def save_issues(
        session: Session,
        issue_records: list[tuple[dict, str | None]],
        repo_id: int,
    ) -> list[Issue]:
        if not issue_records:
            return []

        validated_records = [
            (
                Issue.model_validate({"source": data, "repo_id": repo_id}),
                data,
                first_comment_at,
            )
            for data, first_comment_at in issue_records
        ]
        issue_numbers = [issue.number for issue, _, _ in validated_records]
        existing_by_number = {
            issue.number: issue
            for issue in session.exec(
                select(Issue).where(
                    Issue.repo_id == repo_id,
                    Issue.number.in_(issue_numbers),
                )
            ).all()
        }

        saved_issues: list[Issue] = []
        for validated, data, first_comment_at in validated_records:
            (
                opened_at,
                closed_at,
                first_comment_at,
                first_assigned_at,
                last_referenced_at,
            ) = IssueRepository._extract_timestamps(data, first_comment_at)

            existing = existing_by_number.get(validated.number)
            target = existing or validated

            if existing is not None:
                target.source = validated.source

            target.opened_at = opened_at or validated.opened_at
            target.closed_at = closed_at or validated.closed_at
            target.first_comment_at = first_comment_at
            target.first_assigned_at = first_assigned_at
            target.last_referenced_at = last_referenced_at

            session.add(target)
            existing_by_number[validated.number] = target
            saved_issues.append(target)

        return saved_issues

    @staticmethod
    def _timestamp_key(value: str) -> datetime:
        """Convert a GitHub ISO-8601 timestamp into a sortable datetime."""
        return datetime.fromisoformat(value.replace("Z", "+00:00"))

    @staticmethod
    def _earliest(values: list[str]) -> str | None:
        return min(values, key=IssueRepository._timestamp_key) if values else None

    @staticmethod
    def _latest(values: list[str]) -> str | None:
        return max(values, key=IssueRepository._timestamp_key) if values else None

    @staticmethod
    def _extract_timestamps(
        data: dict,
        first_comment_at: str | None,
    ) -> tuple[
        str | None,  # opened_at
        str | None,  # closed_at
        str | None,  # first_comment_at
        str | None,  # first_assigned_at
        str | None,  # last_referenced_at
    ]:
        events = (data.get("timelineItems") or {}).get("nodes") or []

        opened_at = data.get("createdAt")

        assignment_times: list[str] = []
        referenced_commit_times: list[str] = []
        closed_event_times: list[str] = []

        for event in events:
            typename = event.get("__typename")
            event_timestamp = event.get("createdAt")

            if typename == "AssignedEvent" and event_timestamp:
                assignment_times.append(event_timestamp)

            elif (
                typename == "ReferencedEvent"
                and event_timestamp
                and event.get("commit")
            ):
                referenced_commit_times.append(event_timestamp)

            elif typename == "ClosedEvent" and event_timestamp:
                closed_event_times.append(event_timestamp)

        first_assigned_at = IssueRepository._earliest(assignment_times)
        last_referenced_at = IssueRepository._latest(referenced_commit_times)

        closed_at = IssueRepository._latest(closed_event_times) or data.get("closedAt")

        return (
            opened_at,
            closed_at,
            first_comment_at,
            first_assigned_at,
            last_referenced_at,
        )

    @staticmethod
    def get_issues_for_repo(session: Session, repo_id: int) -> list[Issue]:
        statement = select(Issue).where(Issue.repo_id == repo_id)
        return list(session.exec(statement).all())

    @staticmethod
    def get_closed_issues_for_repo(session: Session, repo_id: int) -> list[Issue]:
        statement = select(Issue).where(
            Issue.repo_id == repo_id,
            Issue.state == "CLOSED",
        )
        return list(session.exec(statement).all())
