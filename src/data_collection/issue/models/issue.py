from pydantic import ConfigDict
from sqlalchemy import UniqueConstraint
from sqlmodel import Field, SQLModel

from src.data_collection.source_field import source_field


class Issue(SQLModel, table=True):
    __tablename__ = "issues"
    __table_args__ = (
        UniqueConstraint("repo_id", "number", name="uq_issue_repo_number"),
    )
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, primary_key=True, index=True)
    repo_id: int = Field(foreign_key="repos.id", index=True)

    github_id: str = source_field("id", index=True)
    number: int = source_field("number")
    title: str = source_field("title")
    state: str = source_field("state")
    opened_at: str = source_field("createdAt")
    closed_at: str | None = source_field("closedAt")

    first_comment_at: str | None = None
    first_assigned_at: str | None = None
    last_referenced_at: str | None = None
