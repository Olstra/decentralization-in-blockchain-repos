from datetime import datetime
from logging import getLogger

from analysis.decentrality_analysis.models.centrality_category import CentralityCategory
from src.analysis.decentrality_analysis.base_analyzer import (
    BaseAnalyzer,
)
from src.data_collection.commit.models.commit import Commit

_logger = getLogger(__name__)


class CommitsAnalyzer(BaseAnalyzer):
    def get_centrality_category(self) -> CentralityCategory:
        return CentralityCategory.REF_CLIENT_DEV

    def filter_contributions_in_study_period(
        self,
        contributions: list[Commit],
    ) -> list[Commit]:
        result = []

        for commit in contributions:
            if not commit.authored_at:
                _logger.warning(
                    "Commit %s has no authored_at timestamp; skipping.",
                    commit.hash,
                )
                continue

            try:
                authored_at = datetime.fromisoformat(commit.authored_at)
            except ValueError:
                _logger.warning(
                    "Commit %s has an invalid authored_at timestamp %r; skipping.",
                    commit.hash,
                    commit.authored_at,
                )
                continue

            if self.is_in_study_period(authored_at):
                result.append(commit)

        return result

    def construct_contributor_identifier(self, contribution: Commit) -> str:
        normalized_email = (
            contribution.author_email.strip().casefold()
            if contribution.author_email and contribution.author_email.strip()
            else None
        )
        normalized_name = (
            contribution.author_name.strip().casefold()
            if contribution.author_name and contribution.author_name.strip()
            else None
        )

        if normalized_email is None and normalized_name is None:
            raise ValueError(
                "Either email or name is required to construct a contributor ID."
            )

        return f"email_{normalized_email or ''}-name_{normalized_name or ''}"
