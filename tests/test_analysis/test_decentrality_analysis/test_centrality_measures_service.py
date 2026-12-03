import unittest
from unittest.mock import Mock

from src.analysis.decentrality_analysis.centrality_measures_service import (
    CentralityMeasuresService,
)

from src.analysis.decentrality_analysis.repository_analysis_service import (
    RepositoryAnalysisService,
)
from src.analysis.decentrality_analysis.strategies.calculation_strategy import (
    CalculationStrategy,
)
from src.analysis.decentrality_analysis.strategies.gini_index_strategy import (
    GiniIndexStrategy,
)
from src.analysis.decentrality_analysis.strategies.satoshi_index_strategy import (
    SatoshiIndexStrategy,
)
from src.data_collection.commit.models.commit import Commit


class TestCentralityMeasuresService(unittest.TestCase):
    def setUp(self):
        self._strategies: list[CalculationStrategy] = [
            GiniIndexStrategy(),
            SatoshiIndexStrategy(),
        ]

    @staticmethod
    def make_commit(author_name: str, author_email: str) -> Commit:
        commit = Mock(spec=Commit)
        commit.author_name = author_name
        commit.author_email = author_email
        return commit

    def test_analysis_with_one_developer_and_multiple_commits(self):
        commits = [
            self.make_commit("Alice", "alice@example.com"),
            self.make_commit("Alice", "alice@example.com"),
            self.make_commit("Alice", "alice@example.com"),
        ]
        service = CentralityMeasuresService(
            self._strategies,
            commits,
            RepositoryAnalysisService.get_commit_contributor_id,
        )

        results = service.analyze()

        self.assertIsNotNone(results, "Analysis result should not be None.")
        self.assertEqual(
            len(self._strategies),
            len(results),
            f"Expected {len(self._strategies)} analysis results.",
        )
        self.assertEqual(0.0, results[0].result, "Gini index should be 0.0")
        self.assertEqual(1, results[1].result, "Nakamoto index should be 1")

    def test_analysis_filters_bot_commits(self):
        cases = [
            ("dependabot[bot]", "dependabot[bot]@users.noreply.github.com", True),
            ("renovate[bot]", "normal@email.com", True),
            ("normal_name", "dependabot[bot]@users.noreply.github.com", True),
            ("normal_name", "renovate@example.com", False),
        ]

        for author_name, author_email, should_be_skipped in cases:
            with self.subTest(author_name=author_name, author_email=author_email):
                commit = self.make_commit(author_name, author_email)
                commits = RepositoryAnalysisService.remove_bot_contributions(
                    [commit],
                    lambda contribution: (
                        f"{contribution.author_name or ''} "
                        f"{contribution.author_email or ''}"
                    ),
                )

                if should_be_skipped:
                    self.assertEqual([], commits)
                    continue

                service = CentralityMeasuresService(
                    self._strategies,
                    commits,
                    RepositoryAnalysisService.get_commit_contributor_id,
                )

                results = service.analyze()

                self.assertEqual(
                    len(self._strategies),
                    len(results),
                    f"Expected commit to be analyzed: {author_name!r}, {author_email!r}",
                )
