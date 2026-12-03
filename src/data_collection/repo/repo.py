from pydantic import AliasPath, ConfigDict
from sqlmodel import Field, SQLModel

from src.data_collection.source_field import source_field


class Repo(SQLModel, table=True):
    __tablename__ = "repos"
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int = Field(
        primary_key=True,
        validation_alias=AliasPath("source", "id"),
    )
    # fields needed for githubkit client
    name: str = source_field("name")
    owner_login: str = source_field("owner", "login")

    api_url: str = source_field("url", default=...)
    blockchain: str | None = None
    category: str | None = None
    commit_count: int | None = None
    contributors_count: int | None = None
    created_at: str | None = source_field("created_at")
    description: str | None = source_field("description")
    fork_count: int | None = source_field("forks_count")
    forked_commit_id: str | None = None
    forked_from: str | None = source_field("parent", "full_name")
    issue_count: int | None = source_field("open_issues_count")
    language: str | None = source_field("language")
    # TODO: rename field to pushed at for more clarity
    last_active: str | None = source_field("pushed_at")
    owner_id: int | None = source_field("owner", "id")
    pull_request_count: int | None = None
    repo_data_last_updated_at: str | None = None
    star_count: int | None = source_field("stargazers_count")
    updated_at: str | None = source_field("updated_at")
