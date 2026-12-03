from dataclasses import dataclass
from datetime import datetime

from src.analysis.decentrality_analysis.repository_analysis_service import (
    RepositoryAnalysisService,
)
from src.analysis.issue_resolution_time.issue_resolution_time_analysis_service import (
    IssueResolutionTimeAnalysisService,
)
from src.data_collection.commit.services.commit_collection_service import (
    CommitCollectionService,
)
from src.data_collection.issue.issue_collection_service import IssueCollectionService
from src.data_collection.pull_request.services.pull_request_collection_service import (
    PullRequestCollectionService,
)
from src.github_client.github_client import GitHubClient
from src.persistance.database import Database
from src.repo_selection.load_blockchain_repos_from_csv import (
    load_blockchain_repos_from_csv,
)
from src.repo_selection.services.msr_repository_service import MsrRepositoryService
from src.repo_selection.services.repository_selection_service import (
    RepositorySelectionService,
)
from src.shared.logger import setup_logging
from src.shared.paths import LOGS_DIR
from src.visualizations.visualization_service import VisualizationService


@dataclass
class PipelineJobs:
    load_blockchain_repos: bool = False
    update_repos: bool = False
    select_control_repos: bool = False
    collect_commits: bool = False
    collect_pull_requests: bool = False
    collect_reviewers: bool = False
    collect_issues: bool = False
    analyze_repos: bool = False
    create_visualizations: bool = False


def main(steps: PipelineJobs) -> None:
    database = Database()
    github = GitHubClient()

    with database.session() as session:
        if steps.load_blockchain_repos:
            # TODO: refactor pipeline
            #  select_up_to_date_msr_compliant_blockchain_repos()
            # just load csv into db table repos_das_et_al
            load_blockchain_repos_from_csv(session)
            # repos = select all repos from repos_das_et_al
            # repo_service.collect(repos, session)
            # then select only msr compliant ones to write to repos table

        if steps.select_control_repos:
            blockchain_repos = database.repo.get_blockchain_repos(session)
            msr_repositories = MsrRepositoryService().get_msr_repositories(
                blockchain_repos
            )
            RepositorySelectionService(github, database).collect(msr_repositories)

        repos = database.repo.get_all_repos(session)

        if steps.collect_commits:
            CommitCollectionService(database, github).collect(repos)

        pull_request_service = PullRequestCollectionService(database, github)
        if steps.collect_pull_requests:
            pull_request_service.collect(repos)
        if steps.collect_reviewers:
            pull_request_service.collect_reviewers(repos)

        if steps.collect_issues:
            IssueCollectionService(database, github).collect(repos)

        if steps.analyze_repos:
            RepositoryAnalysisService(database).analyze_repositories(repos)
            IssueResolutionTimeAnalysisService(database).analyze_repositories(repos)

        if steps.create_visualizations:
            VisualizationService().create_visualizations(session)


if __name__ == "__main__":
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    setup_logging(timestamp, LOGS_DIR)

    jobs_to_run = PipelineJobs()
    jobs_to_run.create_visualizations = True

    main(jobs_to_run)
