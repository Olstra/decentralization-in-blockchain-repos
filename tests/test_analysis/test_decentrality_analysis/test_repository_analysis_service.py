from collections.abc import Generator
from contextlib import contextmanager
from types import SimpleNamespace
from typing import cast
from unittest.mock import Mock

import pytest

from src.analysis.decentrality_analysis.models.analysis_commit import AnalysisCommit
from src.analysis.decentrality_analysis.models.analysis_pull_request import (
    AnalysisPullRequest,
)
from src.analysis.decentrality_analysis.models.centrality_category import (
    CentralityCategory,
)
from src.analysis.decentrality_analysis.models.centrality_level import CentralityLevel
from src.analysis.decentrality_analysis.repository_analysis_service import (
    RepositoryAnalysisService,
)
from src.data_collection.commit.models.commit import Commit
from src.data_collection.pull_request.models.pull_request import PullRequest
from src.data_collection.repo.repo import Repo
from src.persistance.database import Database


def _make_commit(number: int, author: str) -> Commit:
    return Commit(
        hash=f"commit-{number}",
        repo_id=7,
        author_name=author,
        author_email=f"{author}@example.com",
    )


def _make_pull_request(number: int, user_id: int, login: str) -> PullRequest:
    return PullRequest(
        number=number,
        repo_id=7,
        state="closed",
        user_login=login,
        user_id=user_id,
    )


@pytest.mark.parametrize(
    ("include_commits", "include_pull_requests"),
    [(False, False), (False, True), (True, True)],
)
def test_analyze_repositories_calculates_contributions_for_commits_and_prs(
    include_commits: bool,
    include_pull_requests: bool,
) -> None:
    commits = (
        [
            _make_commit(1, "alice"),
            _make_commit(2, "alice"),
            _make_commit(3, "alice"),
            _make_commit(4, "bob"),
            _make_commit(5, "automation[bot]"),
        ]
        if include_commits
        else []
    )
    pull_requests = (
        [
            _make_pull_request(1, 11, "alice"),
            _make_pull_request(2, 11, "alice-renamed"),
            _make_pull_request(3, 11, "alice"),
            _make_pull_request(4, 12, "bob"),
            _make_pull_request(5, 13, "automation[bot]"),
        ]
        if include_pull_requests
        else []
    )

    @contextmanager
    def database_session() -> Generator[object]:
        yield object()

    analysis_commits = SimpleNamespace(
        save_result=Mock(),
        delete_result=Mock(),
    )
    analysis_pull_requests = SimpleNamespace(
        save_result=Mock(),
        delete_result=Mock(),
    )
    database = cast(
        Database,
        SimpleNamespace(
            session=database_session,
            commit=SimpleNamespace(get_commits_for_repo=Mock(return_value=commits)),
            pull_request=SimpleNamespace(
                get_pull_requests_for_repo=Mock(return_value=pull_requests)
            ),
            analysis_commits=analysis_commits,
            analysis_pull_requests=analysis_pull_requests,
        ),
    )
    repo = Repo(
        id=7,
        name="example",
        owner_login="owner",
        api_url="https://api.github.com/repos/owner/example",
    )

    RepositoryAnalysisService(database).analyze_repositories([repo])

    if include_commits:
        analysis_commits.save_result.assert_called_once()
        commit_result: AnalysisCommit = analysis_commits.save_result.call_args.args[1]
        assert commit_result.repo_id == repo.id
        assert commit_result.gini_index == pytest.approx(0.25)
        assert commit_result.gini_centrality_value == CentralityLevel.LOW.value
        assert commit_result.nakamoto_index == 1
        assert commit_result.nakamoto_centrality_value == CentralityLevel.MEDIUM.value
        assert commit_result.centrality_category == (
            CentralityCategory.REF_CLIENT_DEV.value
        )
    else:
        analysis_commits.delete_result.assert_called_once()
        assert analysis_commits.delete_result.call_args.args[1] == repo.id

    if include_pull_requests:
        analysis_pull_requests.save_result.assert_called_once()
        pull_request_result: AnalysisPullRequest = (
            analysis_pull_requests.save_result.call_args.args[1]
        )
        assert pull_request_result.repo_id == repo.id
        assert pull_request_result.gini_index == pytest.approx(0.25)
        assert pull_request_result.gini_centrality_value == CentralityLevel.LOW.value
        assert pull_request_result.nakamoto_index == 1
        assert (
            pull_request_result.nakamoto_centrality_value
            == CentralityLevel.MEDIUM.value
        )
        assert pull_request_result.centrality_category == (
            CentralityCategory.IMPROVEMENT_PROTOCOL.value
        )
    else:
        analysis_pull_requests.delete_result.assert_called_once()
        assert analysis_pull_requests.delete_result.call_args.args[1] == repo.id
