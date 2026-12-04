"""
tests/test_file_checker.py — unit tests for checkers/file_checker.py
"""

import pytest
from checkers.file_checker import check_readme, check_license, check_gitignore


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _blob(path, size=100):
    return {"path": path, "type": "blob", "size": size}


def _tree_entry(path):
    return {"path": path, "type": "tree", "size": 0}


# ---------------------------------------------------------------------------
# check_readme
# ---------------------------------------------------------------------------

class TestCheckReadme:
    def test_readme_present_and_non_trivial(self):
        file_tree = [_blob("README.md")]
        content = "A" * 150  # > 100 chars
        result = check_readme(file_tree, lambda path: content)

        assert result["passed"] is True
        assert result["points_earned"] == 15
        assert result["points_possible"] == 15
        assert result["label"] == "README"
        assert result["category"] == "Documentation"
        assert result["suggestions"] == []

    def test_readme_present_but_trivial_short(self):
        file_tree = [_blob("README.md")]
        content = "Short"  # < 100 chars
        result = check_readme(file_tree, lambda path: content)

        assert result["passed"] is False
        assert result["points_earned"] == 10
        assert result["points_possible"] == 15
        assert len(result["suggestions"]) == 1
        assert "placeholder" in result["suggestions"][0].lower() or "expand" in result["suggestions"][0].lower()

    def test_readme_present_content_is_none(self):
        file_tree = [_blob("README.md")]
        result = check_readme(file_tree, lambda path: None)

        assert result["passed"] is False
        assert result["points_earned"] == 10

    def test_readme_missing(self):
        file_tree = [_blob("src/main.py")]
        result = check_readme(file_tree, lambda path: "content")

        assert result["passed"] is False
        assert result["points_earned"] == 0
        assert any("readme" in s.lower() for s in result["suggestions"])

    def test_empty_tree(self):
        result = check_readme([], lambda path: "content")

        assert result["passed"] is False
        assert result["points_earned"] == 0

    def test_readme_rst_case_insensitive(self):
        file_tree = [_blob("README.RST")]
        content = "B" * 200
        result = check_readme(file_tree, lambda path: content)

        assert result["passed"] is True
        assert result["points_earned"] == 15

    def test_readme_bare_name(self):
        """Plain README (no extension) should be found."""
        file_tree = [_blob("README")]
        content = "C" * 200
        result = check_readme(file_tree, lambda path: content)

        assert result["passed"] is True
        assert result["points_earned"] == 15

    def test_readme_in_subdirectory_not_counted(self):
        """README.md inside a subdirectory should NOT satisfy the check."""
        file_tree = [_blob("docs/README.md")]
        content = "D" * 200
        result = check_readme(file_tree, lambda path: content)

        assert result["passed"] is False
        assert result["points_earned"] == 0

    def test_readme_exactly_100_chars_passes(self):
        """Content of exactly 100 non-whitespace chars should be considered non-trivial."""
        file_tree = [_blob("README.md")]
        content = "x" * 100
        result = check_readme(file_tree, lambda path: content)

        assert result["passed"] is True
        assert result["points_earned"] == 15

    def test_readme_99_chars_is_trivial(self):
        file_tree = [_blob("README.md")]
        content = "x" * 99
        result = check_readme(file_tree, lambda path: content)

        assert result["passed"] is False
        assert result["points_earned"] == 10


# ---------------------------------------------------------------------------
# check_license
# ---------------------------------------------------------------------------

class TestCheckLicense:
    def test_license_md_present(self):
        file_tree = [_blob("LICENSE.md")]
        result = check_license(file_tree)

        assert result["passed"] is True
        assert result["points_earned"] == 8
        assert result["points_possible"] == 8
        assert result["suggestions"] == []

    def test_license_txt_present(self):
        file_tree = [_blob("LICENSE.txt")]
        result = check_license(file_tree)

        assert result["passed"] is True
        assert result["points_earned"] == 8

    def test_license_bare_present(self):
        file_tree = [_blob("LICENSE")]
        result = check_license(file_tree)

        assert result["passed"] is True

    def test_copying_counts(self):
        """COPYING should satisfy the license check."""
        file_tree = [_blob("COPYING")]
        result = check_license(file_tree)

        assert result["passed"] is True
        assert result["points_earned"] == 8

    def test_license_missing(self):
        file_tree = [_blob("README.md")]
        result = check_license(file_tree)

        assert result["passed"] is False
        assert result["points_earned"] == 0
        assert any("license" in s.lower() for s in result["suggestions"])

    def test_empty_tree(self):
        result = check_license([])

        assert result["passed"] is False
        assert result["points_earned"] == 0

    def test_license_in_subdirectory_not_counted(self):
        file_tree = [_blob("docs/LICENSE")]
        result = check_license(file_tree)

        assert result["passed"] is False

    def test_license_case_insensitive(self):
        file_tree = [_blob("license.txt")]
        result = check_license(file_tree)

        assert result["passed"] is True


# ---------------------------------------------------------------------------
# check_gitignore
# ---------------------------------------------------------------------------

class TestCheckGitignore:
    def test_gitignore_present(self):
        file_tree = [_blob(".gitignore")]
        result = check_gitignore(file_tree)

        assert result["passed"] is True
        assert result["points_earned"] == 7
        assert result["points_possible"] == 7
        assert result["suggestions"] == []

    def test_gitignore_missing(self):
        file_tree = [_blob("README.md")]
        result = check_gitignore(file_tree)

        assert result["passed"] is False
        assert result["points_earned"] == 0
        assert len(result["suggestions"]) == 1

    def test_empty_tree(self):
        result = check_gitignore([])

        assert result["passed"] is False
        assert result["points_earned"] == 0

    def test_gitignore_in_subdirectory_not_counted(self):
        file_tree = [_blob("src/.gitignore")]
        result = check_gitignore(file_tree)

        assert result["passed"] is False

    def test_label_and_category(self):
        file_tree = [_blob(".gitignore")]
        result = check_gitignore(file_tree)

        assert result["label"] == ".gitignore"
        assert result["category"] == "Documentation"
