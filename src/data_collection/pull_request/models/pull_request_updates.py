from sqlalchemy import UniqueConstraint

from src.data_collection.update_status.update_status import UpdateStatus


class PullRequestUpdates(UpdateStatus, table=True):
    __tablename__ = "pr_updates"
    __table_args__ = (UniqueConstraint("repo_id", name="uq_pr_updates_repo"),)
