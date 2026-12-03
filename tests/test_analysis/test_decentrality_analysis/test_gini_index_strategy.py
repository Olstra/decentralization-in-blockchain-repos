from collections import Counter

import pytest

from analysis.decentrality_analysis.strategies.exceptions import CalculationError
from src.analysis.decentrality_analysis.strategies.gini_index_strategy import (
    GiniIndexStrategy,
)


@pytest.mark.parametrize(
    ("commit_counts", "expected"),
    [
        pytest.param([7], 0.0, id="one-contributor"),
        pytest.param([10, 10, 10], 0.0, id="equal-distribution"),
        pytest.param([1, 2, 3], 2 / 9, id="unequal-distribution"),
        pytest.param([0, 1], 0.5, id="one-zero-count"),
        pytest.param([0, 0, 0, 1], 0.75, id="maximum-for-four-authors"),
    ],
)
def test_gini_index_for_commit_distributions(
    commit_counts: list[int],
    expected: float,
) -> None:
    commits_per_author = Counter(
        {str(index): count for index, count in enumerate(commit_counts)}
    )

    result = GiniIndexStrategy._calculate_gini_index(commits_per_author)

    assert result == pytest.approx(expected)


@pytest.mark.parametrize(
    "commit_counts",
    [
        pytest.param([], id="no-authors"),
        pytest.param([0, 0], id="no-commits"),
    ],
)
def test_gini_index_rejects_empty_distributions(commit_counts: list[int]) -> None:
    commits_per_author = Counter(
        {str(index): count for index, count in enumerate(commit_counts)}
    )

    with pytest.raises(CalculationError, match="no contributions"):
        GiniIndexStrategy._calculate_gini_index(commits_per_author)


def test_gini_index_rejects_negative_commit_counts() -> None:
    with pytest.raises(CalculationError, match="cannot be negative"):
        GiniIndexStrategy._calculate_gini_index(Counter({"author": -1}))
