from sqlalchemy import delete
from sqlmodel import Session

from src.analysis.decentrality_analysis.models.analysis_result import AnalysisResult


class AnalysisResultRepository:
    @staticmethod
    def save_results(session: Session, results: list[AnalysisResult]) -> None:
        if not results:
            return

        repo_id = results[0].repo_id
        centrality_category = results[0].centrality_category
        session.exec(
            delete(AnalysisResult).where(
                AnalysisResult.repo_id == repo_id,
                AnalysisResult.centrality_category == centrality_category,
            )
        )
        session.add_all(results)
