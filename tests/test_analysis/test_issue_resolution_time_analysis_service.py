from collections.abc import Iterator
from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from src.analysis.issue_resolution_time.issue_resolution_time_analysis_service import (
    IssueResolutionTimeAnalysisService,
    _IssueDurations,
)
from src.data_collection.issue.models.issue import Issue
from src.data_collection.repo.repo import Repo

_SECONDS_PER_DAY = 24 * 60 * 60


def make_issue(**overrides) -> Issue:
    data = {
        "id": 11,
        "repo_id": 7,
        "github_id": "issue-11",
        "number": 11,
        "title": "Issue",
        "state": "CLOSED",
        "opened_at": "2015-01-01T00:00:00Z",
        "closed_at": "2015-01-07T00:00:00Z",
        "first_comment_at": None,
        "first_assigned_at": None,
        "last_referenced_at": None,
    }
    data.update(overrides)
    return Issue(**data)


@pytest.mark.parametrize(
    ("issue", "expected"),
    [
        pytest.param(
            make_issue(
                first_comment_at="2015-01-03T00:00:00Z",
                first_assigned_at="2015-01-02T00:00:00Z",
                last_referenced_at="2015-01-05T00:00:00Z",
            ),
            _IssueDurations(
                total_solving_time_simple=6 * _SECONDS_PER_DAY,
                before_work_time=_SECONDS_PER_DAY,
                during_work_time=3 * _SECONDS_PER_DAY,
                after_work_time=2 * _SECONDS_PER_DAY,
            ),
            id="complete-phases-use-earliest-first-event",
        ),
        pytest.param(
            make_issue(
                first_comment_at="2015-01-02T00:00:00Z",
                last_referenced_at="2015-01-04T00:00:00Z",
            ),
            _IssueDurations(
                total_solving_time_simple=6 * _SECONDS_PER_DAY,
                before_work_time=_SECONDS_PER_DAY,
                during_work_time=2 * _SECONDS_PER_DAY,
                after_work_time=3 * _SECONDS_PER_DAY,
            ),
            id="comment-only-start",
        ),
        pytest.param(
            make_issue(
                first_assigned_at="2015-01-02T00:00:00Z",
                last_referenced_at="2015-01-04T00:00:00Z",
            ),
            _IssueDurations(
                total_solving_time_simple=6 * _SECONDS_PER_DAY,
                before_work_time=_SECONDS_PER_DAY,
                during_work_time=2 * _SECONDS_PER_DAY,
                after_work_time=3 * _SECONDS_PER_DAY,
            ),
            id="assignment-only-start",
        ),
        pytest.param(
            make_issue(last_referenced_at="2015-01-04T00:00:00Z"),
            _IssueDurations(
                total_solving_time_simple=6 * _SECONDS_PER_DAY,
                before_work_time=0,
                during_work_time=3 * _SECONDS_PER_DAY,
                after_work_time=3 * _SECONDS_PER_DAY,
            ),
            id="reference-only-uses-opened-as-start",
        ),
        pytest.param(
            make_issue(
                first_comment_at="2015-01-02T00:00:00Z",
                first_assigned_at="2015-01-03T00:00:00Z",
            ),
            _IssueDurations(
                total_solving_time_simple=6 * _SECONDS_PER_DAY,
                before_work_time=None,
                during_work_time=None,
                after_work_time=None,
            ),
            id="missing-reference-falls-back-to-simple",
        ),
        pytest.param(
            make_issue(),
            _IssueDurations(
                total_solving_time_simple=6 * _SECONDS_PER_DAY,
                before_work_time=None,
                during_work_time=None,
                after_work_time=None,
            ),
            id="no-optional-timestamps-falls-back-to-simple",
        ),
        pytest.param(
            make_issue(last_referenced_at="1969-12-31T23:59:59Z"),
            _IssueDurations(
                total_solving_time_simple=6 * _SECONDS_PER_DAY,
                before_work_time=None,
                during_work_time=None,
                after_work_time=None,
            ),
            id="invalid-old-reference-is-ignored",
        ),
        pytest.param(
            make_issue(
                first_assigned_at="2015-01-03T00:00:00Z",
                last_referenced_at="2015-01-02T00:00:00Z",
            ),
            _IssueDurations(
                total_solving_time_simple=6 * _SECONDS_PER_DAY,
                before_work_time=None,
                during_work_time=None,
                after_work_time=None,
            ),
            id="out-of-order-phase-events-fall-back-to-simple",
        ),
    ],
)
def test_calculate_issue_durations(issue: Issue, expected: _IssueDurations) -> None:
    result = IssueResolutionTimeAnalysisService._calculate_issue_durations(issue)

    assert result == expected


@pytest.mark.parametrize(
    ("overrides",),
    [
        pytest.param({"state": "OPEN"}, id="open-issue"),
        pytest.param({"opened_at": "2013-12-31T23:59:59Z"}, id="opened-before-study"),
        pytest.param(
            {"opened_at": "1969-12-31T23:59:59Z"},
            id="timestamp-before-unix-time-one",
        ),
        pytest.param({"closed_at": "2026-11-17T00:00:00Z"}, id="closed-after-study"),
    ],
)
def test_calculate_issue_durations_skips_out_of_scope_issues(
    overrides: dict[str, str],
) -> None:
    issue = make_issue(**overrides)

    assert IssueResolutionTimeAnalysisService._calculate_issue_durations(issue) is None


def test_calculate_issue_durations_uses_utc_for_study_period_boundaries() -> None:
    issue = make_issue(
        opened_at="2014-01-01T00:30:00+01:00",
        closed_at="2014-01-01T01:00:00+01:00",
    )

    assert IssueResolutionTimeAnalysisService._calculate_issue_durations(issue) is None


@pytest.mark.parametrize(
    ("opened_at", "closed_at"),
    [
        pytest.param(
            "2014-01-01T00:00:00Z",
            "2014-01-01T00:00:01Z",
            id="includes-study-start-boundary",
        ),
        pytest.param(
            "2026-11-16T23:59:58Z",
            "2026-11-16T23:59:59Z",
            id="includes-study-end-boundary",
        ),
    ],
)
def test_calculate_issue_durations_includes_study_boundaries(
    opened_at: str,
    closed_at: str,
) -> None:
    issue = make_issue(opened_at=opened_at, closed_at=closed_at)

    assert IssueResolutionTimeAnalysisService._calculate_issue_durations(issue)


def test_duration_seconds_rounds_to_nearest_integer() -> None:
    issue = make_issue(
        opened_at="2015-01-01T00:00:00.200Z",
        closed_at="2015-01-01T00:00:01.800Z",
    )

    result = IssueResolutionTimeAnalysisService._calculate_issue_durations(issue)

    assert result is not None
    assert result.total_solving_time_simple == 2
    assert isinstance(result.total_solving_time_simple, int)


def test_phase_rounding_does_not_change_the_complex_total() -> None:
    issue = make_issue(
        opened_at="2015-01-01T00:00:00.100Z",
        first_comment_at="2015-01-01T00:00:00.400Z",
        last_referenced_at="2015-01-01T00:00:00.800Z",
        closed_at="2015-01-01T00:00:01.200Z",
    )

    result = IssueResolutionTimeAnalysisService._calculate_issue_durations(issue)

    assert result is not None
    assert result.total_solving_time_simple == 1
    assert result.before_work_time == 0
    assert result.during_work_time == 0
    assert result.after_work_time == 0
    analysis = IssueResolutionTimeAnalysisService._average_results(7, [result])
    assert analysis.total_solving_time_complex == 1


@pytest.mark.parametrize(
    ("overrides", "expected"),
    [
        pytest.param(
            {
                "first_comment_at": "not-a-timestamp",
                "first_assigned_at": "2015-01-02T00:00:00Z",
                "last_referenced_at": "2015-01-04T00:00:00Z",
            },
            _IssueDurations(
                total_solving_time_simple=6 * _SECONDS_PER_DAY,
                before_work_time=_SECONDS_PER_DAY,
                during_work_time=2 * _SECONDS_PER_DAY,
                after_work_time=3 * _SECONDS_PER_DAY,
            ),
            id="invalid-comment-is-ignored",
        ),
        pytest.param(
            {"last_referenced_at": "not-a-timestamp"},
            _IssueDurations(
                total_solving_time_simple=6 * _SECONDS_PER_DAY,
                before_work_time=None,
                during_work_time=None,
                after_work_time=None,
            ),
            id="invalid-reference-falls-back-to-simple",
        ),
    ],
)
def test_invalid_optional_timestamps_are_logged_and_ignored(
    overrides: dict[str, str],
    expected: _IssueDurations,
    caplog: pytest.LogCaptureFixture,
) -> None:
    result = IssueResolutionTimeAnalysisService._calculate_issue_durations(
        make_issue(**overrides)
    )

    assert result == expected
    assert "invalid optional" in caplog.text


@pytest.mark.parametrize(
    ("field", "value"),
    [
        pytest.param("opened_at", None, id="missing-opened-at"),
        pytest.param("closed_at", None, id="missing-closed-at"),
    ],
)
def test_calculate_issue_durations_rejects_missing_required_timestamps(
    field: str,
    value: str | None,
) -> None:
    issue = make_issue(**{field: value})

    with pytest.raises(ValueError, match="missing required"):
        IssueResolutionTimeAnalysisService._calculate_issue_durations(issue)


@pytest.mark.parametrize(
    "field",
    ["opened_at", "closed_at"],
)
def test_calculate_issue_durations_rejects_malformed_required_timestamps(
    field: str,
) -> None:
    issue = make_issue(**{field: "not-a-timestamp"})

    with pytest.raises(ValueError, match=f"invalid {field}"):
        IssueResolutionTimeAnalysisService._calculate_issue_durations(issue)


def test_analyze_repositories_persists_average_durations() -> None:
    complete_issue = make_issue(
        first_comment_at="2015-01-03T00:00:00Z",
        first_assigned_at="2015-01-02T00:00:00Z",
        last_referenced_at="2015-01-05T00:00:00Z",
    )
    fallback_issue = make_issue(
        id=12,
        number=12,
        opened_at="2015-01-01T00:00:00Z",
        closed_at="2015-01-03T00:00:00Z",
    )
    session = object()

    @contextmanager
    def database_session() -> Iterator[object]:
        yield session

    analysis_repository = SimpleNamespace(save_result=Mock())
    database = SimpleNamespace(
        session=database_session,
        issue=SimpleNamespace(
            get_closed_issues_for_repo=Mock(
                return_value=[complete_issue, fallback_issue]
            )
        ),
        analysis_issues=analysis_repository,
    )
    repo = Repo(
        id=7,
        name="example",
        owner_login="owner",
        api_url="https://api.github.com/repos/owner/example",
    )

    IssueResolutionTimeAnalysisService(database).analyze_repositories([repo])

    analysis_repository.save_result.assert_called_once()
    result = analysis_repository.save_result.call_args.args[1]
    assert result.repo_id == repo.id
    assert result.total_solving_time_simple == 4 * _SECONDS_PER_DAY
    assert result.total_solving_time_complex == 4 * _SECONDS_PER_DAY
    assert result.before_work_time == _SECONDS_PER_DAY
    assert result.during_work_time == 3 * _SECONDS_PER_DAY
    assert result.after_work_time == 2 * _SECONDS_PER_DAY


def test_analyze_repositories_deletes_stale_result_when_no_issues_are_eligible() -> (
    None
):
    session = object()

    @contextmanager
    def database_session() -> Iterator[object]:
        yield session

    analysis_repository = SimpleNamespace(
        save_result=Mock(),
        delete_result=Mock(),
    )
    database = SimpleNamespace(
        session=database_session,
        issue=SimpleNamespace(get_closed_issues_for_repo=Mock(return_value=[])),
        analysis_issues=analysis_repository,
    )
    repo = Repo(
        id=7,
        name="example",
        owner_login="owner",
        api_url="https://api.github.com/repos/owner/example",
    )

    IssueResolutionTimeAnalysisService(database).analyze_repositories([repo])

    analysis_repository.delete_result.assert_called_once_with(session, repo.id)
    analysis_repository.save_result.assert_not_called()


def test_average_rounds_to_nearest_integer_second() -> None:
    assert IssueResolutionTimeAnalysisService._average([1, 2]) == 2
