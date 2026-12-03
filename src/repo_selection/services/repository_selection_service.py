from collections.abc import Iterator
from datetime import datetime, timedelta
from logging import getLogger

from src.data_collection.repo.repo import Repo
from src.github_client.github_client import GitHubClient
from src.persistance.database import Database
from src.repo_selection.models.repos_control_pair import ReposControlPair
from src.repo_selection.models.repository_search_criteria import (
    RepositorySearchCriteria,
)
from src.repo_selection.services.non_blockchain_repository_search_service import (
    NonBlockchainRepositorySearchService,
)

_logger = getLogger(__name__)


class RepositorySelectionService:
    """Find and persist non-blockchain repositories similar to treatments."""

    def __init__(self, github: GitHubClient, database: Database) -> None:
        self.github = github
        self.database = database
        self.search_service = NonBlockchainRepositorySearchService(github)
        self.pair_repository = database.matched_control_pair

    def collect(
        self,
        blockchain_repositories: list[Repo],
    ) -> None:
        with self.database.session() as session:
            used_ids = self.pair_repository.get_matched_repository_ids(session)
            treatments = [
                repo for repo in blockchain_repositories if repo.id not in used_ids
            ]
            used_ids.update(repo.id for repo in treatments)
            excluded_urls = {
                self.search_service.normalize_repository_url(repo.api_url)
                for repo in blockchain_repositories
            }

            for treatment, control, score in self.find_pairs(
                treatments,
                excluded_urls,
                used_ids,
            ):
                control = self.database.repo.save(session, control)

                pair = ReposControlPair.from_repositories(
                    treatment,
                    control,
                    score,
                    self.pair_repository.age_difference_days(treatment, control),
                )
                self.pair_repository.save_matched_pair(session, pair)
                session.commit()
                used_ids.update((treatment.id, control.id))
                _logger.info("Saved match: %s <-> %s.", treatment.name, control.name)

    def find_pairs(
        self,
        blockchain_repositories: list[Repo],
        excluded_urls: set[str],
        used_repository_ids: set[int],
    ) -> Iterator[tuple[Repo, Repo, float]]:
        for treatment in blockchain_repositories:
            treatment_date = self._parse_date(treatment.created_at)
            if not treatment.language or treatment_date is None:
                _logger.info(
                    "Skipping %s: language or creation date is missing.",
                    treatment.name,
                )
                continue

            stars = treatment.star_count or 0
            if stars > 10000:
                star_tolerance, age_tolerance = 0.60, 730
            elif stars > 1000:
                star_tolerance, age_tolerance = 0.40, 540
            else:
                star_tolerance, age_tolerance = 0.25, 365

            excluded_for_treatment = set(excluded_urls)
            match: tuple[float, Repo] | None = None

            for _ in range(10):
                criteria = RepositorySearchCriteria(
                    language=treatment.language,
                    minimum_stars=max(0, int(stars * (1 - star_tolerance))),
                    maximum_stars=int(stars * (1 + star_tolerance)),
                    minimum_created_at=(
                        treatment_date - timedelta(days=age_tolerance)
                    ).isoformat(),
                    maximum_created_at=treatment_date.isoformat(),
                    excluded_urls=list(excluded_for_treatment),
                    per_page=100,
                )
                candidates = self.search_service.search(criteria)
                potential_matches: list[tuple[float, Repo]] = []

                for candidate in candidates:
                    candidate_key = self.search_service.normalize_repository_url(
                        candidate.api_url
                    )
                    if candidate.id in used_repository_ids or not self._same_language(
                        treatment,
                        candidate,
                    ):
                        excluded_for_treatment.add(candidate_key)
                        continue

                    star_distance = self._relative_star_distance(treatment, candidate)
                    age_distance = self.pair_repository.age_difference_days(
                        treatment,
                        candidate,
                    )
                    if (
                        age_distance is None
                        or star_distance > star_tolerance
                        or age_distance > age_tolerance
                    ):
                        excluded_for_treatment.add(candidate_key)
                        continue

                    score = self._pair_score(
                        star_distance,
                        age_distance,
                        star_tolerance,
                        age_tolerance,
                    )
                    potential_matches.append((score, candidate))

                for score, candidate in sorted(
                    potential_matches,
                    key=lambda item: item[0],
                ):
                    self.search_service.normalize_repository_url(candidate.api_url)
                    match = (score, candidate)
                    break

                if match:
                    break
                star_tolerance += 0.25
                age_tolerance += 365

            if not match:
                _logger.info(
                    "No matching control repository found for %s.", treatment.name
                )
                continue

            score, control = match
            excluded_urls.add(
                self.search_service.normalize_repository_url(control.api_url)
            )
            yield treatment, control, score

    @staticmethod
    def _same_language(first: Repo, second: Repo) -> bool:
        return bool(
            first.language
            and second.language
            and first.language.strip().casefold() == second.language.strip().casefold()
        )

    @staticmethod
    def _relative_star_distance(first: Repo, second: Repo) -> float:
        first_stars = first.star_count or 0
        second_stars = second.star_count or 0
        return abs(first_stars - second_stars) / max(first_stars, second_stars, 1)

    @staticmethod
    def _pair_score(
        star_distance: float,
        age_distance: int,
        star_tolerance: float,
        age_tolerance: int,
    ) -> float:
        return (
            star_distance / max(star_tolerance, 0.01)
            + age_distance / max(age_tolerance, 1)
        ) / 2

    @staticmethod
    def _parse_date(value: str | None):
        if not value:
            return None
        try:
            return datetime.fromisoformat(value).date()
        except ValueError:
            return None
