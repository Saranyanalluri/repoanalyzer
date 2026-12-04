"""
dependency_checker.py — checks for the presence of dependency management files.

Category: Dependency Management
Total points: 15
"""

from __future__ import annotations
import fnmatch

# Known dependency file names (exact match, case-insensitive)
_EXACT_NAMES = {
    # Python
    "requirements.txt",
    "setup.py",
    "setup.cfg",
    "pyproject.toml",
    "pipfile",
    # JavaScript / Node
    "package.json",
    # Ruby
    "gemfile",
    # Java / Kotlin
    "pom.xml",
    "build.gradle",
    "build.gradle.kts",
    # Go
    "go.mod",
    # Rust
    "cargo.toml",
    # PHP
    "composer.json",
}

# Glob patterns for files whose names vary (e.g. *.csproj, *.fsproj)
_GLOB_PATTERNS = ["*.csproj", "*.fsproj"]


def _is_dependency_file(filename: str) -> bool:
    """Return True if the given filename matches a known dependency file."""
    lower = filename.lower()
    if lower in _EXACT_NAMES:
        return True
    for pattern in _GLOB_PATTERNS:
        if fnmatch.fnmatch(lower, pattern):
            return True
    return False


def check_dependencies(file_tree: list[dict]) -> dict:
    """Check for the presence of at least one dependency management file anywhere in the tree.

    Args:
        file_tree: Flat list of dicts with keys 'path', 'type', 'size'.

    Returns:
        Checker result dict.
    """
    found_files = []
    for entry in file_tree:
        if entry.get("type") != "blob":
            continue
        filename = entry["path"].split("/")[-1]
        if _is_dependency_file(filename):
            found_files.append(entry["path"])

    if found_files:
        return {
            "passed": True,
            "label": "Dependency File",
            "category": "Dependency Management",
            "detail": f"Dependency file(s) found: {', '.join(found_files[:3])}{'...' if len(found_files) > 3 else ''}.",
            "points_earned": 15,
            "points_possible": 15,
            "suggestions": [],
        }

    return {
        "passed": False,
        "label": "Dependency File",
        "category": "Dependency Management",
        "detail": "No dependency management file found in the repository.",
        "points_earned": 0,
        "points_possible": 15,
        "suggestions": [
            "Add a dependency file (e.g. requirements.txt, package.json) so others can reproduce your environment."
        ],
    }
