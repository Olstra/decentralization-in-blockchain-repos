from sqlalchemy import Integer, inspect
from sqlmodel import Session, SQLModel, create_engine, select

import src.persistance.tables  # noqa: F401
from src.analysis.issue_resolution_time.models.analysis_issue import AnalysisIssue
from src.analysis.issue_resolution_time.repositories.analysis_issue_repository import (
    AnalysisIssueRepository,
)
from src.data_collection.repo.repo import Repo


def test_save_result_updates_the_existing_repo_row() -> None:
    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(engine)

    with Session(engine) as session:
        session.add(
            Repo(
                id=7,
                name="example",
                owner_login="owner",
                api_url="https://api.github.com/repos/owner/example",
            )
        )
        session.commit()

        AnalysisIssueRepository.save_result(
            session,
            AnalysisIssue(
                repo_id=7,
                total_solving_time_simple=100,
                total_solving_time_complex=100,
                before_work_time=20,
                during_work_time=50,
                after_work_time=30,
            ),
        )
        session.commit()

        AnalysisIssueRepository.save_result(
            session,
            AnalysisIssue(
                repo_id=7,
                total_solving_time_simple=120,
                total_solving_time_complex=120,
                before_work_time=None,
                during_work_time=None,
                after_work_time=None,
            ),
        )
        session.commit()

        results = session.exec(select(AnalysisIssue)).all()
        assert len(results) == 1
        assert results[0].total_solving_time_simple == 120
        assert results[0].total_solving_time_complex == 120
        assert results[0].before_work_time is None
        assert results[0].during_work_time is None
        assert results[0].after_work_time is None


def test_analysis_issue_duration_columns_use_integer_types() -> None:
    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(engine)

    columns = {
        column["name"]: column["type"]
        for column in inspect(engine).get_columns("analysis_issues")
    }

    assert isinstance(columns["total_solving_time_simple"], Integer)
    assert isinstance(columns["total_solving_time_complex"], Integer)
    assert isinstance(columns["before_work_time"], Integer)
    assert isinstance(columns["during_work_time"], Integer)
    assert isinstance(columns["after_work_time"], Integer)


def test_delete_result_removes_existing_repo_row() -> None:
    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(engine)

    with Session(engine) as session:
        session.add(
            Repo(
                id=7,
                name="example",
                owner_login="owner",
                api_url="https://api.github.com/repos/owner/example",
            )
        )
        session.add(
            AnalysisIssue(
                repo_id=7,
                total_solving_time_simple=100,
                total_solving_time_complex=100,
            )
        )
        session.commit()

        AnalysisIssueRepository.delete_result(session, 7)
        session.commit()

        assert session.exec(select(AnalysisIssue)).all() == []
