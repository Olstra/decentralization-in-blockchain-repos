from sqlalchemy import UniqueConstraint
from sqlmodel import Field, SQLModel


class AnalysisIssue(SQLModel, table=True):
    __tablename__ = "analysis_issues"
    __table_args__ = (UniqueConstraint("repo_id", name="uq_analysis_issues_repo_id"),)

    id: int | None = Field(default=None, primary_key=True)
    repo_id: int = Field(foreign_key="repos.id", index=True)
    total_solving_time_simple: int
    total_solving_time_complex: int
    before_work_time: int | None = None
    during_work_time: int | None = None
    after_work_time: int | None = None
