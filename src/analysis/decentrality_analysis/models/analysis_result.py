from sqlalchemy import JSON, UniqueConstraint
from sqlmodel import Field, SQLModel

from src.analysis.decentrality_analysis.models.centrality_category import (
    CentralityCategory,
)
from src.analysis.decentrality_analysis.models.centrality_level import CentralityLevel
from src.analysis.decentrality_analysis.models.metric_type import MetricType


class AnalysisResult(SQLModel, table=True):
    __tablename__ = "analysis_results"
    __table_args__ = (
        UniqueConstraint(
            "repo_id",
            "centrality_category",
            "metric",
            name="uq_analysis_result_repo_category_metric",
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    centrality_category: CentralityCategory
    centrality_value: CentralityLevel
    metric: MetricType
    result: int | float = Field(sa_type=JSON)
    repo_id: int = Field(foreign_key="repos.id", index=True)
