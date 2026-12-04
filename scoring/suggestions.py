"""
Suggestion engine for RepoReady.

Derives actionable improvement suggestions from checker result dicts.

Suggestions are sorted by impact (highest recoverable points first) and
deduplicated so the same advice is never shown twice.  Checks that have
already earned their full points contribute no suggestions.
"""


def generate_suggestions(checker_results: list) -> list:
    """Return a deduplicated, impact-sorted list of improvement suggestions.

    Parameters
    ----------
    checker_results : list[dict]
        Standard checker result dicts.  Each dict must contain
        ``points_earned``, ``points_possible``, and ``suggestions``.

    Returns
    -------
    list[str]
        Improvement suggestions, highest impact first.  Empty list when
        every check already earned its full points.
    """
    # Collect (priority_weight, suggestion_text) pairs
    weighted: list = []
    for result in checker_results:
        gap = result["points_possible"] - result["points_earned"]
        if gap > 0:
            for suggestion in result.get("suggestions", []):
                weighted.append((gap, suggestion))

    # Sort descending by weight
    weighted.sort(key=lambda x: x[0], reverse=True)

    # Flatten with deduplication, preserving order
    seen: set = set()
    suggestions: list = []
    for _, text in weighted:
        if text not in seen:
            seen.add(text)
            suggestions.append(text)

    return suggestions


def format_deduction_reason(result: dict) -> str:
    """Return a one-line explanation of a point deduction, or '' if none.

    Parameters
    ----------
    result : dict
        A single checker result dict containing ``points_earned``,
        ``points_possible``, and ``detail``.

    Returns
    -------
    str
        Empty string when ``points_earned == points_possible``.
        Otherwise ``"<detail> (+<gap> pts possible)"``.

    Examples
    --------
    >>> format_deduction_reason({"detail": "README is too short", "points_earned": 10, "points_possible": 15})
    'README is too short (+5 pts possible)'
    """
    gap = result["points_possible"] - result["points_earned"]
    if gap == 0:
        return ""
    return f"{result['detail']} (+{gap} pts possible)"
