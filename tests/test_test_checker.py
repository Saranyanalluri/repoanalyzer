"""
tests/test_test_checker.py — unit tests for checkers/test_checker.py
"""

import pytest
from checkers.test_checker import check_tests


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _blob(path, size=100):
    return {"path": path, "type": "blob", "size": size}


def _tree_entry(path):
    return {"path": path, "type": "tree", "size": 0}


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestCheckTests:

    def test_has_test_dir_and_test_files(self):
        """Both a tests/ dir and test files → full score."""
        file_tree = [
            _tree_entry("tests"),
            _blob("tests/test_main.py"),
        ]
        result = check_tests(file_tree)

        assert result["passed"] is True
        assert result["points_earned"] == 20
        assert result["points_possible"] == 20
        assert result["label"] == "Tests"
        assert result["category"] == "Testing"
        assert result["suggestions"] == []

    def test_only_test_files_no_dir(self):
        """Test files at root (or in non-test dirs) but no test directory → partial score."""
        file_tree = [
            _blob("test_utils.py"),
            _blob("test_main.py"),
        ]
        result = check_tests(file_tree)

        assert result["passed"] is False
        assert result["points_earned"] == 14

    def test_only_test_directory_no_test_files(self):
        """tests/ directory present but no test files → partial score."""
        file_tree = [
            _tree_entry("tests"),
            _blob("tests/helpers.py"),  # not a test file by name
        ]
        result = check_tests(file_tree)

        assert result["passed"] is False
        assert result["points_earned"] == 10
        assert any("naming conventions" in s for s in result["suggestions"])

    def test_nothing_found(self):
        """No tests at all → 0 pts."""
        file_tree = [
            _blob("README.md"),
            _blob("src/main.py"),
        ]
        result = check_tests(file_tree)

        assert result["passed"] is False
        assert result["points_earned"] == 0
        assert len(result["suggestions"]) == 2

    def test_empty_tree(self):
        result = check_tests([])

        assert result["passed"] is False
        assert result["points_earned"] == 0

    def test_dunder_tests_dir_counts(self):
        """__tests__/ directory should be detected."""
        file_tree = [
            _tree_entry("__tests__"),
            _blob("__tests__/app.test.js"),
        ]
        result = check_tests(file_tree)

        assert result["passed"] is True
        assert result["points_earned"] == 20

    def test_spec_dir_counts(self):
        """spec/ directory should be detected."""
        file_tree = [
            _tree_entry("spec"),
            _blob("spec/app.spec.js"),
        ]
        result = check_tests(file_tree)

        assert result["passed"] is True
        assert result["points_earned"] == 20

    def test_test_dir_singular_counts(self):
        """test/ (singular) directory should be detected."""
        file_tree = [
            _tree_entry("test"),
            _blob("test/test_main.py"),
        ]
        result = check_tests(file_tree)

        assert result["passed"] is True

    def test_spec_js_file_pattern(self):
        """*.spec.js files should be detected."""
        file_tree = [
            _tree_entry("tests"),
            _blob("tests/app.spec.js"),
        ]
        result = check_tests(file_tree)

        assert result["passed"] is True

    def test_test_js_file_pattern(self):
        """*.test.js files should be detected."""
        file_tree = [
            _tree_entry("tests"),
            _blob("tests/app.test.js"),
        ]
        result = check_tests(file_tree)

        assert result["passed"] is True

    def test_spec_ts_file_pattern(self):
        """*.spec.ts files should be detected."""
        file_tree = [
            _tree_entry("tests"),
            _blob("tests/component.spec.ts"),
        ]
        result = check_tests(file_tree)

        assert result["passed"] is True

    def test_test_ts_file_pattern(self):
        """*.test.ts files should be detected."""
        file_tree = [
            _tree_entry("tests"),
            _blob("tests/component.test.ts"),
        ]
        result = check_tests(file_tree)

        assert result["passed"] is True

    def test_suffix_test_py_file_pattern(self):
        """*_test.py files should be detected."""
        file_tree = [
            _tree_entry("tests"),
            _blob("tests/main_test.py"),
        ]
        result = check_tests(file_tree)

        assert result["passed"] is True

    def test_spec_jsx_file_pattern(self):
        """*.spec.jsx files should be detected."""
        file_tree = [
            _tree_entry("tests"),
            _blob("tests/button.spec.jsx"),
        ]
        result = check_tests(file_tree)

        assert result["passed"] is True

    def test_test_jsx_file_pattern(self):
        """*.test.jsx files should be detected."""
        file_tree = [
            _tree_entry("tests"),
            _blob("tests/button.test.jsx"),
        ]
        result = check_tests(file_tree)

        assert result["passed"] is True

    def test_nested_test_dir_counts(self):
        """Test directory nested inside another directory should still be detected."""
        file_tree = [
            _tree_entry("src/tests"),
            _blob("src/tests/test_engine.py"),
        ]
        result = check_tests(file_tree)

        assert result["passed"] is True
        assert result["points_earned"] == 20

    def test_non_test_py_file_not_counted(self):
        """Regular .py files that don't match test naming should not count."""
        file_tree = [
            _blob("utils.py"),
            _blob("main.py"),
        ]
        result = check_tests(file_tree)

        assert result["points_earned"] == 0
