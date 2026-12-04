"""
tests/test_structure_checker.py — unit tests for checkers/structure_checker.py
"""

import pytest
from checkers.structure_checker import check_repo_structure


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _blob(path, size=100):
    return {"path": path, "type": "blob", "size": size}


def _tree_entry(path):
    return {"path": path, "type": "tree", "size": 0}


EMPTY_METADATA = {}


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestCheckRepoStructure:

    def test_empty_tree(self):
        result = check_repo_structure([], EMPTY_METADATA)

        assert result["passed"] is False
        # depth=0 ≤ 8 earns 4 pts; has_files, has_dirs, src, docs all fail → 4 pts total
        assert result["points_earned"] == 4
        assert result["points_possible"] == 20
        assert result["label"] == "Repository Structure"
        assert result["category"] == "Repository Structure"
        # has_files, has_dirs, src, docs checks fail → 4 suggestions
        assert len(result["suggestions"]) >= 1

    def test_only_root_files_no_dirs(self):
        """Root-level files only: has_files passes (4 pts), depth ≤ 8 passes (4 pts), rest fail."""
        file_tree = [
            _blob("README.md"),
            _blob("main.py"),
        ]
        result = check_repo_structure(file_tree, EMPTY_METADATA)

        # has_files=True (+4), has_dirs=False (0), src/lib/app=False (0), docs=False (0), depth=1 ≤ 8 (+4) = 8
        assert result["points_earned"] == 8
        assert result["passed"] is False

    def test_has_src_directory(self):
        """Tree with src/ dir should earn src points."""
        file_tree = [
            _blob("README.md"),
            _tree_entry("src"),
            _blob("src/main.py"),
        ]
        result = check_repo_structure(file_tree, EMPTY_METADATA)

        # has_files=4, has_dirs=4, src=4, no docs=0, depth≤8=4 → 16 pts
        assert result["points_earned"] == 16
        assert result["passed"] is False

    def test_has_lib_directory(self):
        file_tree = [
            _blob("README.md"),
            _tree_entry("lib"),
            _blob("lib/utils.py"),
        ]
        result = check_repo_structure(file_tree, EMPTY_METADATA)

        assert result["points_earned"] == 16

    def test_has_app_directory(self):
        file_tree = [
            _blob("README.md"),
            _tree_entry("app"),
            _blob("app/routes.py"),
        ]
        result = check_repo_structure(file_tree, EMPTY_METADATA)

        assert result["points_earned"] == 16

    def test_has_docs_directory(self):
        """Tree with docs/ should earn docs points but not src points."""
        file_tree = [
            _blob("README.md"),
            _tree_entry("docs"),
            _blob("docs/index.md"),
        ]
        result = check_repo_structure(file_tree, EMPTY_METADATA)

        # has_files=4, has_dirs=4, no src=0, docs=4, depth≤8=4 → 16
        assert result["points_earned"] == 16

    def test_has_doc_directory(self):
        """doc/ (without 's') also counts."""
        file_tree = [
            _blob("README.md"),
            _tree_entry("doc"),
            _blob("doc/index.md"),
        ]
        result = check_repo_structure(file_tree, EMPTY_METADATA)

        assert result["points_earned"] == 16

    def test_full_score_all_checks_pass(self):
        """A well-organized repo should score 20/20."""
        file_tree = [
            _blob("README.md"),
            _blob("LICENSE"),
            _tree_entry("src"),
            _blob("src/main.py"),
            _tree_entry("docs"),
            _blob("docs/index.md"),
            _tree_entry("tests"),
            _blob("tests/test_main.py"),
        ]
        result = check_repo_structure(file_tree, EMPTY_METADATA)

        assert result["points_earned"] == 20
        assert result["passed"] is True
        assert result["suggestions"] == []

    def test_depth_acceptable(self):
        """Max depth ≤ 8 earns 4 pts for depth check."""
        file_tree = [
            _blob("a/b/c/d/e/f/g/h.py"),  # depth 8
            _tree_entry("a"),
        ]
        result = check_repo_structure(file_tree, EMPTY_METADATA)

        # depth=8: earns 4pts for depth
        depth_pts = 4
        # has_files=4, has_dirs=4, no src=0, no docs=0, depth_pts=4 → 12
        assert result["points_earned"] == 12

    def test_depth_slightly_deep(self):
        """Depth 9-12 earns only 2 pts for depth check."""
        # Create a path with depth 10
        path = "/".join(["level"] * 9 + ["file.py"])  # depth 10
        file_tree = [
            _blob(path),
            _tree_entry("level"),
        ]
        result = check_repo_structure(file_tree, EMPTY_METADATA)

        # depth=10: 2 pts
        # has_files=4, has_dirs=4, no src=0, no docs=0, depth_pts=2 → 10
        assert result["points_earned"] == 10
        assert any("depth" in s.lower() or "flatten" in s.lower() for s in result["suggestions"])

    def test_depth_excessive(self):
        """Depth > 12 earns 0 pts for depth check."""
        path = "/".join(["x"] * 13 + ["file.py"])  # depth 14
        file_tree = [
            _blob(path),
            _tree_entry("x"),
        ]
        result = check_repo_structure(file_tree, EMPTY_METADATA)

        # depth=14: 0 pts
        # has_files=4, has_dirs=4, no src=0, no docs=0, depth_pts=0 → 8
        assert result["points_earned"] == 8
        assert any("deep" in s.lower() or "flatten" in s.lower() for s in result["suggestions"])

    def test_metadata_not_required_for_scoring(self):
        """The metadata param is accepted but doesn't affect the score."""
        file_tree = [_blob("README.md")]
        result_no_meta = check_repo_structure(file_tree, {})
        result_with_meta = check_repo_structure(file_tree, {"default_branch": "main", "name": "myrepo"})

        assert result_no_meta["points_earned"] == result_with_meta["points_earned"]

    def test_src_nested_path_counts(self):
        """src appearing as first path component anywhere counts."""
        file_tree = [
            _blob("README.md"),
            _tree_entry("src"),
            _blob("src/core/engine.py"),
            _tree_entry("src/core"),
        ]
        result = check_repo_structure(file_tree, EMPTY_METADATA)

        # has_files=4, has_dirs=4, src=4, no docs=0, depth≤8=4 → 16
        assert result["points_earned"] == 16
