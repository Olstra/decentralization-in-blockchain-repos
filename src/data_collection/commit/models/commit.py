from pydantic import ConfigDict
from sqlalchemy import UniqueConstraint
from sqlmodel import Field, SQLModel

from src.data_collection.source_field import source_field


class Commit(SQLModel, table=True):
    __tablename__ = "commits"
    __table_args__ = (UniqueConstraint("repo_id", "hash", name="uq_commit_repo_hash"),)
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, primary_key=True, index=True)
    hash: str
    repo_id: int = Field(foreign_key="repos.id", index=True)
    message: str | None = source_field("message")

    author_name: str | None = source_field("author", "name")
    author_email: str | None = source_field("author", "email")
    authored_at: str | None = source_field("author", "date")

    committer_name: str | None = source_field("committer", "name")
    committer_email: str | None = source_field("committer", "email")
    committed_at: str | None = source_field("committer", "date")
