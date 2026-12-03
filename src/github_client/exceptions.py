class GitHubClientError(Exception):
    """Base error for GitHub API integration failures."""


class GitHubNotFound(GitHubClientError):
    pass


class GitHubRateLimited(GitHubClientError):
    pass


class GitHubForbidden(GitHubClientError):
    pass


class GitHubUnavailable(GitHubClientError):
    pass


class GitHubRequestFailed(GitHubClientError):
    pass


class GitHubResponseValidationFailed(GitHubClientError):
    pass


class GitHubResourceConflict(GitHubRequestFailed):
    pass
