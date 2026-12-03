from abc import ABC, abstractmethod
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime
from logging import getLogger

from src.analysis.decentrality_analysis.models.analysis_result import AnalysisResult
from src.analysis.decentrality_analysis.models.centrality_category import (
    CentralityCategory,
)
from src.analysis.decentrality_analysis.strategies.calculation_strategy import (
    CalculationStrategy,
)
from src.data_collection.repo.repo import Repo
from src.shared.constants import STUDY_END_DATE, STUDY_START_DATE

_logger = getLogger(__name__)


@dataclass(frozen=True)
class AnalysisMetrics:
    gini_index: float
    gini_centrality_value: str
    satoshi_index: float
    satoshi_centrality_value: str
    centrality_category: str


class BaseAnalyzer(ABC):
    def __init__(self, strategies: list[CalculationStrategy]) -> None:
        self.strategies = strategies

    def analyze(
        self,
        repo: Repo,
        contributions: list,
    ) -> list[AnalysisResult] | None:
        contributions = self.filter_contributions_in_study_period(contributions)
        if not contributions:
            _logger.warning(
                "No eligible contributions available to analyze for %s.",
                repo.name,
            )
            return None

        contributor_ids: list[str] = []
        for contribution in contributions:
            if (
                contributor_id := self.construct_contributor_identifier(contribution)
            ) and "[bot]" not in contributor_id:
                contributor_ids.append(contributor_id)

        contributions_per_author: Counter[str] = Counter()
        for contributor_id in contributor_ids:
            contributions_per_author[contributor_id] += 1

        if not contributions_per_author:
            _logger.warning(
                "Skipping analysis for %s: no valid contributors.",
                repo.name,
            )
            return None

        results = [
            strategy.calculate(
                contributions_per_author, self.get_centrality_category(), repo.id
            )
            for strategy in self.strategies
        ]

        if not results:
            return None

        return results

    @staticmethod
    def is_in_study_period(timestamp: datetime) -> bool:
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=UTC)
        utc_date = timestamp.astimezone(UTC).date()

        return STUDY_START_DATE <= utc_date <= STUDY_END_DATE

    @abstractmethod
    def get_centrality_category(self) -> CentralityCategory:
        raise NotImplementedError

    @abstractmethod
    def filter_contributions_in_study_period(
        self,
        contributions: list,
    ) -> list:
        raise NotImplementedError

    @abstractmethod
    def construct_contributor_identifier(self, contribution) -> str:
        raise NotImplementedError
