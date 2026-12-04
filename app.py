"""
RepoReady — entry point.

Run with:
    streamlit run app.py
"""

import streamlit as st

st.set_page_config(
    page_title="RepoReady",
    page_icon="🔍",
    layout="wide",
)

from ui.dashboard import render_dashboard  # noqa: E402

render_dashboard()
