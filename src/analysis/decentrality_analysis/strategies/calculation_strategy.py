import logging
from abc import ABC, abstractmethod
from collections import Counter

from src.analysis.decentrality_analysis.models.analysis_result import AnalysisResult
from src.analysis.decentrality_analysis.models.centrality_category import (
    CentralityCategory,
)
from src.analysis.decentrality_analysis.models.centrality_level import CentralityLevel
from src.analysis.decentrality_analysis.models.metric_type import MetricType

_logger = logging.getLogger(__name__)


class CalculationStrategy(ABC):
    def calculate(
        self,
        contributions_per_author: Counter[str],
        centrality_category: CentralityCategory,
        repo_id: int,
    ) -> AnalysisResult:
        _logger.info("Calculating %s for contributions ...", self.get_metric_type())

        try:
            result = self._calculate(
                contributions_per_author, centrality_category, repo_id
            )
        except Exception:
            _logger.exception("Failed to calculate %s", self.get_metric_type())
            raise

        _logger.info("Finished calculating %s", self.get_metric_type())

        return result

    @abstractmethod
    def get_metric_type(self) -> MetricType:
        raise NotImplementedError

    @abstractmethod
    def _calculate(
        self,
        contributions_per_author: Counter[str],
        centrality_category: CentralityCategory,
        repo_id: int,
    ) -> AnalysisResult:
        """Implement the metric calculation in subclasses."""
        raise NotImplementedError

    @abstractmethod
    def _map_result_to_centrality_level(
        self, result: float, total_contributors: int | None = None
    ) -> CentralityLevel:
        """Implement the metric calculation in subclasses."""
        raise NotImplementedError
