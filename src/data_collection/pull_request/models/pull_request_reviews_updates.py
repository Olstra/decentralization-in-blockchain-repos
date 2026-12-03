from pydantic import ConfigDict
from sqlalchemy import UniqueConstraint
from sqlmodel import Field, SQLModel


class PullRequestReviewsUpdates(SQLModel, table=True):
    __tablename__ = "pr_reviews_updates"
    __table_args__ = (UniqueConstraint("repo_id", name="uq_pr_reviews_updates_repo"),)
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, primary_key=True, index=True)
    repo_id: int = Field(foreign_key="repos.id", index=True)
    last_updated_at: str | None = None
    collection_finished: bool = False
