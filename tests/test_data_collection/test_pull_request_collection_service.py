from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import Mock, call

from sqlmodel import Session, SQLModel, create_engine, select

from src.data_collection.pull_request.models.pull_request import PullRequest
from src.data_collection.pull_request.repositories.pull_request_repository import (
    PullRequestRepository,
)
from src.data_collection.pull_request.repositories.pull_requests_updates_repository import (
    PullRequestUpdatesRepository,
)
from src.data_collection.pull_request.services.pull_request_collection_service import (
    PullRequestCollectionService,
)
from src.data_collection.repo.repo import Repo


def test_collect_uses_repo_id_and_page_separately_and_saves_pull_requests() -> None:
    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(engine)

    @contextmanager
    def session():
        with Session(engine) as database_session:
            yield database_session

    database = SimpleNamespace(
        session=session,
        pull_request=PullRequestRepository(),
        pull_request_updates=PullRequestUpdatesRepository(),
    )
    pull_request = PullRequest(
        number=42,
        repo_id=7,
        state="closed",
        user_login="contributor",
        user_id=9,
    )
    get_pull_requests = Mock(side_effect=[[pull_request], []])
    github = SimpleNamespace(
        pull_requests=SimpleNamespace(get=get_pull_requests),
    )
    repo = Repo(
        id=7,
        name="example",
        owner_login="owner",
        api_url="https://api.github.com/repos/owner/example",
    )

    PullRequestCollectionService(database, github).collect([repo])

    assert get_pull_requests.call_args_list == [
        call(owner="owner", repo_name="example", repo_id=7, page=1),
        call(owner="owner", repo_name="example", repo_id=7, page=2),
    ]
    with Session(engine) as database_session:
        saved_pull_request = database_session.exec(
            select(PullRequest).where(
                PullRequest.repo_id == 7,
                PullRequest.number == 42,
            )
        ).one()
        assert saved_pull_request.number == 42
