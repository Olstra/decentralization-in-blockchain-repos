from dataclasses import dataclass


@dataclass
class MsrCriteria:
    minimum_commit_count: int = 1000
    minimum_star_count: int = 10
    minimum_pull_request_count: int = 20
    minimum_repository_age_months: int = 12
