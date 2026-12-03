import logging
from collections import Counter

from analysis.decentrality_analysis.models.centrality_category import CentralityCategory
from src.analysis.decentrality_analysis.models.analysis_result import AnalysisResult
from src.analysis.decentrality_analysis.models.centrality_level import CentralityLevel
from src.analysis.decentrality_analysis.models.metric_type import MetricType
from src.analysis.decentrality_analysis.strategies.calculation_strategy import (
    CalculationStrategy,
)
from src.analysis.decentrality_analysis.strategies.exceptions import CalculationError

_logger = logging.getLogger(__name__)


class GiniIndexStrategy(CalculationStrategy):
    def get_metric_type(self) -> MetricType:
        return MetricType.GINI_INDEX

    def _calculate(
        self,
        contributions_per_author: Counter[str],
        centrality_category: CentralityCategory,
        repo_id: int,
    ) -> AnalysisResult:
        result = self._calculate_gini_index(contributions_per_author)

        return AnalysisResult(
            metric=self.get_metric_type(),
            result=result,
            centrality_category=centrality_category,
            centrality_value=self._map_result_to_centrality_level(result),
            repo_id=repo_id,
        )

    @staticmethod
    def _calculate_gini_index(contributions_per_author: Counter[str]) -> float:
        """Calculates the Gini Index manually from the standard formula:
        $$GI = \frac{\\sum_{i=1}^{n}((2i - n - 1) \\cdot x_i)}{n \\cdot \\sum_{i=1}^{n}(x_i)}$$
        """
        sorted_counts = sorted(contributions_per_author.values())
        n = len(sorted_counts)
        total_sum_recommendations = sum(sorted_counts)

        if n == 0 or total_sum_recommendations == 0:
            return 0.0

        dividend = sum(
            (2 * i - n - 1) * val for i, val in enumerate(sorted_counts, start=1)
        )
        divisor = n * total_sum_recommendations

        if divisor == 0:
            raise CalculationError("Divisor in Gini index calculation is zero.")

        gini = dividend / divisor

        return max(0.0, min(1.0, gini))

    def _map_result_to_centrality_level(
        self, result: float, total_contributors: int | None = None
    ) -> CentralityLevel:
        if not 0.0 <= result <= 1.0:
            raise CalculationError(f"Gini index must be between 0 and 1; got {result}")

        if result < 0.2:
            return CentralityLevel.VERY_LOW
        if result < 0.4:
            return CentralityLevel.LOW
        if result < 0.6:
            return CentralityLevel.MEDIUM
        if result < 0.8:
            return CentralityLevel.HIGH
        return CentralityLevel.VERY_HIGH
