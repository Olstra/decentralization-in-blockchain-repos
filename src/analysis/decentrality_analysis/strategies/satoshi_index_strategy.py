from collections import Counter

from analysis.decentrality_analysis.models.centrality_category import CentralityCategory
from analysis.decentrality_analysis.models.metric_type import MetricType
from analysis.decentrality_analysis.strategies.exceptions import CalculationError
from src.analysis.decentrality_analysis.models.analysis_result import AnalysisResult
from src.analysis.decentrality_analysis.models.centrality_level import CentralityLevel
from src.analysis.decentrality_analysis.strategies.calculation_strategy import (
    CalculationStrategy,
)


class SatoshiIndexStrategy(CalculationStrategy):
    """
    Smallest number of top contributors whose contributions exceed the configured share.
    """

    _threshold = 0.51

    @property
    def threshold(self) -> float:
        return self._threshold

    def get_metric_type(self) -> MetricType:
        return MetricType.SATOSHI_INDEX

    def _calculate(
            self,
            contributions_per_author: Counter[str],
            centrality_category: CentralityCategory,
            repo_id: int,
    ) -> AnalysisResult:
        if any(count < 0 for count in contributions_per_author.values()):
            raise CalculationError("Contribution counts cannot be negative.")

        total = sum(contributions_per_author.values())

        if total <= 0:
            raise CalculationError(
                "Total contribution count must be greater than zero for Nakamoto index."
            )

        accumulated = 0
        nakamoto_index = 0
        for contribution_count in sorted(
                contributions_per_author.values(), reverse=True
        ):
            accumulated += contribution_count
            nakamoto_index += 1
            if accumulated / total > self.threshold:
                break

        total_authors = sum(
            1 for count in contributions_per_author.values() if count > 0
        )

        if not total_authors or total_authors <= 0:
            raise CalculationError("total_contributors must be >= 0.")
        if not 1 <= nakamoto_index <= total_authors:
            raise CalculationError(
                "Nakamoto index must be between 1 and total number of contributors."
            )

        satoshi_index = nakamoto_index / total_authors

        return AnalysisResult(
            metric=self.get_metric_type(),
            result=satoshi_index,
            centrality_category=centrality_category,
            centrality_value=self._map_result_to_centrality_level(
                satoshi_index, total_authors
            ),
            repo_id=repo_id,
        )

    def _map_result_to_centrality_level(self, result: float, total_contributors: int | None = None) -> CentralityLevel:
        """
        Map the Satoshi index to a centrality level defined in our application.

        Satoshi index = normalized Nakamoto index = nakamoto index / total contributors.

        Nakamoto index = the minimum number of contributors of <entity> (e.g. PRs, Commits, etc.)
        needed to exceed the configured share (e.g. 51%) for that <entity>.
        """
        if result < 0.2:
            return CentralityLevel.VERY_HIGH
        if result < 0.4:
            return CentralityLevel.HIGH
        if result < 0.6:
            return CentralityLevel.MEDIUM
        if result < 0.8:
            return CentralityLevel.LOW
        return CentralityLevel.VERY_LOW
