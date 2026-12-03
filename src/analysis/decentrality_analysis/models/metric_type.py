from enum import Enum


class MetricType(str, Enum):
    SATOSHI_INDEX = "satoshi_index"
    GINI_INDEX = "gini_index"

    def __str__(self) -> str:
        return self.value

    def __repr__(self) -> str:
        return repr(self.value)
