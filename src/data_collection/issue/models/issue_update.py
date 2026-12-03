from sqlalchemy import UniqueConstraint

from src.data_collection.update_status.update_status import UpdateStatus


class IssueUpdates(UpdateStatus, table=True):
    __tablename__ = "issues_updates"
    __table_args__ = (UniqueConstraint("repo_id", name="uq_issues_updates_repo"),)
