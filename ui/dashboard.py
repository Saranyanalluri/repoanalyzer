"""
dashboard.py — Main Streamlit layout for RepoReady.

This is the only module that imports and calls:
- GitHubClient / parse_repo_url
- All five checker functions
- calculate_score / generate_suggestions

Call ``render_dashboard()`` from app.py.
"""

from __future__ import annotations

import os

import streamlit as st
from dotenv import load_dotenv

from github_client.client import (
    AuthError,
    GitHubClientError,
    GitHubClient,
    RateLimitError,
    RepoNotFoundError,
    parse_repo_url,
)
from checkers.file_checker import check_readme, check_license, check_gitignore
from checkers.structure_checker import check_repo_structure
from checkers.test_checker import check_tests
from checkers.dependency_checker import check_dependencies
from checkers.secret_checker import check_secrets
from scoring.scorer import calculate_score
from scoring.suggestions import generate_suggestions
from ui.charts import score_gauge, category_bar_chart
from ui.components import (
    render_check_card,
    render_suggestions_panel,
    render_secrets_disclaimer,
    render_findings_table,
)

# Load .env once at module import time (silent if .env does not exist)
load_dotenv()


# ---------------------------------------------------------------------------
# Analysis pipeline — results stored in session_state, not cached, so the
# token is never handed to st.cache_data.
# ---------------------------------------------------------------------------


def _run_analysis(url: str, token: str | None) -> dict:
    """Run the full analysis pipeline for *url* using *token*.

    Parameters
    ----------
    url:
        A GitHub repository URL.
    token:
        Optional GitHub personal access token.  Never cached or logged.

    Returns
    -------
    dict
        ``score_data``  – dict returned by :func:`calculate_score`
        ``suggestions`` – list[str] returned by :func:`generate_suggestions`
        ``metadata``    – raw repo metadata dict from the GitHub API
        ``rate_limit``  – dict returned by :meth:`GitHubClient.get_rate_limit_status`
    """
    owner, repo = parse_repo_url(url)

    client = GitHubClient(token=token)
    metadata = client.get_repo_metadata(owner, repo)
    file_tree = client.get_file_tree(owner, repo)

    def get_content_fn(path: str) -> str | None:
        return client.get_file_content(owner, repo, path)

    # Run all checkers
    readme_result     = check_readme(file_tree, get_content_fn)
    license_result    = check_license(file_tree)
    gitignore_result  = check_gitignore(file_tree)
    structure_result  = check_repo_structure(file_tree, metadata)
    tests_result      = check_tests(file_tree)
    deps_result       = check_dependencies(file_tree)
    secrets_result    = check_secrets(file_tree, get_content_fn)

    all_results = [
        readme_result,
        license_result,
        gitignore_result,
        structure_result,
        tests_result,
        deps_result,
        secrets_result,
    ]

    score_data  = calculate_score(all_results)
    suggestions = generate_suggestions(all_results)

    # Rate-limit is a best-effort call — don't fail the whole analysis if it errors
    try:
        rate_limit = client.get_rate_limit_status()
    except GitHubClientError:
        rate_limit = None

    return {
        "score_data": score_data,
        "suggestions": suggestions,
        "metadata": metadata,
        "rate_limit": rate_limit,
    }


# ---------------------------------------------------------------------------
# Grade colour helper
# ---------------------------------------------------------------------------

_GRADE_COLORS = {
    "A": "#22c55e",
    "B": "#86efac",
    "C": "#eab308",
    "D": "#f97316",
    "F": "#ef4444",
}


def _grade_badge(grade: str) -> str:
    """Return an HTML span badge for a letter grade."""
    color = _GRADE_COLORS.get(grade, "#57606a")
    return (
        f'<span style="background:{color};color:#fff;padding:4px 14px;'
        f'border-radius:6px;font-size:1.3rem;font-weight:700;">{grade}</span>'
    )


# ---------------------------------------------------------------------------
# Main dashboard renderer
# ---------------------------------------------------------------------------


def render_dashboard() -> None:
    """Render the full RepoReady Streamlit dashboard.

    This function should be called once from ``app.py`` after
    ``st.set_page_config`` has been configured.
    """
    # ------------------------------------------------------------------
    # Sidebar
    # ------------------------------------------------------------------
    with st.sidebar:
        st.title("🔍 RepoReady")
        st.caption("GitHub Repository Health Checker")
        st.divider()

        token_input: str = st.text_input(
            "GitHub Personal Access Token (optional)",
            type="password",
            key="token_input",
            help=(
                "A personal access token raises the GitHub API rate limit from "
                "60 to 5,000 requests per hour. The token is used for this "
                "session only and is never stored or logged."
            ),
        )

        # Resolve the effective token: UI > .env > None
        env_token = os.getenv("GITHUB_TOKEN", "").strip() or None

        if token_input.strip():
            effective_token: str | None = token_input.strip()
            st.caption("🔑 Using token from UI")
        elif env_token:
            effective_token = env_token
            st.caption("🔑 Using token from .env")
        else:
            effective_token = None
            st.caption("⚡ No token — public rate limit applies (60 req/hr)")

        st.markdown(
            "[Get a GitHub token](https://github.com/settings/tokens)",
            unsafe_allow_html=False,
        )

        # Rate-limit status (shown after a successful analysis)
        result = st.session_state.get("analysis_result")
        if result and result.get("rate_limit"):
            rl = result["rate_limit"]
            st.divider()
            st.subheader("API Rate Limit")
            st.metric("Remaining calls", rl["remaining"], delta=None)
            st.caption(f"Resets at {rl['reset_human']}")

    # ------------------------------------------------------------------
    # Main area
    # ------------------------------------------------------------------
    st.header("🔍 RepoReady — GitHub Repository Health Checker")

    repo_url: str = st.text_input(
        "GitHub Repository URL",
        placeholder="https://github.com/owner/repo",
        key="repo_url",
    )

    analyze_clicked = st.button("Analyze Repository", type="primary")

    if analyze_clicked:
        url = repo_url.strip()
        if not url:
            st.error("Please enter a GitHub repository URL.")
            st.stop()
        else:
            with st.spinner("Analyzing repository…"):
                try:
                    analysis = _run_analysis(url, effective_token)
                    st.session_state["analysis_result"] = analysis
                    st.session_state["analyzed_url"] = url
                except ValueError:
                    st.session_state["analysis_result"] = None
                    st.error(
                        "⚠️ Invalid GitHub URL. "
                        "Please enter a URL like https://github.com/owner/repo"
                    )
                    st.stop()
                except RepoNotFoundError:
                    st.session_state["analysis_result"] = None
                    st.error(
                        "🔍 Repository not found. "
                        "The repository may not exist or may be private."
                    )
                    st.stop()
                except RateLimitError:
                    st.session_state["analysis_result"] = None
                    st.error(
                        "⏱️ GitHub API rate limit exceeded. "
                        "Add a Personal Access Token to get 5,000 requests/hour "
                        "instead of 60."
                    )
                    st.stop()
                except AuthError:
                    st.session_state["analysis_result"] = None
                    st.error(
                        "🔑 Authentication failed. "
                        "Check your GitHub Personal Access Token."
                    )
                    st.stop()
                except GitHubClientError as exc:
                    st.session_state["analysis_result"] = None
                    st.error(f"🌐 GitHub API error: {exc}")
                    st.stop()
                except Exception as exc:  # noqa: BLE001
                    st.session_state["analysis_result"] = None
                    st.error(f"❌ Unexpected error: {exc}")
                    st.stop()

    # ------------------------------------------------------------------
    # Results (shown when session_state has a result)
    # ------------------------------------------------------------------
    result = st.session_state.get("analysis_result")
    if result is None:
        return

    score_data  = result["score_data"]
    suggestions = result["suggestions"]
    analyzed_url = st.session_state.get("analyzed_url", "")

    st.caption(f"Results for: {analyzed_url}")

    # Score headline row
    total   = score_data["total_score"]
    maximum = score_data["max_score"]
    pct     = score_data["percentage"]
    grade   = score_data["grade"]

    col_score, col_grade, col_pct = st.columns([2, 1, 1])
    with col_score:
        st.metric("Health Score", f"{total} / {maximum}")
    with col_grade:
        st.markdown(f"**Grade**<br>{_grade_badge(grade)}", unsafe_allow_html=True)
    with col_pct:
        st.metric("Percentage", f"{pct}%")

    # Charts
    chart_col1, chart_col2 = st.columns(2)
    with chart_col1:
        st.plotly_chart(
            score_gauge(total, maximum),
            use_container_width=True,
        )
    with chart_col2:
        st.plotly_chart(
            category_bar_chart(score_data["category_breakdown"]),
            use_container_width=True,
        )

    st.divider()

    # Collect per-checker results by label for easy lookup
    checker_results: list[dict] = score_data["checker_results"]

    def _find(label: str) -> dict | None:
        for r in checker_results:
            if r["label"] == label:
                return r
        return None

    readme_result    = _find("README")
    license_result   = _find("LICENSE")
    gitignore_result = _find(".gitignore")
    structure_result = _find("Repository Structure")
    tests_result     = _find("Tests")
    deps_result      = _find("Dependency File")
    secrets_result   = _find("Secret Detection")

    # Tabbed results
    tab_overview, tab_docs, tab_structure, tab_testing, tab_deps, tab_security = st.tabs([
        "📋 Overview",
        "📄 Documentation",
        "🏗️ Structure",
        "🧪 Testing",
        "📦 Dependencies",
        "🔒 Security",
    ])

    with tab_overview:
        st.subheader("Score Summary")
        st.markdown(
            f"**{total}/{maximum} pts ({pct}%) — Grade {grade}**"
        )
        st.divider()
        st.subheader("Improvement Suggestions")
        render_suggestions_panel(suggestions)

    with tab_docs:
        st.subheader("Documentation Checks")
        if readme_result:
            render_check_card(readme_result)
        if license_result:
            render_check_card(license_result)
        if gitignore_result:
            render_check_card(gitignore_result)

    with tab_structure:
        st.subheader("Repository Structure")
        if structure_result:
            render_check_card(structure_result)

    with tab_testing:
        st.subheader("Testing")
        if tests_result:
            render_check_card(tests_result)

    with tab_deps:
        st.subheader("Dependency Management")
        if deps_result:
            render_check_card(deps_result)

    with tab_security:
        st.subheader("Security — Secret Detection")
        render_secrets_disclaimer()
        if secrets_result:
            # Render the check card without duplicating findings detail
            render_check_card(secrets_result)
            st.divider()
            st.subheader("Findings")
            render_findings_table(secrets_result.get("findings", []))
