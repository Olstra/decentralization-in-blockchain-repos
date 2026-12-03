from collections import Counter

import pytest

from analysis.decentrality_analysis.strategies.exceptions import CalculationError
from src.analysis.decentrality_analysis.strategies.satoshi_index_strategy import (
    SatoshiIndexStrategy,
)


@pytest.mark.parametrize(
    ("commit_counts", "expected"),
    [
        pytest.param([100], 1, id="single-contributor"),
        pytest.param([52, 48], 1, id="single-contributor-exceeds-51-percent"),
        pytest.param([51, 49], 2, id="exactly-51-percent-does-not-exceed"),
        pytest.param([50, 50], 2, id="two-equal-contributors"),
        pytest.param([50, 25, 25], 2, id="two-contributors-cross-threshold"),
        pytest.param([25, 25, 25, 25], 3, id="equal-four-way-distribution"),
        pytest.param([10] * 10, 6, id="equal-ten-way-distribution"),
        pytest.param([0, 100], 1, id="zero-count-is-not-a-contributor"),
    ],
)
def test_nakamoto_index_for_commit_distributions(
        commit_counts: list[int],
        expected: int,
) -> None:
    commits_per_author = Counter(
        {str(index): count for index, count in enumerate(commit_counts)}
    )

    result = SatoshiIndexStrategy()._calculate(commits_per_author)

    assert result.result == expected


@pytest.mark.parametrize(
    "commit_counts",
    [
        pytest.param([], id="no-authors"),
        pytest.param([0, 0], id="no-commits"),
    ],
)
def test_nakamoto_index_rejects_empty_distributions(
        commit_counts: list[int],
) -> None:
    commits_per_author = Counter(
        {str(index): count for index, count in enumerate(commit_counts)}
    )

    with pytest.raises(CalculationError, match="greater than zero"):
        SatoshiIndexStrategy()._calculate(commits_per_author)


def test_nakamoto_index_rejects_negative_commit_counts() -> None:
    with pytest.raises(CalculationError, match="cannot be negative"):
        SatoshiIndexStrategy()._calculate(Counter({"author": -1}))
