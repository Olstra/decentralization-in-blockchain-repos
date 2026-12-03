from dataclasses import dataclass


@dataclass
class RepositorySearchCriteria:
    language: str
    minimum_stars: int
    maximum_stars: int
    minimum_created_at: str
    maximum_created_at: str
    excluded_urls: list[str]
    per_page: int = 100

    def to_github_query(self) -> str:
        return " ".join(
            (
                f"language:{self.language}",
                f"stars:{self.minimum_stars}..{self.maximum_stars}",
                f"created:{self.minimum_created_at}..{self.maximum_created_at}",
            )
        )
