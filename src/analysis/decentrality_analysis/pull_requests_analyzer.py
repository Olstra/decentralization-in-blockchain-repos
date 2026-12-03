from logging import getLogger

from src.analysis.decentrality_analysis.base_analyzer import (
    BaseAnalyzer,
)
from src.analysis.decentrality_analysis.models.centrality_category import (
    CentralityCategory,
)
from src.data_collection.pull_request.models.pull_request import PullRequest

_logger = getLogger(__name__)


class PullRequestsAnalyzer(BaseAnalyzer):
    def get_centrality_category(self) -> CentralityCategory:
        return CentralityCategory.IMPROVEMENT_PROTOCOL

    def filter_contributions_in_study_period(
        self,
        contributions: list[PullRequest],
    ) -> list[PullRequest]:
        result = []

        for pull_request in contributions:
            if pull_request.state.casefold() != "closed":
                continue

            if pull_request.opened_at is None or pull_request.closed_at is None:
                _logger.warning(
                    "Closed pull request #%s has a missing opened_at or closed_at "
                    "timestamp; skipping ...",
                    pull_request.number,
                )
                continue

            if self.is_in_study_period(
                pull_request.opened_at
            ) and self.is_in_study_period(pull_request.closed_at):
                result.append(pull_request)

        return result

    def construct_contributor_identifier(self, contribution: PullRequest) -> str:
        normalized_login = (
            contribution.user_login.strip().casefold()
            if contribution.user_login and contribution.user_login.strip()
            else None
        )

        return f"id_{contribution.user_id}-login_{normalized_login or ''}"
