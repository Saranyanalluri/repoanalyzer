"""
file_checker.py — checks for README, LICENSE, and .gitignore files.

Category: Documentation
Total points: 25
"""

from __future__ import annotations


def _root_filenames(file_tree: list[dict]) -> set[str]:
    """Return a set of lowercased filenames at the root level (no '/' in path and type == 'blob')."""
    return {
        entry["path"].lower()
        for entry in file_tree
        if entry.get("type") == "blob" and "/" not in entry["path"]
    }


def check_readme(file_tree: list[dict], get_content_fn: callable) -> dict:
    """Check for the presence and quality of a README file.

    Args:
        file_tree: Flat list of dicts with keys 'path', 'type', 'size'.
        get_content_fn: Callable (path: str) -> str | None that returns file content.

    Returns:
        Checker result dict.
    """
    readme_names = {"readme.md", "readme.rst", "readme.txt", "readme"}
    root_files = _root_filenames(file_tree)

    # Find matching entry (preserve original casing for content fetch)
    matched_path = None
    for entry in file_tree:
        if (
            entry.get("type") == "blob"
            and "/" not in entry["path"]
            and entry["path"].lower() in readme_names
        ):
            matched_path = entry["path"]
            break

    if matched_path is None:
        return {
            "passed": False,
            "label": "README",
            "category": "Documentation",
            "detail": "No README file found at the repository root.",
            "points_earned": 0,
            "points_possible": 15,
            "suggestions": ["Add a README file describing your project."],
        }

    content = get_content_fn(matched_path)
    if content is None or len(content.strip()) < 100:
        return {
            "passed": False,
            "label": "README",
            "category": "Documentation",
            "detail": f"README found ({matched_path}) but it is too short to be useful.",
            "points_earned": 10,
            "points_possible": 15,
            "suggestions": [
                "Expand your README — it appears to be a placeholder (under 100 characters)."
            ],
        }

    return {
        "passed": True,
        "label": "README",
        "category": "Documentation",
        "detail": f"README found ({matched_path}) with sufficient content.",
        "points_earned": 15,
        "points_possible": 15,
        "suggestions": [],
    }


def check_license(file_tree: list[dict]) -> dict:
    """Check for the presence of a LICENSE file.

    Args:
        file_tree: Flat list of dicts with keys 'path', 'type', 'size'.

    Returns:
        Checker result dict.
    """
    license_names = {"license", "license.md", "license.txt", "license.rst", "copying"}
    root_files = _root_filenames(file_tree)

    found = bool(root_files & license_names)

    if found:
        return {
            "passed": True,
            "label": "LICENSE",
            "category": "Documentation",
            "detail": "A LICENSE file is present at the repository root.",
            "points_earned": 8,
            "points_possible": 8,
            "suggestions": [],
        }

    return {
        "passed": False,
        "label": "LICENSE",
        "category": "Documentation",
        "detail": "No LICENSE file found at the repository root.",
        "points_earned": 0,
        "points_possible": 8,
        "suggestions": [
            "Add a LICENSE file to clarify how others may use your code."
        ],
    }


def check_gitignore(file_tree: list[dict]) -> dict:
    """Check for the presence of a .gitignore file.

    Args:
        file_tree: Flat list of dicts with keys 'path', 'type', 'size'.

    Returns:
        Checker result dict.
    """
    root_files = _root_filenames(file_tree)
    found = ".gitignore" in root_files

    if found:
        return {
            "passed": True,
            "label": ".gitignore",
            "category": "Documentation",
            "detail": "A .gitignore file is present at the repository root.",
            "points_earned": 7,
            "points_possible": 7,
            "suggestions": [],
        }

    return {
        "passed": False,
        "label": ".gitignore",
        "category": "Documentation",
        "detail": "No .gitignore file found at the repository root.",
        "points_earned": 0,
        "points_possible": 7,
        "suggestions": [
            "Add a .gitignore file to prevent committing build artifacts and secrets."
        ],
    }
