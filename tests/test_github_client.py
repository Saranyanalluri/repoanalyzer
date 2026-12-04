"""
Unit tests for repoready.github_client.client.

All tests use unittest.mock.patch to intercept requests.Session.get —
no real HTTP calls are made.
"""

from __future__ import annotations

import base64
import json
import time
from unittest.mock import MagicMock, patch

import pytest

from repoready.github_client.client import (
    AuthError,
    GitHubClient,
    GitHubClientError,
    RateLimitError,
    RepoNotFoundError,
    parse_repo_url,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_response(status_code: int, body: dict | list | None = None) -> MagicMock:
    """Return a mock requests.Response-like object."""
    mock = MagicMock()
    mock.status_code = status_code
    mock.ok = 200 <= status_code < 300
    mock.content = b"body" if body is not None else b""
    mock.text = json.dumps(body) if body is not None else ""
    mock.json.return_value = body if body is not None else {}
    return mock


# The patch target — the method on the Session class that the client uses
_PATCH_TARGET = "requests.Session.get"


# ---------------------------------------------------------------------------
# parse_repo_url
# ---------------------------------------------------------------------------


class TestParseRepoUrl:
    def test_valid_url(self):
        owner, repo = parse_repo_url("https://github.com/octocat/Hello-World")
        assert owner == "octocat"
        assert repo == "Hello-World"

    def test_trailing_slash(self):
        owner, repo = parse_repo_url("https://github.com/octocat/Hello-World/")
        assert owner == "octocat"
        assert repo == "Hello-World"

    def test_git_suffix(self):
        owner, repo = parse_repo_url("https://github.com/octocat/Hello-World.git")
        assert owner == "octocat"
        assert repo == "Hello-World"

    def test_non_github_url_raises(self):
        with pytest.raises(ValueError, match="github.com"):
            parse_repo_url("https://gitlab.com/octocat/Hello-World")

    def test_missing_repo_raises(self):
        with pytest.raises(ValueError):
            parse_repo_url("https://github.com/octocat")

    def test_root_url_raises(self):
        with pytest.raises(ValueError):
            parse_repo_url("https://github.com/")


# ---------------------------------------------------------------------------
# Shared fixture data
# ---------------------------------------------------------------------------


REPO_METADATA = {
    "id": 1296269,
    "name": "Hello-World",
    "full_name": "octocat/Hello-World",
    "default_branch": "main",
    "size": 108,
}

TREE_RESPONSE = {
    "sha": "abc123",
    "tree": [
        {"path": "README.md", "type": "blob", "size": 512},
        {"path": "src", "type": "tree", "size": 0},
        {"path": "src/main.py", "type": "blob", "size": 1024},
    ],
}


# ---------------------------------------------------------------------------
# GitHubClient — get_repo_metadata
# ---------------------------------------------------------------------------


class TestGetRepoMetadata:
    def test_success(self):
        with patch(_PATCH_TARGET, return_value=_make_response(200, REPO_METADATA)):
            client = GitHubClient()
            result = client.get_repo_metadata("octocat", "Hello-World")
        assert result["name"] == "Hello-World"
        assert result["default_branch"] == "main"

    def test_404_raises_repo_not_found(self):
        with patch(
            _PATCH_TARGET,
            return_value=_make_response(404, {"message": "Not Found"}),
        ):
            client = GitHubClient()
            with pytest.raises(RepoNotFoundError):
                client.get_repo_metadata("octocat", "nonexistent")

    def test_401_raises_auth_error(self):
        with patch(
            _PATCH_TARGET,
            return_value=_make_response(401, {"message": "Requires authentication"}),
        ):
            client = GitHubClient()
            with pytest.raises(AuthError):
                client.get_repo_metadata("octocat", "Hello-World")

    def test_403_raises_rate_limit_error(self):
        with patch(
            _PATCH_TARGET,
            return_value=_make_response(
                403, {"message": "API rate limit exceeded for ..."}
            ),
        ):
            client = GitHubClient()
            with pytest.raises(RateLimitError):
                client.get_repo_metadata("octocat", "Hello-World")

    def test_other_error_raises_github_client_error(self):
        with patch(
            _PATCH_TARGET,
            return_value=_make_response(500, {"message": "Internal Server Error"}),
        ):
            client = GitHubClient()
            with pytest.raises(GitHubClientError):
                client.get_repo_metadata("octocat", "Hello-World")

    def test_token_sets_auth_header(self):
        with patch(_PATCH_TARGET, return_value=_make_response(200, REPO_METADATA)):
            client = GitHubClient(token="mytoken123")
            client.get_repo_metadata("octocat", "Hello-World")
        assert client._session.headers["Authorization"] == "token mytoken123"

    def test_no_token_no_auth_header(self):
        client = GitHubClient()
        assert "Authorization" not in client._session.headers


# ---------------------------------------------------------------------------
# GitHubClient — get_file_tree
# ---------------------------------------------------------------------------


class TestGetFileTree:
    def test_returns_tree_list(self):
        with patch(
            _PATCH_TARGET,
            side_effect=[
                _make_response(200, REPO_METADATA),
                _make_response(200, TREE_RESPONSE),
            ],
        ):
            client = GitHubClient()
            tree = client.get_file_tree("octocat", "Hello-World")
        assert len(tree) == 3
        assert tree[0]["path"] == "README.md"

    def test_uses_provided_branch(self):
        with patch(
            _PATCH_TARGET, return_value=_make_response(200, TREE_RESPONSE)
        ) as mock_get:
            client = GitHubClient()
            tree = client.get_file_tree("octocat", "Hello-World", branch="main")
        # Only one HTTP call — no metadata fetch needed
        assert mock_get.call_count == 1
        assert len(tree) == 3

    def test_empty_tree_returns_empty_list(self):
        with patch(
            _PATCH_TARGET,
            side_effect=[
                _make_response(200, REPO_METADATA),
                _make_response(200, {"sha": "abc", "tree": []}),
            ],
        ):
            client = GitHubClient()
            tree = client.get_file_tree("octocat", "Hello-World")
        assert tree == []


# ---------------------------------------------------------------------------
# GitHubClient — get_file_content
# ---------------------------------------------------------------------------


def _b64(text: str) -> str:
    return base64.b64encode(text.encode()).decode()


class TestGetFileContent:
    def test_returns_decoded_string(self):
        content = "# Hello World\n\nThis is a test README."
        with patch(
            _PATCH_TARGET,
            return_value=_make_response(
                200,
                {
                    "name": "README.md",
                    "path": "README.md",
                    "encoding": "base64",
                    "size": len(content),
                    "content": _b64(content),
                },
            ),
        ):
            client = GitHubClient()
            result = client.get_file_content("octocat", "Hello-World", "README.md")
        assert result == content

    def test_returns_none_for_binary_file(self):
        with patch(
            _PATCH_TARGET,
            return_value=_make_response(
                200,
                {
                    "name": "image.png",
                    "path": "image.png",
                    "encoding": "none",
                    "size": 2048,
                    "content": "",
                },
            ),
        ):
            client = GitHubClient()
            result = client.get_file_content("octocat", "Hello-World", "image.png")
        assert result is None

    def test_returns_none_for_oversized_file(self):
        with patch(
            _PATCH_TARGET,
            return_value=_make_response(
                200,
                {
                    "name": "big.txt",
                    "path": "big.txt",
                    "encoding": "base64",
                    "size": 2_000_000,  # > 1 MB
                    "content": _b64("x" * 100),
                },
            ),
        ):
            client = GitHubClient()
            result = client.get_file_content("octocat", "Hello-World", "big.txt")
        assert result is None

    def test_404_raises_repo_not_found(self):
        with patch(
            _PATCH_TARGET,
            return_value=_make_response(404, {"message": "Not Found"}),
        ):
            client = GitHubClient()
            with pytest.raises(RepoNotFoundError):
                client.get_file_content("octocat", "Hello-World", "missing.txt")


# ---------------------------------------------------------------------------
# GitHubClient — get_rate_limit_status
# ---------------------------------------------------------------------------


class TestGetRateLimitStatus:
    def test_returns_correct_shape(self):
        reset_ts = int(time.time()) + 3600
        with patch(
            _PATCH_TARGET,
            return_value=_make_response(
                200,
                {
                    "resources": {
                        "core": {
                            "limit": 5000,
                            "remaining": 4800,
                            "reset": reset_ts,
                        }
                    }
                },
            ),
        ):
            client = GitHubClient()
            status = client.get_rate_limit_status()

        assert status["limit"] == 5000
        assert status["remaining"] == 4800
        assert status["reset_timestamp"] == reset_ts
        assert isinstance(status["reset_human"], str)
        assert len(status["reset_human"]) > 0
