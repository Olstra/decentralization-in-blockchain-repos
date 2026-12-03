from datetime import date, datetime

from sqlmodel import Session, select

from src.data_collection.repo.repo import Repo
from src.repo_selection.models.repos_control_pair import ReposControlPair


class ReposControlPairRepository:
    __tablename__ = "repos_control_pairs"

    @staticmethod
    def get_matched_repository_ids(session: Session) -> set[int]:
        statement = select(
            ReposControlPair.blockchain_repo_id,
            ReposControlPair.control_repo_id,
        )
        return {
            repo_id
            for pair_ids in session.exec(statement).all()
            for repo_id in pair_ids
        }

    @staticmethod
    def save_matched_pair(session: Session, pair: ReposControlPair) -> int:
        session.add(pair)
        session.flush()
        if pair.id is None:
            raise RuntimeError("Matched control pair was not assigned a database id.")
        return pair.id

    @staticmethod
    def age_difference_days(first: Repo, second: Repo) -> int | None:
        first_date = ReposControlPairRepository._parse_date(first.created_at)
        second_date = ReposControlPairRepository._parse_date(second.created_at)
        if first_date is None or second_date is None:
            return None
        return abs((first_date - second_date).days)

    @staticmethod
    def _parse_date(value: str | None) -> date | None:
        if not value or value.strip().casefold() in {"na", "none"}:
            return None
        try:
            return datetime.fromisoformat(value).date()
        except ValueError:
            return None
