from src.data_collection.pull_request.models.pull_request_updates import (
    PullRequestUpdates,
)
from src.data_collection.update_status.update_status_repository import (
    UpdateStatusRepository,
)


class PullRequestUpdatesRepository(UpdateStatusRepository[PullRequestUpdates]):
    @property
    def model(self) -> type[PullRequestUpdates]:
        return PullRequestUpdates
