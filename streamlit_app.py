"""Faultline · RAG Failure Diagnostics Clinic (Streamlit entry point).

Run locally:      streamlit run streamlit_app.py
Streamlit Cloud:  set the main file path to streamlit_app.py
"""

from __future__ import annotations

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

from app.ui.common import (  # noqa: E402
    init_state,
    inject_theme,
    render_nav,
    show_flash,
)
from app.ui.diagnose_page import render_diagnose  # noqa: E402
from app.ui.landing import render_landing  # noqa: E402
from app.ui.patterns_page import render_patterns  # noqa: E402
from app.ui.reports_page import render_reports  # noqa: E402
from app.ui.settings_page import render_settings  # noqa: E402

PAGES = ("home", "diagnose", "patterns", "reports", "settings")


def main() -> None:
    st.set_page_config(
        page_title="Faultline · RAG Failure Clinic",
        page_icon="🩺",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    inject_theme()
    init_state()

    page = str(st.session_state.get("page") or "home")
    if page not in PAGES:
        page = "home"

    render_nav(page)
    show_flash()

    if page == "diagnose":
        render_diagnose()
    elif page == "patterns":
        render_patterns()
    elif page == "reports":
        render_reports()
    elif page == "settings":
        render_settings()
    else:
        render_landing()


if __name__ == "__main__":
    main()
