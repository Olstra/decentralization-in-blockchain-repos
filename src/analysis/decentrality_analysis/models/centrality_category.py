from enum import Enum


class CentralityCategory(str, Enum):
    REF_CLIENT_DEV = "Reference client development concentration"
    IMPROVEMENT_PROTOCOL = "Improvement protocol layer"

    def __str__(self) -> str:
        return self.value

    def __repr__(self) -> str:
        return repr(self.value)
