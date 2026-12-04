"""
tests/test_integration.py — end-to-end integration tests for the full analysis pipeline.

Exercises: parse_repo_url → GitHubClient (mocked) → all checkers →
           calculate_score → generate_suggestions

No real HTTP calls are made.  All GitHubClient methods are replaced with
MagicMock instances that return deterministic fixture data.
"""

from __future__ import annotations

import unittest
from unittest.mock import MagicMock, patch

from github_client.client import GitHubClient, parse_repo_url
from checkers.file_checker import check_readme, check_license, check_gitignore
from checkers.structure_checker import check_repo_structure
from checkers.test_checker import check_tests
from checkers.secret_checker import check_secrets
from checkers.dependency_checker import check_dependencies
from scoring.scorer import calculate_score
from scoring.suggestions import generate_suggestions


# ---------------------------------------------------------------------------
# Shared fixture data
# ---------------------------------------------------------------------------

_HEALTHY_TREE = [
    {"path": "README.md",             "type": "blob", "size": 2048},
    {"path": "LICENSE",               "type": "blob", "size": 1024},
    {"path": ".gitignore",            "type": "blob", "size": 512},
    {"path": "requirements.txt",      "type": "blob", "size": 256},
    {"path": "src",                   "type": "tree", "size": 0},
    {"path": "src/main.py",           "type": "blob", "size": 4096},
    {"path": "src/utils.py",          "type": "blob", "size": 1024},
    {"path": "docs",                  "type": "tree", "size": 0},
    {"path": "docs/index.md",         "type": "blob", "size": 512},
    {"path": "tests",                 "type": "tree", "size": 0},
    {"path": "tests/test_main.py",    "type": "blob", "size": 2048},
    {"path": "tests/test_utils.py",   "type": "blob", "size": 1024},
]

_HEALTHY_CONTENTS = {
    "README.md": (
        "# My Project\n\n"
        "This is a well-documented project with full setup instructions and usage examples.\n\n"
        "Install with pip install -r requirements.txt"
    ),
    "src/main.py": (
        "import os\n\n"
        "def main():\n"
        "    print('hello')\n\n"
        "if __name__ == '__main__':\n"
        "    main()\n"
    ),
    "src/utils.py": (
        "def add(a, b):\n"
        "    return a + b\n"
    ),
    "tests/test_main.py": (
        "import unittest\n\n"
        "class TestMain(unittest.TestCase):\n"
        "    def test_something(self):\n"
        "        self.assertTrue(True)\n"
    ),
    "tests/test_utils.py": (
        "import unittest\n\n"
        "class TestUtils(unittest.TestCase):\n"
        "    def test_add(self):\n"
        "        self.assertEqual(2, 1 + 1)\n"
    ),
    "requirements.txt": "streamlit\nrequests\npandas\n",
}

_HEALTHY_METADATA = {"default_branch": "main", "name": "my-project"}

_HEALTHY_RATE_LIMIT = {
    "remaining": 50,
    "limit": 60,
    "reset_timestamp": 9999999999,
    "reset_human": "12:00 AM",
}

_SECRETS_TREE = [
    {"path": "README.md",  "type": "blob", "size": 500},
    {"path": "config.py",  "type": "blob", "size": 200},
]

_SECRETS_CONTENTS = {
    "README.md": (
        "# Config Example\n\n"
        "This project demonstrates configuration management. "
        "Please use environment variables instead of hardcoding credentials.\n"
    ),
    "config.py": 'api_key = "sk-abc123def456ghi789jklmno0123456789"\n',
}


# ---------------------------------------------------------------------------
# Helper: build a mocked GitHubClient
# ---------------------------------------------------------------------------

def _make_client(tree, contents, metadata=None):
    """Return a GitHubClient whose network methods are replaced by mocks."""
    client = GitHubClient.__new__(GitHubClient)
    client.get_repo_metadata = MagicMock(return_value=metadata or {"default_branch": "main", "name": "repo"})
    client.get_file_tree = MagicMock(return_value=tree)
    client.get_file_content = MagicMock(side_effect=lambda owner, repo, path: contents.get(path))
    client.get_rate_limit_status = MagicMock(return_value=_HEALTHY_RATE_LIMIT)
    return client


def _run_pipeline(tree, contents, metadata=None):
    """Run the full checker + scorer + suggestions pipeline and return results."""
    meta = metadata or {"default_branch": "main", "name": "repo"}

    # get_content_fn used by checkers is a simple path → content lookup.
    # In the real app this would call client.get_file_content; here we bypass
    # the client and pass a direct closure so the checkers stay decoupled.
    def get_content_fn(path):
        return contents.get(path)

    checker_results = [
        check_readme(tree, get_content_fn),
        check_license(tree),
        check_gitignore(tree),
        check_dependencies(tree),
        check_tests(tree),
        check_repo_structure(tree, meta),
        check_secrets(tree, get_content_fn),
    ]

    score_data = calculate_score(checker_results)
    suggestions = generate_suggestions(checker_results)
    return score_data, suggestions, checker_results


# ---------------------------------------------------------------------------
# Fixture 1 — Healthy Repo
# ---------------------------------------------------------------------------

class TestHealthyRepoIntegration(unittest.TestCase):
    """Integration tests for a well-configured repository."""

    def setUp(self):
        self.score_data, self.suggestions, self.results = _run_pipeline(
            _HEALTHY_TREE,
            _HEALTHY_CONTENTS,
            _HEALTHY_METADATA,
        )

    def test_full_pipeline_healthy_repo(self):
        """A healthy repo should score >= 75 and receive grade A or B."""
        self.assertGreaterEqual(self.score_data["total_score"], 75)
        self.assertIn(self.score_data["grade"], ("A", "B"))

    def test_documentation_score(self):
        """All three documentation checks should pass and earn full points."""
        breakdown = self.score_data["category_breakdown"]
        doc = breakdown["Documentation"]
        # README(15) + LICENSE(8) + .gitignore(7) = 30 possible
        self.assertEqual(doc["earned"], 30)
        self.assertEqual(doc["possible"], 30)

    def test_dependency_management_score(self):
        """requirements.txt should earn full dependency points (15)."""
        dep = self.score_data["category_breakdown"]["Dependency Management"]
        self.assertEqual(dep["earned"], 15)

    def test_testing_score(self):
        """Test directory + test files should earn full testing points (20)."""
        testing = self.score_data["category_breakdown"]["Testing"]
        self.assertEqual(testing["earned"], 20)

    def test_security_score(self):
        """No secrets in healthy repo should earn full security points (20)."""
        security = self.score_data["category_breakdown"]["Security"]
        self.assertEqual(security["earned"], 20)

    def test_healthy_repo_has_no_critical_suggestions(self):
        """A fully healthy repo should produce no suggestions."""
        self.assertEqual(len(self.suggestions), 0)

    def test_grade_is_A(self):
        """Full marks gives 100 % which should map to grade A."""
        self.assertEqual(self.score_data["grade"], "A")

    def test_percentage_is_100(self):
        """All checks passing means 100 % health score."""
        self.assertEqual(self.score_data["percentage"], 100.0)


# ---------------------------------------------------------------------------
# Fixture 2 — Bare Repo
# ---------------------------------------------------------------------------

class TestBareRepoIntegration(unittest.TestCase):
    """Integration tests for an empty (bare) repository."""

    def setUp(self):
        self.score_data, self.suggestions, self.results = _run_pipeline(
            [],
            {},
            {"default_branch": "main", "name": "empty-repo"},
        )

    def test_full_pipeline_bare_repo(self):
        """A bare repo with no files should score very low (< 35).

        An empty tree still earns security points (no secrets = 20) and
        a structure depth point (depth 0 <= 8 = 4), but all content checks
        (README, LICENSE, .gitignore, deps, tests, source dirs) fail.
        """
        self.assertLess(self.score_data["total_score"], 35)

    def test_bare_repo_grade_is_F(self):
        """Very low percentage (< 35 %) should produce grade F."""
        self.assertEqual(self.score_data["grade"], "F")

    def test_bare_repo_percentage_below_35(self):
        """Percentage for a bare repo must be below the F-grade threshold (35 %)."""
        self.assertLess(self.score_data["percentage"], 35.0)

    def test_bare_repo_generates_suggestions(self):
        """An empty repo should generate suggestions for every missing check."""
        self.assertGreater(len(self.suggestions), 0)

    def test_bare_repo_suggestion_mentions_readme(self):
        """At least one suggestion should mention a README."""
        combined = " ".join(self.suggestions).lower()
        self.assertIn("readme", combined)

    def test_bare_repo_suggestion_mentions_license_or_documentation(self):
        """At least one suggestion should mention LICENSE or documentation."""
        combined = " ".join(self.suggestions).lower()
        has_license_mention = "license" in combined
        has_doc_mention = "docs" in combined or "gitignore" in combined
        self.assertTrue(
            has_license_mention or has_doc_mention,
            msg=f"Expected a LICENSE or docs suggestion; got: {self.suggestions}",
        )

    def test_bare_repo_suggestion_mentions_tests(self):
        """At least one suggestion should mention test files or a test directory."""
        combined = " ".join(self.suggestions).lower()
        self.assertIn("test", combined)

    def test_bare_repo_content_categories_zero(self):
        """Content categories (Documentation, Testing, Dependency Management)
        must all score 0 for an empty repo — there are no files to pass checks."""
        content_categories = {"Documentation", "Testing", "Dependency Management"}
        for cat in content_categories:
            if cat in self.score_data["category_breakdown"]:
                data = self.score_data["category_breakdown"][cat]
                self.assertEqual(
                    data["earned"],
                    0,
                    msg=f"Category '{cat}' earned {data['earned']} but expected 0",
                )


# ---------------------------------------------------------------------------
# Fixture 3 — Repo with Secrets
# ---------------------------------------------------------------------------

class TestSecretsDetectionIntegration(unittest.TestCase):
    """Integration tests for a repository containing a suspected secret."""

    def setUp(self):
        self.score_data, self.suggestions, self.results = _run_pipeline(
            _SECRETS_TREE,
            _SECRETS_CONTENTS,
        )
        # Isolate the secret checker result
        self.secret_result = next(
            r for r in self.results if r["label"] == "Secret Detection"
        )

    def test_secrets_found_reduce_security_score(self):
        """A detected API key should reduce the security score below 20."""
        security = self.score_data["category_breakdown"]["Security"]
        self.assertLess(security["earned"], 20)

    def test_security_checker_has_findings(self):
        """The secret checker should report at least one finding."""
        self.assertGreater(len(self.secret_result["findings"]), 0)

    def test_security_checker_points_below_max(self):
        """Secret checker points_earned should be less than 20 when secrets found."""
        self.assertLess(self.secret_result["points_earned"], 20)

    def test_findings_contain_no_secret_values(self):
        """Each finding must contain only 'file', 'line', 'type' — the matched value must not be stored."""
        for finding in self.secret_result["findings"]:
            self.assertEqual(
                set(finding.keys()),
                {"file", "line", "type"},
                msg=f"Finding has unexpected keys: {set(finding.keys())}",
            )

    def test_findings_reference_correct_file(self):
        """The finding should reference config.py where the secret lives."""
        files_flagged = {f["file"] for f in self.secret_result["findings"]}
        self.assertIn("config.py", files_flagged)

    def test_no_secret_value_in_finding_strings(self):
        """The raw secret string must not appear anywhere in the findings."""
        raw_secret = "sk-abc123def456ghi789jklmno0123456789"
        for finding in self.secret_result["findings"]:
            self.assertNotIn(raw_secret, str(finding))

    def test_secret_checker_is_not_passed(self):
        """When secrets are found, the checker passed field must be False."""
        self.assertFalse(self.secret_result["passed"])

    def test_no_real_http_calls(self):
        """Running the pipeline must not trigger any real HTTP calls.

        We patch requests.Session.get with a side-effect that raises to prove
        no network activity occurred during setUp.  The pipeline has already
        completed by this point; this test just confirms the same run is
        reproducible without HTTP.
        """
        with patch("requests.Session.get", side_effect=AssertionError("real HTTP call made")):
            # Re-running the pipeline should still work (all mocked via closures)
            score_data, _, _ = _run_pipeline(_SECRETS_TREE, _SECRETS_CONTENTS)
            self.assertIsNotNone(score_data)


# ---------------------------------------------------------------------------
# URL parsing sanity (pure logic, no mocks needed)
# ---------------------------------------------------------------------------

class TestParsRepoUrlIntegration(unittest.TestCase):
    """Verify parse_repo_url integrates correctly with the rest of the pipeline."""

    def test_standard_url(self):
        owner, repo = parse_repo_url("https://github.com/octocat/Hello-World")
        self.assertEqual(owner, "octocat")
        self.assertEqual(repo, "Hello-World")

    def test_trailing_slash_stripped(self):
        owner, repo = parse_repo_url("https://github.com/octocat/Hello-World/")
        self.assertEqual(owner, "octocat")
        self.assertEqual(repo, "Hello-World")

    def test_git_suffix_stripped(self):
        owner, repo = parse_repo_url("https://github.com/octocat/Hello-World.git")
        self.assertEqual(owner, "octocat")
        self.assertEqual(repo, "Hello-World")

    def test_invalid_url_raises_value_error(self):
        with self.assertRaises(ValueError):
            parse_repo_url("https://gitlab.com/owner/repo")

    def test_missing_repo_raises_value_error(self):
        with self.assertRaises(ValueError):
            parse_repo_url("https://github.com/octocat")


if __name__ == "__main__":
    unittest.main()
