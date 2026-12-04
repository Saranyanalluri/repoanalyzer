"""
Unit tests for scoring/scorer.py and scoring/suggestions.py.

Covers:
  - All-pass results (perfect score, grade A)
  - All-fail results (zero score, grade F)
  - Mixed results (partial credit, correct totals)
  - All five grade boundaries (A/B/C/D/F)
  - category_breakdown subtotals
  - Empty checker_results edge-case
  - generate_suggestions: empty when all pass, sorted, deduplicated
  - format_deduction_reason: empty string when no deduction, correct string otherwise
"""

import pytest
from scoring.scorer import calculate_score
from scoring.suggestions import generate_suggestions, format_deduction_reason


# ---------------------------------------------------------------------------
# Helpers / fixtures
# ---------------------------------------------------------------------------

def _result(label, category, earned, possible, detail="", passed=None, suggestions=None):
    """Build a minimal checker result dict."""
    if passed is None:
        passed = earned == possible
    return {
        "passed": passed,
        "label": label,
        "category": category,
        "detail": detail,
        "points_earned": earned,
        "points_possible": possible,
        "suggestions": suggestions or [],
    }


ALL_PASS_RESULTS = [
    _result("README", "Documentation", 15, 15, suggestions=["Expand README"]),
    _result("LICENSE", "Documentation", 8, 8),
    _result(".gitignore", "Documentation", 7, 7),
    _result("Repo structure", "Repository Structure", 20, 20),
    _result("Tests present", "Testing", 20, 20),
    _result("Dependency file", "Dependency Management", 15, 15),
    _result("No secrets", "Security", 20, 20),
]  # total 105 points (matches plan's category weights summed)

ALL_FAIL_RESULTS = [
    _result("README", "Documentation", 0, 15, detail="No README found",
            suggestions=["Add a README.md"]),
    _result("LICENSE", "Documentation", 0, 8, detail="No LICENSE found",
            suggestions=["Add a LICENSE file"]),
    _result(".gitignore", "Documentation", 0, 7, detail="No .gitignore found",
            suggestions=["Add a .gitignore"]),
    _result("Repo structure", "Repository Structure", 0, 20,
            detail="Flat structure", suggestions=["Organise into src/"]),
    _result("Tests present", "Testing", 0, 20, detail="No tests found",
            suggestions=["Add a tests/ directory"]),
    _result("Dependency file", "Dependency Management", 0, 15,
            detail="No dependency file", suggestions=["Add requirements.txt"]),
    _result("No secrets", "Security", 0, 20, detail="Secrets detected",
            suggestions=["Remove hardcoded secrets"]),
]  # total 0 out of 105


# ---------------------------------------------------------------------------
# calculate_score — basic cases
# ---------------------------------------------------------------------------

class TestCalculateScoreAllPass:
    def test_total_score_equals_max(self):
        result = calculate_score(ALL_PASS_RESULTS)
        assert result["total_score"] == result["max_score"]

    def test_percentage_is_100(self):
        result = calculate_score(ALL_PASS_RESULTS)
        assert result["percentage"] == 100.0

    def test_grade_is_A(self):
        result = calculate_score(ALL_PASS_RESULTS)
        assert result["grade"] == "A"

    def test_category_breakdown_earned_equals_possible(self):
        result = calculate_score(ALL_PASS_RESULTS)
        for cat, data in result["category_breakdown"].items():
            assert data["earned"] == data["possible"], (
                f"Category '{cat}': earned {data['earned']} != possible {data['possible']}"
            )

    def test_checker_results_unchanged(self):
        result = calculate_score(ALL_PASS_RESULTS)
        assert result["checker_results"] is ALL_PASS_RESULTS


class TestCalculateScoreAllFail:
    def test_total_score_is_zero(self):
        result = calculate_score(ALL_FAIL_RESULTS)
        assert result["total_score"] == 0

    def test_percentage_is_zero(self):
        result = calculate_score(ALL_FAIL_RESULTS)
        assert result["percentage"] == 0.0

    def test_grade_is_F(self):
        result = calculate_score(ALL_FAIL_RESULTS)
        assert result["grade"] == "F"

    def test_max_score_is_sum_of_possible(self):
        result = calculate_score(ALL_FAIL_RESULTS)
        expected = sum(r["points_possible"] for r in ALL_FAIL_RESULTS)
        assert result["max_score"] == expected


class TestCalculateScoreMixed:
    def setup_method(self):
        self.results = [
            _result("README", "Documentation", 10, 15),
            _result("LICENSE", "Documentation", 8, 8),
            _result("Tests present", "Testing", 0, 20),
            _result("Dependency file", "Dependency Management", 15, 15),
            _result("No secrets", "Security", 20, 20),
        ]

    def test_total_score(self):
        result = calculate_score(self.results)
        assert result["total_score"] == 10 + 8 + 0 + 15 + 20  # 53

    def test_max_score(self):
        result = calculate_score(self.results)
        assert result["max_score"] == 15 + 8 + 20 + 15 + 20  # 78

    def test_percentage(self):
        result = calculate_score(self.results)
        expected = round(53 / 78 * 100, 1)
        assert result["percentage"] == expected

    def test_grade_matches_percentage(self):
        result = calculate_score(self.results)
        # 53/78 ~ 67.9% → grade B
        assert result["grade"] == "B"


# ---------------------------------------------------------------------------
# Grade boundary tests
# ---------------------------------------------------------------------------

def _make_boundary_results(earned, possible):
    """Single checker result covering full percentage = earned/possible*100."""
    return [_result("check", "Testing", earned, possible)]


class TestGradeBoundaries:
    def test_exactly_80_percent_is_A(self):
        # 80 out of 100
        result = calculate_score(_make_boundary_results(80, 100))
        assert result["grade"] == "A"
        assert result["percentage"] == 80.0

    def test_exactly_65_percent_is_B(self):
        result = calculate_score(_make_boundary_results(65, 100))
        assert result["grade"] == "B"
        assert result["percentage"] == 65.0

    def test_exactly_50_percent_is_C(self):
        result = calculate_score(_make_boundary_results(50, 100))
        assert result["grade"] == "C"
        assert result["percentage"] == 50.0

    def test_exactly_35_percent_is_D(self):
        result = calculate_score(_make_boundary_results(35, 100))
        assert result["grade"] == "D"
        assert result["percentage"] == 35.0

    def test_34_percent_is_F(self):
        result = calculate_score(_make_boundary_results(34, 100))
        assert result["grade"] == "F"
        assert result["percentage"] == 34.0

    def test_79_percent_is_B(self):
        result = calculate_score(_make_boundary_results(79, 100))
        assert result["grade"] == "B"

    def test_64_percent_is_C(self):
        result = calculate_score(_make_boundary_results(64, 100))
        assert result["grade"] == "C"

    def test_49_percent_is_D(self):
        result = calculate_score(_make_boundary_results(49, 100))
        assert result["grade"] == "D"


# ---------------------------------------------------------------------------
# category_breakdown subtotals
# ---------------------------------------------------------------------------

class TestCategoryBreakdown:
    def setup_method(self):
        self.results = [
            _result("README", "Documentation", 10, 15),
            _result("LICENSE", "Documentation", 8, 8),
            _result(".gitignore", "Documentation", 0, 7),
            _result("Tests present", "Testing", 20, 20),
            _result("No secrets", "Security", 15, 20),
        ]

    def test_documentation_earned(self):
        breakdown = calculate_score(self.results)["category_breakdown"]
        assert breakdown["Documentation"]["earned"] == 18  # 10+8+0

    def test_documentation_possible(self):
        breakdown = calculate_score(self.results)["category_breakdown"]
        assert breakdown["Documentation"]["possible"] == 30  # 15+8+7

    def test_documentation_percentage(self):
        breakdown = calculate_score(self.results)["category_breakdown"]
        assert breakdown["Documentation"]["percentage"] == round(18 / 30 * 100, 1)

    def test_testing_earned_equals_possible(self):
        breakdown = calculate_score(self.results)["category_breakdown"]
        assert breakdown["Testing"]["earned"] == 20
        assert breakdown["Testing"]["possible"] == 20
        assert breakdown["Testing"]["percentage"] == 100.0

    def test_security_percentage(self):
        breakdown = calculate_score(self.results)["category_breakdown"]
        assert breakdown["Security"]["percentage"] == round(15 / 20 * 100, 1)

    def test_only_present_categories_are_in_breakdown(self):
        breakdown = calculate_score(self.results)["category_breakdown"]
        assert set(breakdown.keys()) == {"Documentation", "Testing", "Security"}


# ---------------------------------------------------------------------------
# Empty checker_results edge-case
# ---------------------------------------------------------------------------

class TestEmptyCheckerResults:
    def test_total_score_is_zero(self):
        result = calculate_score([])
        assert result["total_score"] == 0

    def test_max_score_is_zero(self):
        result = calculate_score([])
        assert result["max_score"] == 0

    def test_percentage_is_zero(self):
        result = calculate_score([])
        assert result["percentage"] == 0.0

    def test_grade_is_F(self):
        result = calculate_score([])
        assert result["grade"] == "F"

    def test_category_breakdown_is_empty(self):
        result = calculate_score([])
        assert result["category_breakdown"] == {}

    def test_checker_results_is_empty_list(self):
        result = calculate_score([])
        assert result["checker_results"] == []


# ---------------------------------------------------------------------------
# generate_suggestions
# ---------------------------------------------------------------------------

class TestGenerateSuggestions:
    def test_all_pass_returns_empty(self):
        assert generate_suggestions(ALL_PASS_RESULTS) == []

    def test_all_fail_returns_one_suggestion_per_checker(self):
        suggestions = generate_suggestions(ALL_FAIL_RESULTS)
        # Each checker contributed one suggestion — 7 total, all unique
        assert len(suggestions) == 7

    def test_sorted_by_descending_impact(self):
        results = [
            _result("low", "Testing", 18, 20, suggestions=["low impact fix"]),
            _result("high", "Documentation", 0, 15, suggestions=["high impact fix"]),
            _result("mid", "Security", 10, 20, suggestions=["mid impact fix"]),
        ]
        suggestions = generate_suggestions(results)
        assert suggestions[0] == "high impact fix"   # gap 15
        assert suggestions[1] == "mid impact fix"    # gap 10
        assert suggestions[2] == "low impact fix"    # gap 2

    def test_deduplication(self):
        """Same suggestion appearing in two checkers should appear only once."""
        results = [
            _result("check A", "Documentation", 0, 10,
                    suggestions=["Add a README.md"]),
            _result("check B", "Testing", 0, 5,
                    suggestions=["Add a README.md"]),
        ]
        suggestions = generate_suggestions(results)
        assert suggestions.count("Add a README.md") == 1

    def test_deduplication_preserves_first_occurrence_order(self):
        """When deduplicated, the higher-weight occurrence drives position."""
        results = [
            _result("high", "Documentation", 0, 20, suggestions=["shared tip", "unique high"]),
            _result("low", "Testing", 0, 5, suggestions=["shared tip", "unique low"]),
        ]
        suggestions = generate_suggestions(results)
        # "shared tip" has weight 20 from "high" checker — should come first
        assert suggestions[0] == "shared tip"
        assert "unique high" in suggestions
        assert "unique low" in suggestions
        # No duplicates
        assert len(suggestions) == len(set(suggestions))

    def test_partial_credit_included(self):
        """A checker with partial credit (not fully failed) still generates suggestions."""
        results = [
            _result("readme", "Documentation", 10, 15,
                    suggestions=["Expand your README"]),
        ]
        suggestions = generate_suggestions(results)
        assert suggestions == ["Expand your README"]

    def test_empty_input(self):
        assert generate_suggestions([]) == []


# ---------------------------------------------------------------------------
# format_deduction_reason
# ---------------------------------------------------------------------------

class TestFormatDeductionReason:
    def test_no_deduction_returns_empty_string(self):
        result = _result("README", "Documentation", 15, 15,
                         detail="README looks great")
        assert format_deduction_reason(result) == ""

    def test_full_deduction(self):
        result = _result("LICENSE", "Documentation", 0, 8,
                         detail="No LICENSE file found")
        assert format_deduction_reason(result) == "No LICENSE file found (+8 pts possible)"

    def test_partial_deduction(self):
        result = _result("README", "Documentation", 10, 15,
                         detail="README is too short")
        assert format_deduction_reason(result) == "README is too short (+5 pts possible)"

    def test_single_point_gap(self):
        result = _result("check", "Testing", 19, 20, detail="Missing docstrings")
        assert format_deduction_reason(result) == "Missing docstrings (+1 pts possible)"

    def test_zero_possible_zero_earned_is_no_deduction(self):
        """If both earned and possible are 0, gap is 0 → empty string."""
        result = _result("n/a", "Testing", 0, 0, detail="N/A")
        assert format_deduction_reason(result) == ""
