from src.analysis.decentrality_analysis.commits_analyzer import CommitsAnalyzer
from src.analysis.decentrality_analysis.pull_requests_analyzer import (
    PullRequestsAnalyzer,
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
from src.data_collection.repo.repo import Repo
from src.persistance.database import Database


class RepositoryAnalysisService:
    strategies: list[CalculationStrategy] = [
        GiniIndexStrategy(),
        SatoshiIndexStrategy(),
    ]

    def __init__(self, database: Database) -> None:
        self.database = database
        self.commits_analyzer = CommitsAnalyzer(self.strategies)
        self.pull_requests_analyzer = PullRequestsAnalyzer(self.strategies)

    def analyze_repositories(self, repos: list[Repo]) -> None:
        for repo in repos:
            with self.database.session() as session:
                commits = self.database.commit.get_commits_for_repo(session, repo.id)
                commit_analysis = self.commits_analyzer.analyze(repo, commits)

                if commit_analysis is not None:
                    self.database.analysis_results.save_results(
                        session,
                        commit_analysis,
                    )

                # pull_requests = self.database.pull_request.get_pull_requests_for_repo(
                #     session, repo.id
                # )
                # pull_request_analysis = self.pull_requests_analyzer.analyze(
                #     repo, pull_requests
                # )
                #
                # if pull_request_analysis is not None:
                #     self.database.analysis_results.save_results(
                #         session,
                #         pull_request_analysis,
                #     )
