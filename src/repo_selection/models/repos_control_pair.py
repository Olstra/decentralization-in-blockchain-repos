from sqlmodel import Field, SQLModel

from src.data_collection.repo.repo import Repo


class ReposControlPair(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    blockchain_repo_id: int = Field(foreign_key="repos.id")
    control_repo_id: int = Field(foreign_key="repos.id")
    blockchain_stars: int | None = None
    control_stars: int | None = None
    star_difference: float | None = None
    age_difference_days: int | None = None
    match_score: float

    @classmethod
    def from_repositories(
        cls,
        treatment: Repo,
        control: Repo,
        match_score: float,
        age_difference_days: int | None,
    ) -> "ReposControlPair":
        if treatment.id is None or control.id is None:
            raise ValueError("Both repositories need an id to create a pair.")

        return cls(
            blockchain_repo_id=treatment.id,
            control_repo_id=control.id,
            blockchain_stars=treatment.star_count,
            control_stars=control.star_count,
            star_difference=abs(
                (treatment.star_count or 0) - (control.star_count or 0)
            ),
            age_difference_days=age_difference_days,
            match_score=match_score,
        )
