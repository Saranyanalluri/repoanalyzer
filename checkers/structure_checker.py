"""
structure_checker.py — checks the overall structure and organisation of a repository.

Category: Repository Structure
Total points: 20
"""

from __future__ import annotations


def _max_depth(file_tree: list[dict]) -> int:
    """Return the maximum nesting depth across all entries in the tree.

    Depth is defined as the number of path components (split by '/').
    A root-level file like 'README.md' has depth 1.
    A file like 'src/utils/helper.py' has depth 3.
    """
    if not file_tree:
        return 0
    return max(len(entry["path"].split("/")) for entry in file_tree)


def check_repo_structure(file_tree: list[dict], metadata: dict) -> dict:
    """Analyse the flat file tree to assess repository structure quality.

    Scoring breakdown (total 20 pts):
    - Has at least some files (not empty):                        4 pts
    - Has organised subdirectories (at least one tree entry):     4 pts
    - Has a src/, lib/, or app/ directory anywhere in the tree:   4 pts
    - Has a docs/ or doc/ directory anywhere in the tree:         4 pts
    - Max nesting depth ≤ 8:                                      4 pts
      (depth 9-12 gives 2 pts, depth > 12 gives 0 pts)

    Args:
        file_tree: Flat list of dicts with keys 'path', 'type', 'size'.
        metadata:  Repository metadata dict (not used for scoring, included for contract).

    Returns:
        Checker result dict.
    """
    suggestions: list[str] = []
    points_earned = 0

    # --- Check 1: has files ---
    has_files = any(entry.get("type") == "blob" for entry in file_tree)
    if has_files:
        points_earned += 4
    else:
        suggestions.append("Add files to the repository — it appears to be empty.")

    # --- Check 2: has subdirectories ---
    has_dirs = any(entry.get("type") == "tree" for entry in file_tree)
    if has_dirs:
        points_earned += 4
    else:
        suggestions.append(
            "Organise your files into subdirectories (e.g. src/, tests/, docs/)."
        )

    # --- Check 3: has src/, lib/, or app/ directory ---
    source_dirs = {"src", "lib", "app"}
    has_source_dir = any(
        entry.get("type") == "tree"
        and entry["path"].split("/")[0].lower() in source_dirs
        for entry in file_tree
    )
    if has_source_dir:
        points_earned += 4
    else:
        suggestions.append(
            "Consider adding a src/, lib/, or app/ directory to house your source code."
        )

    # --- Check 4: has docs/ or doc/ directory ---
    doc_dirs = {"docs", "doc"}
    has_docs_dir = any(
        entry.get("type") == "tree"
        and entry["path"].split("/")[0].lower() in doc_dirs
        for entry in file_tree
    )
    if has_docs_dir:
        points_earned += 4
    else:
        suggestions.append(
            "Consider adding a docs/ directory to hold project documentation."
        )

    # --- Check 5: max nesting depth ---
    depth = _max_depth(file_tree)
    if depth <= 8:
        points_earned += 4
        depth_detail = f"Maximum nesting depth is {depth} (acceptable)."
    elif depth <= 12:
        points_earned += 2
        depth_detail = f"Maximum nesting depth is {depth} (slightly deep — consider flattening)."
        suggestions.append(
            f"Your repository has a nesting depth of {depth}. Consider flattening the directory structure."
        )
    else:
        depth_detail = f"Maximum nesting depth is {depth} (excessively deep — this may hinder navigation)."
        suggestions.append(
            f"Your repository has a nesting depth of {depth}, which is very deep. Flatten the structure to improve navigability."
        )

    # Build detail string
    checks_summary = []
    if has_files:
        checks_summary.append("has files")
    if has_dirs:
        checks_summary.append("has subdirectories")
    if has_source_dir:
        checks_summary.append("has source directory (src/lib/app)")
    if has_docs_dir:
        checks_summary.append("has docs directory")
    checks_summary.append(depth_detail)

    if not file_tree:
        detail = "Repository appears to be empty."
    else:
        detail = "; ".join(checks_summary) + "."

    passed = points_earned == 20

    return {
        "passed": passed,
        "label": "Repository Structure",
        "category": "Repository Structure",
        "detail": detail,
        "points_earned": points_earned,
        "points_possible": 20,
        "suggestions": suggestions,
    }
