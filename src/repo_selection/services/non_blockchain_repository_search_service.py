from src.data_collection.repo.repo import Repo
from src.github_client.github_client import GitHubClient
from src.repo_selection.models.repository_search_criteria import (
    RepositorySearchCriteria,
)

BLOCKCHAIN_TERMS = (
    "blockchain",
    "cryptocurrency",
    "crypto",
    "ethereum",
    "bitcoin",
    "defi",
    "web3",
    "smart contract",
)


class NonBlockchainRepositorySearchService:
    def __init__(self, github: GitHubClient) -> None:
        self.github = github

    def search(self, criteria: RepositorySearchCriteria) -> list[Repo]:
        repositories = self.github.repos.search(
            criteria.to_github_query(),
            per_page=criteria.per_page,
        )
        excluded_urls = {
            self._normalize_github_repository_url(url) for url in criteria.excluded_urls
        }
        return [
            repo
            for repo in repositories
            if self._normalize_github_repository_url(repo.api_url) not in excluded_urls
            and not self._mentions_blockchain(repo)
        ]

    @staticmethod
    def normalize_repository_url(url: str) -> str:
        return NonBlockchainRepositorySearchService._normalize_github_repository_url(
            url
        )

    @staticmethod
    def _normalize_github_repository_url(url: str) -> str:
        return (
            url.replace("https://api.github.com/repos/", "https://github.com/")
            .rstrip("/")
            .casefold()
        )

    def _mentions_blockchain(self, repo: Repo) -> bool:
        searchable_text = f"{repo.name} {repo.description or ''}".casefold()
        return any(term in searchable_text for term in BLOCKCHAIN_TERMS)
