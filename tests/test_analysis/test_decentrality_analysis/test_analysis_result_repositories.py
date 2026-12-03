from sqlmodel import Session, SQLModel, create_engine, select

from src.analysis.decentrality_analysis.models.analysis_commit import AnalysisCommit
from src.analysis.decentrality_analysis.models.analysis_pull_request import (
    AnalysisPullRequest,
)
from src.analysis.decentrality_analysis.repositories.analysis_commit_repository import (
    AnalysisCommitRepository,
)
from src.analysis.decentrality_analysis.repositories.analysis_pull_request_repository import (
    AnalysisPullRequestRepository,
)
from src.data_collection.repo.repo import Repo


def _add_repo(session: Session) -> None:
    session.add(
        Repo(
            id=7,
            name="example",
            owner_login="owner",
            api_url="https://api.github.com/repos/owner/example",
        )
    )
    session.commit()


def test_analysis_commit_repository_upserts_and_deletes_result() -> None:
    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(engine)

    with Session(engine) as session:
        _add_repo(session)
        AnalysisCommitRepository.save_result(
            session,
            AnalysisCommit(
                repo_id=7,
                gini_index=0.25,
                gini_centrality_value="low",
                nakamoto_index=2,
                nakamoto_centrality_value="medium",
                centrality_category="Reference client development concentration",
            ),
        )
        session.commit()

        AnalysisCommitRepository.save_result(
            session,
            AnalysisCommit(
                repo_id=7,
                gini_index=0.5,
                gini_centrality_value="medium",
                nakamoto_index=3,
                nakamoto_centrality_value="high",
                centrality_category="Reference client development concentration",
            ),
        )
        session.commit()

        results = session.exec(select(AnalysisCommit)).all()
        assert len(results) == 1
        assert results[0].gini_index == 0.5
        assert results[0].gini_centrality_value == "medium"
        assert results[0].nakamoto_index == 3
        assert results[0].nakamoto_centrality_value == "high"
        assert (
            results[0].centrality_category
            == "Reference client development concentration"
        )

        AnalysisCommitRepository.delete_result(session, 7)
        session.commit()
        assert session.exec(select(AnalysisCommit)).all() == []


def test_analysis_pull_request_repository_upserts_and_deletes_result() -> None:
    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(engine)

    with Session(engine) as session:
        _add_repo(session)
        AnalysisPullRequestRepository.save_result(
            session,
            AnalysisPullRequest(
                repo_id=7,
                gini_index=0.25,
                gini_centrality_value="low",
                nakamoto_index=2,
                nakamoto_centrality_value="medium",
                centrality_category="Improvement protocol layer",
            ),
        )
        session.commit()

        AnalysisPullRequestRepository.save_result(
            session,
            AnalysisPullRequest(
                repo_id=7,
                gini_index=0.5,
                gini_centrality_value="medium",
                nakamoto_index=3,
                nakamoto_centrality_value="high",
                centrality_category="Improvement protocol layer",
            ),
        )
        session.commit()

        results = session.exec(select(AnalysisPullRequest)).all()
        assert len(results) == 1
        assert results[0].gini_index == 0.5
        assert results[0].gini_centrality_value == "medium"
        assert results[0].nakamoto_index == 3
        assert results[0].nakamoto_centrality_value == "high"
        assert results[0].centrality_category == "Improvement protocol layer"

        AnalysisPullRequestRepository.delete_result(session, 7)
        session.commit()
        assert session.exec(select(AnalysisPullRequest)).all() == []
