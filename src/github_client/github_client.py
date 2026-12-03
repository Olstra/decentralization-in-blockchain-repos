import os

from dotenv import load_dotenv
from githubkit import GitHub

from github_client.issue_client import IssueClient
from src.github_client.commits_client import CommitClient
from src.github_client.pull_request_client import PullRequestClient
from src.github_client.repo_client import RepoClient
from src.shared.paths import ENV_FILE


class GitHubClient:
    def __init__(self) -> None:
        token = self.get_token_from_env()
        github = GitHub(token)
        self.commits = CommitClient(github)
        self.repos = RepoClient(github)
        self.pull_requests = PullRequestClient(github, token)
        self.issues = IssueClient(github)

    @classmethod
    def get_token_from_env(cls) -> str:
        load_dotenv(ENV_FILE, override=True)

        if not (token := os.getenv("GITHUB_TOKEN")):
            raise ValueError("GITHUB_TOKEN environment variable not set.")

        return token
