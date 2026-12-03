from sqlalchemy import delete
from sqlmodel import Session, select

from src.analysis.issue_resolution_time.models.analysis_issue import AnalysisIssue


class AnalysisIssueRepository:
    @staticmethod
    def save_result(session: Session, result: AnalysisIssue) -> None:
        existing = session.exec(
            select(AnalysisIssue).where(AnalysisIssue.repo_id == result.repo_id)
        ).first()

        if existing is None:
            session.add(result)
            return

        existing.total_solving_time_simple = result.total_solving_time_simple
        existing.total_solving_time_complex = result.total_solving_time_complex
        existing.before_work_time = result.before_work_time
        existing.during_work_time = result.during_work_time
        existing.after_work_time = result.after_work_time
        session.add(existing)

    @staticmethod
    def delete_result(session: Session, repo_id: int) -> None:
        session.exec(delete(AnalysisIssue).where(AnalysisIssue.repo_id == repo_id))
