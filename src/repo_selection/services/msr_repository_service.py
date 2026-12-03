from datetime import date, datetime

from src.data_collection.repo.repo import Repo
from src.repo_selection.models.msr_criteria import MsrCriteria


class MsrRepositoryService:
    criteria = MsrCriteria()

    def get_msr_repositories(self, repos: list[Repo]) -> list[Repo]:
        return [repo for repo in repos if self.meets_criteria(repo)]

    def meets_criteria(self, repo: Repo) -> bool:
        if (
            (repo.commit_count or 0) < self.criteria.minimum_commit_count
            or (repo.star_count or 0) < self.criteria.minimum_star_count
            or (repo.pull_request_count or 0) < self.criteria.minimum_pull_request_count
        ):
            return False

        metadata_updated = self._parse_date(repo.repo_data_last_updated_at)
        created = self._parse_date(repo.created_at)
        last_active = self._parse_date(repo.last_active)
        if metadata_updated is None or created is None or last_active is None:
            return False

        age_months = (metadata_updated - created).days / 30.44
        return (
            age_months >= self.criteria.minimum_repository_age_months
            and last_active <= metadata_updated
        )

    @staticmethod
    def _parse_date(value: str | None) -> date | None:
        if not value:
            return None
        try:
            return datetime.fromisoformat(value).date()
        except ValueError:
            return None
