"""
tests/test_dependency_checker.py — unit tests for checkers/dependency_checker.py
"""

import pytest
from checkers.dependency_checker import check_dependencies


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

class TestCheckDependencies:

    def test_requirements_txt_present(self):
        file_tree = [_blob("requirements.txt")]
        result = check_dependencies(file_tree)

        assert result["passed"] is True
        assert result["points_earned"] == 15
        assert result["points_possible"] == 15
        assert result["label"] == "Dependency File"
        assert result["category"] == "Dependency Management"
        assert result["suggestions"] == []

    def test_package_json_present(self):
        file_tree = [_blob("package.json")]
        result = check_dependencies(file_tree)

        assert result["passed"] is True
        assert result["points_earned"] == 15

    def test_setup_py_present(self):
        file_tree = [_blob("setup.py")]
        result = check_dependencies(file_tree)

        assert result["passed"] is True

    def test_pyproject_toml_present(self):
        file_tree = [_blob("pyproject.toml")]
        result = check_dependencies(file_tree)

        assert result["passed"] is True

    def test_pipfile_present(self):
        file_tree = [_blob("Pipfile")]
        result = check_dependencies(file_tree)

        assert result["passed"] is True

    def test_gemfile_present(self):
        file_tree = [_blob("Gemfile")]
        result = check_dependencies(file_tree)

        assert result["passed"] is True

    def test_pom_xml_present(self):
        file_tree = [_blob("pom.xml")]
        result = check_dependencies(file_tree)

        assert result["passed"] is True

    def test_cargo_toml_present(self):
        file_tree = [_blob("Cargo.toml")]
        result = check_dependencies(file_tree)

        assert result["passed"] is True

    def test_go_mod_present(self):
        file_tree = [_blob("go.mod")]
        result = check_dependencies(file_tree)

        assert result["passed"] is True

    def test_composer_json_present(self):
        file_tree = [_blob("composer.json")]
        result = check_dependencies(file_tree)

        assert result["passed"] is True

    def test_csproj_present(self):
        file_tree = [_blob("MyApp.csproj")]
        result = check_dependencies(file_tree)

        assert result["passed"] is True

    def test_fsproj_present(self):
        file_tree = [_blob("MyLib.fsproj")]
        result = check_dependencies(file_tree)

        assert result["passed"] is True

    def test_dependency_in_subdirectory_found(self):
        """Dependency files in subdirectories should still be found."""
        file_tree = [_blob("backend/requirements.txt")]
        result = check_dependencies(file_tree)

        assert result["passed"] is True
        assert "backend/requirements.txt" in result["detail"]

    def test_missing_no_dependency_files(self):
        file_tree = [_blob("README.md"), _blob("src/main.py")]
        result = check_dependencies(file_tree)

        assert result["passed"] is False
        assert result["points_earned"] == 0
        assert len(result["suggestions"]) == 1
        assert "requirements.txt" in result["suggestions"][0] or "dependency" in result["suggestions"][0].lower()

    def test_empty_tree(self):
        result = check_dependencies([])

        assert result["passed"] is False
        assert result["points_earned"] == 0

    def test_multiple_dependency_files(self):
        """Multiple dependency files should still result in pass with points_earned=15."""
        file_tree = [
            _blob("requirements.txt"),
            _blob("package.json"),
            _blob("Cargo.toml"),
        ]
        result = check_dependencies(file_tree)

        assert result["passed"] is True
        assert result["points_earned"] == 15

    def test_tree_entries_not_counted(self):
        """Directory entries of a dependency name should not trigger a pass."""
        file_tree = [_tree_entry("requirements.txt")]
        result = check_dependencies(file_tree)

        assert result["passed"] is False

    def test_build_gradle_present(self):
        file_tree = [_blob("build.gradle")]
        result = check_dependencies(file_tree)

        assert result["passed"] is True

    def test_build_gradle_kts_present(self):
        file_tree = [_blob("build.gradle.kts")]
        result = check_dependencies(file_tree)

        assert result["passed"] is True
