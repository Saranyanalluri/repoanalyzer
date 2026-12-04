"""
charts.py — Plotly chart builders for the RepoReady dashboard.

These functions return ``go.Figure`` objects and never call ``st.plotly_chart``
directly — that is left to the caller so charts remain independently testable.
"""

from __future__ import annotations

import plotly.graph_objects as go


def score_gauge(score: int, max_score: int = 100) -> go.Figure:
    """Return a Plotly gauge chart displaying the overall health score.

    Parameters
    ----------
    score:
        The earned score (0–max_score).
    max_score:
        The maximum possible score (default 100).

    Returns
    -------
    go.Figure
        A Plotly figure with a single Indicator trace in gauge+number+delta mode.
    """
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=score,
            title={"text": "Health Score", "font": {"size": 18}},
            gauge={
                "axis": {"range": [0, max_score], "tickwidth": 1},
                "bar": {"color": "#3b82d4"},
                "steps": [
                    {"range": [0, 35],       "color": "#ef4444"},   # red
                    {"range": [35, 50],      "color": "#f97316"},   # orange
                    {"range": [50, 65],      "color": "#eab308"},   # yellow
                    {"range": [65, 80],      "color": "#86efac"},   # light green
                    {"range": [80, max_score], "color": "#22c55e"}, # green
                ],
                "threshold": {
                    "line": {"color": "#1f2328", "width": 3},
                    "thickness": 0.75,
                    "value": score,
                },
            },
        )
    )
    fig.update_layout(margin={"t": 60, "b": 20, "l": 20, "r": 20}, height=280)
    return fig


def category_bar_chart(category_breakdown: dict) -> go.Figure:
    """Return a horizontal Plotly bar chart of earned vs possible per category.

    Parameters
    ----------
    category_breakdown:
        The ``category_breakdown`` dict from :func:`scoring.scorer.calculate_score`.
        Keys are category names; values have ``earned`` and ``possible`` int fields.

    Returns
    -------
    go.Figure
        A Plotly figure with two horizontal bar traces (Earned and Possible).
    """
    categories = list(category_breakdown.keys())
    earned_vals = [category_breakdown[c]["earned"] for c in categories]
    possible_vals = [category_breakdown[c]["possible"] for c in categories]

    # Colour each earned bar by its ratio
    bar_colors = []
    for c in categories:
        poss = category_breakdown[c]["possible"]
        earn = category_breakdown[c]["earned"]
        ratio = earn / poss if poss > 0 else 0.0
        if ratio >= 0.80:
            bar_colors.append("#22c55e")   # green
        elif ratio >= 0.50:
            bar_colors.append("#f59e0b")   # amber
        else:
            bar_colors.append("#ef4444")   # red

    fig = go.Figure()

    # "Possible" bars rendered first so they appear behind "Earned"
    fig.add_trace(
        go.Bar(
            name="Possible",
            y=categories,
            x=possible_vals,
            orientation="h",
            marker_color="#e5e7eb",
            showlegend=True,
        )
    )

    fig.add_trace(
        go.Bar(
            name="Earned",
            y=categories,
            x=earned_vals,
            orientation="h",
            marker_color=bar_colors,
            showlegend=True,
        )
    )

    fig.update_layout(
        title="Score by Category",
        barmode="overlay",
        xaxis={"range": [0, max(possible_vals) if possible_vals else 1], "title": "Points"},
        yaxis={"title": ""},
        margin={"t": 50, "b": 40, "l": 160, "r": 20},
        height=320,
        legend={"orientation": "h", "y": -0.2},
    )
    return fig
