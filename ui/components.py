"""
components.py — Reusable Streamlit rendering functions for the RepoReady dashboard.

All functions in this module call ``st.*`` functions directly and produce visible
Streamlit widgets. They are intentionally thin wrappers that keep dashboard.py clean.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from scoring.suggestions import format_deduction_reason


def render_check_card(result: dict) -> None:
    """Render a single checker result as a Streamlit expander.

    The expander label shows the status icon, the check label, and the
    earned/possible points.  Inside the expander the detail text, any
    deduction reason, and per-check suggestions are shown.

    Parameters
    ----------
    result:
        A standard checker result dict with keys ``passed``, ``label``,
        ``points_earned``, ``points_possible``, ``detail``, and ``suggestions``.
    """
    passed = result["passed"]
    earned = result["points_earned"]
    possible = result["points_possible"]

    if passed:
        icon = "✅"
    elif earned > 0:
        icon = "⚠️"
    else:
        icon = "❌"

    label = f"{icon} {result['label']} — {earned}/{possible} pts"

    with st.expander(label, expanded=False):
        st.write(result["detail"])

        if earned < possible:
            reason = format_deduction_reason(result)
            if reason:
                st.info(reason)

        for suggestion in result.get("suggestions", []):
            st.markdown(f"💡 {suggestion}")


def render_suggestions_panel(suggestions: list) -> None:
    """Render the full list of improvement suggestions.

    If the list is empty a success banner is shown instead.

    Parameters
    ----------
    suggestions:
        Ordered list of suggestion strings returned by
        :func:`scoring.suggestions.generate_suggestions`.
    """
    if not suggestions:
        st.success("✅ No improvements needed — this repository looks great!")
        return

    for i, suggestion in enumerate(suggestions, start=1):
        st.markdown(f"{i}. {suggestion}")


def render_secrets_disclaimer() -> None:
    """Render a heuristic-detection disclaimer warning banner."""
    st.warning(
        "⚠️ **Heuristic Detection Only** — Secret scanning uses regex patterns and "
        "may produce false positives. This is not a security audit. "
        "Never commit secrets to version control."
    )


def render_findings_table(findings: list) -> None:
    """Render secret-scan findings as a dataframe, or a success message if none.

    Parameters
    ----------
    findings:
        List of finding dicts, each with keys ``file``, ``line``, ``type``.
    """
    if not findings:
        st.success("No potential secrets detected.")
        return

    df = pd.DataFrame(findings, columns=["file", "line", "type"])
    df.columns = ["File", "Line", "Type"]
    st.dataframe(df, use_container_width=True)
    st.caption("Matched values are never stored or displayed.")
