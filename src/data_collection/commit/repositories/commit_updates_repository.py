from src.data_collection.commit.models.commit_updates import CommitUpdates
from src.data_collection.update_status.update_status_repository import (
    UpdateStatusRepository,
)


class CommitUpdatesRepository(UpdateStatusRepository[CommitUpdates]):
    @property
    def model(self) -> type[CommitUpdates]:
        return CommitUpdates
