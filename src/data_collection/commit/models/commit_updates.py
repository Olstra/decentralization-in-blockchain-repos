from sqlalchemy import UniqueConstraint

from src.data_collection.update_status.update_status import UpdateStatus


class CommitUpdates(UpdateStatus, table=True):
    __tablename__ = "commits_updates"
    __table_args__ = (UniqueConstraint("repo_id", name="uq_commits_updates_repo"),)
