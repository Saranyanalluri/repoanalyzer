"""
Scoring model for RepoReady.

Aggregates checker result dicts into a total health score, a percentage,
a letter grade (A/B/C/D/F), and a per-category breakdown.

Grade thresholds (percentage-based):
  A : >= 80
  B : >= 65
  C : >= 50
  D : >= 35
  F : <  35

The scorer is pure logic — it never imports checker modules and operates
solely on the standard checker-result contract dicts.
"""


def _assign_grade(percentage: float) -> str:
    """Return a letter grade for a given percentage score."""
    if percentage >= 80:
        return "A"
    if percentage >= 65:
        return "B"
    if percentage >= 50:
        return "C"
    if percentage >= 35:
        return "D"
    return "F"


def calculate_score(checker_results: list) -> dict:
    """Aggregate checker results into a scored summary.

    Parameters
    ----------
    checker_results : list[dict]
        List of checker result dicts, each containing at minimum:
        ``points_earned``, ``points_possible``, and ``category``.

    Returns
    -------
    dict
        ``total_score``       – sum of all points_earned
        ``max_score``         – sum of all points_possible
        ``percentage``        – total_score / max_score * 100, rounded to 1 dp
                                (0.0 when max_score is 0)
        ``grade``             – letter grade string
        ``category_breakdown``– per-category subtotals (see below)
        ``checker_results``   – the original list, unchanged

    ``category_breakdown`` shape (keyed by category name)::

        {
            "earned":     int,
            "possible":   int,
            "percentage": float,  # 0.0 when possible is 0
        }
    """
    total_score = sum(r["points_earned"] for r in checker_results)
    max_score = sum(r["points_possible"] for r in checker_results)

    if max_score == 0:
        percentage = 0.0
    else:
        percentage = round(total_score / max_score * 100, 1)

    grade = _assign_grade(percentage)

    # Build per-category breakdown
    breakdown: dict = {}
    for r in checker_results:
        cat = r["category"]
        if cat not in breakdown:
            breakdown[cat] = {"earned": 0, "possible": 0}
        breakdown[cat]["earned"] += r["points_earned"]
        breakdown[cat]["possible"] += r["points_possible"]

    for cat, data in breakdown.items():
        if data["possible"] == 0:
            data["percentage"] = 0.0
        else:
            data["percentage"] = round(data["earned"] / data["possible"] * 100, 1)

    return {
        "total_score": total_score,
        "max_score": max_score,
        "percentage": percentage,
        "grade": grade,
        "category_breakdown": breakdown,
        "checker_results": checker_results,
    }
