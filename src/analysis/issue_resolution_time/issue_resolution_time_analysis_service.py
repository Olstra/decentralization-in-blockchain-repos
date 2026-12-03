import logging
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from math import ceil
from statistics import mean

from src.analysis.issue_resolution_time.models.analysis_issue import AnalysisIssue
from src.data_collection.issue.models.issue import Issue
from src.data_collection.repo.repo import Repo
from src.persistance.database import Database
from src.shared.constants import STUDY_END_DATE, STUDY_START_DATE

_logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class _IssueDurations:
    total_solving_time_simple: int
    before_work_time: int | None
    during_work_time: int | None
    after_work_time: int | None


class IssueResolutionTimeAnalysisService:
    def __init__(self, database: Database) -> None:
        self.database = database

    def analyze_repositories(self, repos: list[Repo]) -> None:
        for repo in repos:
            with self.database.session() as session:
                issues = self.database.issue.get_closed_issues_for_repo(
                    session,
                    repo.id,
                )

                durations = [
                    result
                    for issue in issues
                    if (result := self._calculate_issue_durations(issue)) is not None
                ]
                if not durations:
                    _logger.warning(
                        "No closed issues in the study period for '%s'.",
                        repo.name,
                    )
                    self.database.analysis_issues.delete_result(session, repo.id)
                    continue

                result = self._average_results(repo.id, durations)
                self.database.analysis_issues.save_result(session, result)

    @classmethod
    def _calculate_issue_durations(cls, issue: Issue) -> _IssueDurations | None:
        if issue.state.casefold() != "closed":
            return None

        opened_at = cls._parse_timestamp(
            issue.opened_at,
            "opened_at",
            issue.id,
            required=True,
        )
        closed_at = cls._parse_timestamp(
            issue.closed_at,
            "closed_at",
            issue.id,
            required=True,
        )
        if opened_at is None:
            raise ValueError(f"Closed issue {issue.id} is missing required opened_at.")
        if closed_at is None:
            raise ValueError(f"Closed issue {issue.id} is missing required closed_at.")

        if opened_at.timestamp() < 1 or closed_at.timestamp() < 1:
            _logger.warning(
                "Skipping issue %s with a required timestamp before Unix time 1.",
                issue.id,
            )
            return None

        if not cls._is_in_study_period(opened_at) or not cls._is_in_study_period(
            closed_at
        ):
            return None

        if closed_at < opened_at:
            _logger.warning(
                "Skipping issue %s because closed_at is before opened_at.",
                issue.id,
            )
            return None

        simple_duration = cls._duration_seconds(opened_at, closed_at)

        last_commit_reference = cls._parse_timestamp(
            issue.last_referenced_at,
            "last_referenced_at",
            issue.id,
        )

        if last_commit_reference is None or last_commit_reference.timestamp() < 1:
            return cls._simple_fallback(simple_duration)

        if not (start_work := cls._get_first_activity(issue)):
            return cls._simple_fallback(simple_duration)

        before_work_time = cls._duration_seconds(opened_at, start_work)
        during_work_time = cls._duration_seconds(start_work, last_commit_reference)
        after_work_time = ceil(abs((closed_at - last_commit_reference).total_seconds()))

        return _IssueDurations(
            total_solving_time_simple=simple_duration,
            before_work_time=before_work_time,
            during_work_time=during_work_time,
            after_work_time=after_work_time,
        )

    @classmethod
    def _get_first_activity(cls, issue: Issue) -> datetime | None:
        first_activity: list[datetime] = []

        for value, field_name in (
            (issue.first_comment_at, "first_comment_at"),
            (issue.first_assigned_at, "first_assigned_at"),
        ):
            timestamp = cls._parse_timestamp(value, field_name, issue.id)

            if timestamp is None:
                continue
            if timestamp.timestamp() < 1 or not cls._is_in_study_period(timestamp):
                continue

            first_activity.append(timestamp)

        return min(first_activity) if first_activity else None

    @staticmethod
    def _duration_seconds(start: datetime, end: datetime) -> int:
        return ceil((end - start).total_seconds())

    @staticmethod
    def _simple_fallback(simple_duration: int) -> _IssueDurations:
        return _IssueDurations(
            total_solving_time_simple=simple_duration,
            before_work_time=None,
            during_work_time=None,
            after_work_time=None,
        )

    @classmethod
    def _average_results(
        cls,
        repo_id: int,
        durations: list[_IssueDurations],
    ) -> AnalysisIssue:
        complete_durations = [
            result
            for result in durations
            if result.before_work_time is not None
            and result.during_work_time is not None
            and result.after_work_time is not None
        ]
        total_solving_time = cls._average(
            result.total_solving_time_simple for result in durations
        )

        return AnalysisIssue(
            repo_id=repo_id,
            total_solving_time_simple=total_solving_time,
            total_solving_time_complex=total_solving_time,
            before_work_time=cls._average_optional(
                result.before_work_time for result in complete_durations
            ),
            during_work_time=cls._average_optional(
                result.during_work_time for result in complete_durations
            ),
            after_work_time=cls._average_optional(
                result.after_work_time for result in complete_durations
            ),
        )

    @staticmethod
    def _average(values: Iterable[int]) -> int:
        present_values = list(values)
        if not present_values:
            raise ValueError("Cannot average an empty collection of durations.")
        return int(mean(present_values) + 0.5)

    @classmethod
    def _average_optional(cls, values: Iterable[int | None]) -> int | None:
        present_values = [value for value in values if value is not None]
        return cls._average(present_values) if present_values else None

    @staticmethod
    def _parse_timestamp(
        value: str | None,
        field_name: str,
        issue_id: int | None,
        *,
        required: bool = False,
    ) -> datetime | None:
        if not value:
            return None

        try:
            timestamp = datetime.fromisoformat(value)
        except ValueError as error:
            if not required:
                _logger.warning(
                    "Issue %s has an invalid optional %s; ignoring timestamp.",
                    issue_id,
                    field_name,
                )
                return None
            raise ValueError(
                f"Issue {issue_id} has invalid {field_name}: {value!r}."
            ) from error

        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=UTC)
        return timestamp.astimezone(UTC)

    @staticmethod
    def _is_in_study_period(timestamp: datetime) -> bool:
        utc_date = timestamp.astimezone(UTC).date()
        return STUDY_START_DATE <= utc_date <= STUDY_END_DATE
