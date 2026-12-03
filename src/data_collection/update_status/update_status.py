from pydantic import ConfigDict
from sqlmodel import Field, SQLModel


class UpdateStatus(SQLModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, primary_key=True, index=True)
    repo_id: int = Field(foreign_key="repos.id", index=True)
    last_checkpoint: int = 0
    last_updated_at: str | None = None
    collection_finished: bool = False
