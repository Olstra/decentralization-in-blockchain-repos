import time
from collections.abc import Callable
from logging import getLogger
from typing import Any, TypeVar
from urllib.parse import parse_qs, urlparse

from githubkit.exception import RequestError, RequestFailed

from src.github_client.exceptions import (
    GitHubForbidden,
    GitHubNotFound,
    GitHubRateLimited,
    GitHubRequestFailed,
    GitHubResourceConflict,
    GitHubUnavailable,
)

T = TypeVar("T")
_MAX_RETRIES = 5
_logger = getLogger(__name__)


class BaseClient:
    def _count_paginated_entities(
        self,
        operation: Callable[..., Any],
        owner: str,
        repo_name: str,
        params: dict | None = None,
    ) -> int:
        request_params = (params or {}) | {"per_page": 1}
        response = self._request(operation, owner, repo_name, **request_params)
        last_link = response.raw_response.links.get("last")

        if last_link:
            query = parse_qs(urlparse(last_link["url"]).query)
            return int(query["page"][0])

        return len(response.parsed_data)

    def _request(
        self,
        operation: Callable[..., T],
        *args: Any,
        **kwargs: Any,
    ) -> T:
        for attempt in range(_MAX_RETRIES + 1):
            try:
                return operation(*args, **kwargs)

            except RequestError as exc:
                if isinstance(exc, RequestFailed):
                    response = getattr(exc, "response", None)
                    status = getattr(response, "status_code", None)

                    if status == 409:
                        raise GitHubResourceConflict("GitHub request conflict") from exc
                    if status == 404:
                        raise GitHubNotFound("GitHub resource not found") from exc

                    if attempt < _MAX_RETRIES:
                        _logger.warning(
                            "GitHub request failed with status %s; retrying in %s seconds "
                            "(attempt %s/%s).",
                            status,
                            self._retry_delay(exc),
                            attempt + 1,
                            _MAX_RETRIES,
                        )
                        time.sleep(self._retry_delay(exc))
                        continue

                    if status == 403:
                        raise GitHubForbidden("GitHub request forbidden") from exc
                    if status == 429:
                        raise GitHubRateLimited("GitHub rate limit exceeded") from exc
                    if status is None or status >= 500:
                        raise GitHubUnavailable("GitHub service unavailable") from exc

                    raise GitHubRequestFailed(
                        f"GitHub request failed with status {status}"
                    ) from exc

                if attempt < _MAX_RETRIES:
                    delay = self._retry_delay(exc)
                    _logger.warning(
                        "GitHub request failed; retrying in %s seconds "
                        "(attempt %s/%s, status=%s).",
                        delay,
                        attempt + 1,
                        _MAX_RETRIES,
                        getattr(getattr(exc, "response", None), "status_code", None),
                    )
                    time.sleep(delay)
                    continue

                raise GitHubUnavailable(
                    "GitHub connection failed after retries"
                ) from exc

        raise RuntimeError("GitHub request retry loop exited unexpectedly")

    @staticmethod
    def _retry_delay(exc) -> int:
        response = getattr(exc, "response", None)
        headers = getattr(response, "headers", {}) or {}

        retry_after = headers.get("Retry-After")
        if retry_after:
            try:
                return max(int(float(retry_after)), 1)
            except ValueError:
                pass

        reset = headers.get("X-RateLimit-Reset")
        if reset:
            try:
                return max(int(reset) - int(time.time()) + 5, 1)
            except ValueError:
                pass

        return 1
