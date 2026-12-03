from datetime import datetime

from pydantic import ConfigDict
from sqlalchemy import JSON, UniqueConstraint
from sqlmodel import Field, SQLModel

from src.data_collection.pull_request.models.pull_request_review import (
    PullRequestReview,
)
from src.data_collection.source_field import source_field


class PullRequest(SQLModel, table=True):
    __tablename__ = "pull_requests"
    __table_args__ = (UniqueConstraint("repo_id", "number", name="uq_repo_id_number"),)
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, primary_key=True, index=True)
    number: int = source_field("number")
    repo_id: int = Field(foreign_key="repos.id", index=True)
    state: str = source_field("state")
    user_login: str = source_field("user", "login")
    user_id: int = source_field("user", "id")

    opened_at: datetime | None = source_field("created_at", default=None)
    closed_at: datetime | None = source_field("closed_at", default=None)
    merged_at: datetime | None = source_field("merged_at")

    reviewers_ids: list[int] = Field(default_factory=list, sa_type=JSON)
    reviewers_logins: list[str] = Field(default_factory=list, sa_type=JSON)

    @property
    def reviews(self) -> list[PullRequestReview]:
        return [
            PullRequestReview(user_id=user_id, user_login=user_login)
            for user_id, user_login in zip(self.reviewers_ids, self.reviewers_logins)
        ]
