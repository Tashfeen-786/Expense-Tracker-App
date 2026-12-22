"""
Expense Tracker App - application entry point.

Run with:
    streamlit run app/main.py

Architecture: main.py handles authentication, the global period filter
and navigation. Each page (app/pages/) is a module with a run() function
that reads the shared filtered dataset from app/state.py and renders
charts/tables using components. All business logic lives in src/.
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st

from src.database.connection import init_db

# Initialise the database schema (safe to call on every start)
init_db()

st.set_page_config(
    page_title="Expense Tracker App",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded",
)

from app.auth import render_auth_screen, sign_out  # noqa: E402
from app.components.ui import apply_custom_css, footer  # noqa: E402
from app.pages import (  # noqa: E402
    budgets as budgets_page,
    expense_analytics,
    import_export,
    income_analytics,
    insights as insights_page,
    overview,
    project_info,
    reports as reports_page,
    spending_patterns,
    transactions as transactions_page,
)
from app.state import (  # noqa: E402
    all_transactions,
    current_user,
    data_bounds,
    has_data,
    init_period_filters,
    seed_sample_data,
)

apply_custom_css()

# ---------------------------------------------------------------------------
# AUTH GATE
# ---------------------------------------------------------------------------
if current_user() is None:
    render_auth_screen()
    st.stop()

# ---------------------------------------------------------------------------
# SIDEBAR (user info, global period filter, data tools)
# ---------------------------------------------------------------------------
user = current_user()
init_period_filters()

with st.sidebar:
    role = "Guest demo" if user["is_guest"] else "Registered user"
    st.markdown(
        f"""
        <div style='padding: 6px 4px 2px 4px;'>
          <div style='font-size:0.9rem; font-weight:700;'>👤 {user['display_name']}</div>
          <div style='font-size:0.75rem; opacity:0.75;'>@{user['username']} · {role}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.divider()

    bounds = data_bounds()
    if bounds:
        st.caption("📆 Analysis period")
        col1, col2 = st.columns(2)
        start = col1.date_input(
            "From", value=st.session_state["period_start"],
            min_value=bounds[0], max_value=bounds[1],
            key="period_start_input", label_visibility="collapsed",
        )
        end = col2.date_input(
            "To", value=st.session_state["period_end"],
            min_value=bounds[0], max_value=bounds[1],
            key="period_end_input", label_visibility="collapsed",
        )
        # Keep start/end consistent
        if start and end and start > end:
            st.warning("Start date is after end date - using start date.")
            end = start
        if start:
            st.session_state["period_start"] = start
        if end:
            st.session_state["period_end"] = end

    st.divider()
    if not has_data():
        st.caption("🧪 Your account has no transactions yet.")
        if st.button("📥 Load synthetic sample dataset",
                     width='stretch'):
            inserted = seed_sample_data(user["id"])
            if inserted:
                st.toast(f"Loaded {inserted} sample transactions.", icon="✅")
            else:
                st.error("Sample dataset file not found. Run "
                         "scripts/generate_dataset.py first.")
    else:
        st.caption(f"🧾 {len(all_transactions())} transactions stored")

    st.divider()
    if st.button("🚪 Sign out", width='stretch'):
        sign_out()
        st.rerun()

# ---------------------------------------------------------------------------
# NAVIGATION + PAGE RENDER
# ---------------------------------------------------------------------------
page = st.navigation(
    {
        "Analytics": [
            st.Page(overview.run, title="Overview Dashboard", icon="📊",
                    url_path="overview", default=True),
            st.Page(income_analytics.run, title="Income Analytics",
                    icon="💰", url_path="income-analytics"),
            st.Page(expense_analytics.run, title="Expense Analytics",
                    icon="🧾", url_path="expense-analytics"),
            st.Page(spending_patterns.run, title="Spending Patterns",
                    icon="📈", url_path="spending-patterns"),
            st.Page(insights_page.run, title="Financial Insights",
                    icon="🔍", url_path="financial-insights"),
        ],
        "Manage": [
            st.Page(transactions_page.run, title="Transactions",
                    icon="💳", url_path="transactions"),
            st.Page(budgets_page.run, title="Budget Management",
                    icon="🎯", url_path="budgets"),
            st.Page(import_export.run, title="Import & Export",
                    icon="📂", url_path="import-export"),
            st.Page(reports_page.run, title="Reports", icon="📑",
                    url_path="reports"),
            st.Page(project_info.run, title="Project Information",
                    icon="ℹ️", url_path="project-info"),
        ],
    }
)
page.run()

footer()
