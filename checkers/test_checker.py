"""
test_checker.py — checks for the presence of tests in the repository.

Category: Testing
Total points: 20
"""

from __future__ import annotations
import fnmatch

# Directory path segments that indicate a test directory
_TEST_DIR_SEGMENTS = {"tests", "test", "__tests__", "spec"}

# Glob patterns for test file names
_TEST_FILE_PATTERNS = [
    "test_*.py",
    "*_test.py",
    "*.spec.js",
    "*.test.js",
    "*.spec.ts",
    "*.test.ts",
    "*.spec.jsx",
    "*.test.jsx",
]


def _is_test_directory(entry: dict) -> bool:
    """Return True if the entry is a directory whose first path component is a test directory name."""
    if entry.get("type") != "tree":
        return False
    # Check any component of the path
    parts = entry["path"].split("/")
    return any(part.lower() in _TEST_DIR_SEGMENTS for part in parts)


def _is_test_file(entry: dict) -> bool:
    """Return True if the entry is a blob file whose name matches a test file pattern."""
    if entry.get("type") != "blob":
        return False
    filename = entry["path"].split("/")[-1]
    return any(fnmatch.fnmatch(filename, pattern) for pattern in _TEST_FILE_PATTERNS)


def check_tests(file_tree: list[dict]) -> dict:
    """Check for the presence of test directories and test files.

    Scoring:
    - Test directory AND test files found: 20 pts, passed=True
    - Only test files found (no directory):  14 pts, passed=False
    - Only test directory (no test files):   10 pts, passed=False
    - Nothing found:                          0 pts, passed=False

    Args:
        file_tree: Flat list of dicts with keys 'path', 'type', 'size'.

    Returns:
        Checker result dict.
    """
    has_test_dir = any(_is_test_directory(e) for e in file_tree)
    has_test_files = any(_is_test_file(e) for e in file_tree)

    suggestions: list[str] = []

    if has_test_dir and has_test_files:
        points_earned = 20
        passed = True
        detail = "Test directory and test files found."
    elif has_test_files:
        points_earned = 14
        passed = False
        detail = "Test files found but no dedicated test directory (tests/, test/, __tests__/, spec/)."
        suggestions.append("Create a tests/ directory and add test files.")
    elif has_test_dir:
        points_earned = 10
        passed = False
        detail = "Test directory found but no test files matching naming conventions."
        suggestions.append(
            "Add test files following naming conventions (test_*.py, *.spec.js, etc.)."
        )
    else:
        points_earned = 0
        passed = False
        detail = "No test directories or test files found."
        suggestions.append("Create a tests/ directory and add test files.")
        suggestions.append(
            "Add test files following naming conventions (test_*.py, *.spec.js, etc.)."
        )

    return {
        "passed": passed,
        "label": "Tests",
        "category": "Testing",
        "detail": detail,
        "points_earned": points_earned,
        "points_possible": 20,
        "suggestions": suggestions,
    }
