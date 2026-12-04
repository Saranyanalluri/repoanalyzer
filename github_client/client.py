"""
GitHub REST API client for RepoReady.

Provides a thin wrapper around the GitHub v3 REST API with custom exception
types for common error conditions and a helper for parsing GitHub repository URLs.
"""

from __future__ import annotations

import base64
from datetime import datetime
from urllib.parse import urlparse

import requests

# ---------------------------------------------------------------------------
# Custom exceptions
# ---------------------------------------------------------------------------


class GitHubClientError(Exception):
    """Base exception for all GitHub client errors."""


class RepoNotFoundError(GitHubClientError):
    """Raised when the requested repository returns a 404 response."""


class RateLimitError(GitHubClientError):
    """Raised when GitHub returns a 403 response indicating rate limit exhaustion."""


class AuthError(GitHubClientError):
    """Raised when GitHub returns a 401 Unauthorized response."""


# ---------------------------------------------------------------------------
# Module-level helper
# ---------------------------------------------------------------------------

_GITHUB_HOST = "github.com"
_API_BASE = "https://api.github.com"


def parse_repo_url(url: str) -> tuple[str, str]:
    """Parse a GitHub repository URL and return ``(owner, repo)``.

    Accepted formats:
    - ``https://github.com/owner/repo``
    - ``https://github.com/owner/repo/``
    - ``https://github.com/owner/repo.git``

    Parameters
    ----------
    url:
        A GitHub repository URL string.

    Returns
    -------
    tuple[str, str]
        A ``(owner, repo)`` pair.

    Raises
    ------
    ValueError
        If *url* is empty, is not a URL, is not a GitHub URL, or the path
        does not contain both an owner and a repository name.
    """
    if not url or not url.strip():
        raise ValueError(
            "URL must not be empty. "
            "Please enter a URL like https://github.com/owner/repo"
        )

    parsed = urlparse(url)

    # urlparse does not raise for non-URLs — detect them by checking for a scheme
    # and a recognisable host.
    if not parsed.scheme or not parsed.netloc:
        raise ValueError(
            f"Could not parse as a URL: {url!r}. "
            "Please enter a full URL like https://github.com/owner/repo"
        )

    if parsed.hostname != _GITHUB_HOST:
        raise ValueError(
            f"URL must point to github.com, got: {parsed.hostname!r}. "
            "Please enter a URL like https://github.com/owner/repo"
        )

    # Strip leading slash and trailing slash, then split into parts
    path_parts = [p for p in parsed.path.strip("/").split("/") if p]

    if len(path_parts) < 2:
        raise ValueError(
            "GitHub URL must contain both an owner and a repository name. "
            f"Got path: {parsed.path!r}. "
            "Example: https://github.com/owner/repo"
        )

    owner = path_parts[0]
    repo = path_parts[1]

    # Strip .git suffix if present
    if repo.endswith(".git"):
        repo = repo[:-4]

    if not owner or not repo:
        raise ValueError(
            f"Could not extract owner and repo from URL: {url!r}"
        )

    return owner, repo


# ---------------------------------------------------------------------------
# GitHub API client
# ---------------------------------------------------------------------------


class GitHubClient:
    """Thin wrapper around the GitHub v3 REST API.

    Parameters
    ----------
    token:
        Optional GitHub personal access token. When provided, it is sent as
        an ``Authorization: token <token>`` header on every request, raising
        the authenticated rate limit from 60 to 5 000 requests per hour.
    """

    def __init__(self, token: str | None = None) -> None:
        """Initialise the client, optionally with an authentication token."""
        self._session = requests.Session()
        self._session.headers.update({"Accept": "application/vnd.github.v3+json"})
        if token:
            self._session.headers.update({"Authorization": f"token {token}"})

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _get(self, url: str, params: dict | None = None) -> dict | list:
        """Perform a GET request and return the parsed JSON body.

        Parameters
        ----------
        url:
            Fully qualified API URL.
        params:
            Optional query-string parameters.

        Raises
        ------
        AuthError
            On HTTP 401.
        RateLimitError
            On HTTP 403 when GitHub indicates rate limit exhaustion.
        RepoNotFoundError
            On HTTP 404.
        GitHubClientError
            On any other non-2xx response.
        """
        response = self._session.get(url, params=params)

        if response.status_code == 401:
            raise AuthError("GitHub returned 401 Unauthorized. Check your token.")

        if response.status_code == 403:
            body = response.json() if response.content else {}
            message = body.get("message", "")
            raise RateLimitError(
                f"GitHub returned 403 Forbidden. Rate limit likely exceeded. "
                f"GitHub message: {message!r}"
            )

        if response.status_code == 404:
            raise RepoNotFoundError(
                f"Repository not found (404). URL: {url}"
            )

        if not response.ok:
            raise GitHubClientError(
                f"GitHub API error {response.status_code}: {response.text[:200]}"
            )

        return response.json()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get_repo_metadata(self, owner: str, repo: str) -> dict:
        """Fetch repository metadata from the GitHub API.

        Parameters
        ----------
        owner:
            GitHub account or organisation name.
        repo:
            Repository name.

        Returns
        -------
        dict
            Full repository object as returned by the GitHub API.
        """
        url = f"{_API_BASE}/repos/{owner}/{repo}"
        return self._get(url)

    def get_file_tree(
        self, owner: str, repo: str, branch: str | None = None
    ) -> list[dict]:
        """Return the flat recursive file tree for a repository.

        When *branch* is ``None`` the default branch is determined by calling
        :meth:`get_repo_metadata` first.

        Parameters
        ----------
        owner:
            GitHub account or organisation name.
        repo:
            Repository name.
        branch:
            Branch name or SHA to use as the tree root. When omitted the
            repository's default branch is used.

        Returns
        -------
        list[dict]
            The ``tree`` list from the GitHub trees API response. Each element
            contains at minimum ``path``, ``type`` (``"blob"`` or ``"tree"``),
            and ``size`` fields.
        """
        if branch is None:
            metadata = self.get_repo_metadata(owner, repo)
            branch = metadata["default_branch"]

        url = f"{_API_BASE}/repos/{owner}/{repo}/git/trees/{branch}"
        data = self._get(url, params={"recursive": "1"})
        return data.get("tree", [])

    def get_file_content(self, owner: str, repo: str, path: str) -> str | None:
        """Fetch and decode the text content of a file.

        Files larger than 1 MB or with non-base64 encoding (binary files) are
        not decoded and ``None`` is returned instead.

        Parameters
        ----------
        owner:
            GitHub account or organisation name.
        repo:
            Repository name.
        path:
            Path to the file within the repository (e.g. ``"README.md"``).

        Returns
        -------
        str or None
            Decoded UTF-8 text content, or ``None`` for binary or oversized files.
        """
        url = f"{_API_BASE}/repos/{owner}/{repo}/contents/{path}"
        data = self._get(url)

        # Files > 1 MB are served without inline content
        if data.get("size", 0) > 1_048_576:
            return None

        # Binary files are reported with encoding != "base64"
        if data.get("encoding") != "base64":
            return None

        raw_content = data.get("content", "")
        # GitHub includes newlines in the base64 blob — strip them first
        decoded_bytes = base64.b64decode(raw_content.replace("\n", ""))
        return decoded_bytes.decode("utf-8", errors="replace")

    def get_rate_limit_status(self) -> dict:
        """Return current rate limit information for the authenticated user.

        Returns
        -------
        dict
            A dict with keys:

            - ``remaining`` (int): requests remaining in the current window.
            - ``limit`` (int): total requests allowed per window.
            - ``reset_timestamp`` (int): Unix timestamp when the window resets.
            - ``reset_human`` (str): human-readable local time of the reset.
        """
        url = f"{_API_BASE}/rate_limit"
        data = self._get(url)
        core = data["resources"]["core"]
        reset_ts = core["reset"]
        reset_human = datetime.fromtimestamp(reset_ts).strftime("%Y-%m-%d %H:%M:%S")
        return {
            "remaining": core["remaining"],
            "limit": core["limit"],
            "reset_timestamp": reset_ts,
            "reset_human": reset_human,
        }
