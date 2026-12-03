from collections.abc import Iterator
from contextlib import contextmanager
from threading import Lock
from typing import Self

from sqlalchemy import create_engine
from sqlmodel import Session, SQLModel

import src.persistance.tables  # noqa: F401
from src.analysis.decentrality_analysis.repositories.analysis_result_repository import (
    AnalysisResultRepository,
)
from src.analysis.issue_resolution_time.repositories.analysis_issue_repository import (
    AnalysisIssueRepository,
)
from src.data_collection.commit.repositories.commit_repository import CommitRepository
from src.data_collection.commit.repositories.commit_updates_repository import (
    CommitUpdatesRepository,
)
from src.data_collection.issue.repositories.issue_repository import IssueRepository
from src.data_collection.issue.repositories.issue_updates_repository import (
    IssueUpdatesRepository,
)
from src.data_collection.pull_request.repositories.pull_request_repository import (
    PullRequestRepository,
)
from src.data_collection.pull_request.repositories.pull_request_reviews_updates_repository import (
    PullRequestReviewsUpdatesRepository,
)
from src.data_collection.pull_request.repositories.pull_requests_updates_repository import (
    PullRequestUpdatesRepository,
)
from src.data_collection.repo.repo_repository import RepoRepository
from src.shared.paths import DB_FILE


class Database:
    """Database singleton."""

    _instance: "Database | None" = None
    _lock = Lock()

    @contextmanager
    def session(self) -> Iterator[Session]:
        with Session(self.engine) as session:
            try:
                yield session
                session.commit()
            except Exception:
                session.rollback()
                raise

    def __new__(cls) -> Self:
        with cls._lock:
            if cls._instance is None:
                instance = super().__new__(cls)
                instance._initialized = False
                cls._instance = instance

        return cls._instance

    def __init__(self) -> None:
        if self._initialized:
            return

        self.engine = create_engine(f"sqlite:///{DB_FILE}")

        SQLModel.metadata.create_all(self.engine)

        self.repo = RepoRepository()
        self.commit = CommitRepository()
        self.commit_updates = CommitUpdatesRepository()
        self.pull_request = PullRequestRepository()
        self.pull_request_updates = PullRequestUpdatesRepository()
        self.pull_request_reviews_updates = PullRequestReviewsUpdatesRepository()
        self.issue = IssueRepository()
        self.issue_updates = IssueUpdatesRepository()
        self.analysis_issues = AnalysisIssueRepository()
        self.analysis_results = AnalysisResultRepository()

        self._initialized = True
