"""
PAGE 5 - Budget Management.

Create, edit and delete monthly budgets (overall and per category),
configure alert thresholds, and monitor utilisation with clear statuses:
On Track / Approaching / Nearly Exhausted / Exceeded / No Data.
"""

import pandas as pd
import streamlit as st

from src.budgets.budget_manager import BudgetManager
from src.config import (
    BUDGET_ALL_CATEGORY,
    DEFAULT_APPROACHING_THRESHOLD,
    DEFAULT_WARNING_THRESHOLD,
    EXPENSE_CATEGORIES,
    format_currency,
)
from src.utils import ValidationError, month_label

from app.components.charts import fig_budget_vs_actual, show_chart
from app.components.ui import (
    empty_state,
    kpi_card,
    kpi_row,
    money,
    note,
    page_header,
    section_header,
    status_chip,
)
from app.state import get_period_df


def _render_budget_list(budgets: BudgetManager, user_id: int,
                        month: str, df) -> None:
    status = budgets.budget_status(user_id, month, df)
    if status.empty:
        empty_state(
            f"No budgets set for {month_label(month)}.",
            "Create one below to start tracking this month.",
        )
        return

    # Summary cards
    exceeded = int((status["status"] == "Exceeded").sum())
    approaching = int(
        (status["status"] == "Approaching").sum()
        + (status["status"] == "Nearly Exhausted").sum()
    )
    total_budget = float(status["budget_amount"].sum())
    total_spent = float(status["spent"].sum())
    kpi_row([
        kpi_card("Total budgeted", money(total_budget), tone="net", icon="🎯"),
        kpi_card("Total spent (scoped)", money(total_spent), tone="expense",
                 icon="🧾"),
        kpi_card("Budgets exceeded", str(exceeded), tone="expense",
                 icon="🚨"),
        kpi_card("Approaching limit", str(approaching), tone="warning",
                 icon="🔔"),
    ])

    st.markdown("")
    for _, row in status.iterrows():
        pct = row["percent_used"]
        with st.container(border=True):
            head_left, head_right = st.columns([3, 1.4])
            head_left.markdown(
                f"**{row['category']}** · {row['month_label']}"
            )
            head_right.markdown(status_chip(row["status"]),
                                unsafe_allow_html=True)
            if pct is not None:
                st.progress(min(pct, 100) / 100, text=(
                    f"{money(row['spent'])} of {money(row['budget_amount'])} "
                    f"({pct}% used) — {money(row['remaining'])} remaining"
                ))
            else:
                note("No expense transactions for this month/scope yet — "
                     "no warning is generated without data.", "info")
            del_col, _ = st.columns([1, 3])
            if del_col.button("🗑️ Delete this budget",
                              key=f"del_budget_{row['budget_id']}"):
                budgets.delete_budget(user_id, int(row["budget_id"]))
                st.toast(f"Budget for {row['category']} deleted.", icon="🗑️")
                st.rerun()

    st.markdown("**Budget vs actual**")
    show_chart(fig_budget_vs_actual(status), "No budgets to compare yet.")


def run() -> None:
    user = st.session_state["user"]
    user_id = user["id"]
    df = get_period_df()
    budgets = BudgetManager()

    page_header("🎯 Budget Management",
                "Set monthly budgets per category or overall, and monitor "
                "them against your actual recorded spending.")

    if df.empty:
        empty_state(
            "Budgets need transactions to compare against.",
            "Add or import transactions first, then set budgets here.",
        )

    # --- Month selection -------------------------------------------------------
    data_months = (sorted(df["year_month"].unique(), reverse=True)
                   if not df.empty else [])
    budget_months = budgets.budget_months(user_id)
    month_options = sorted(set(data_months) | set(budget_months),
                           reverse=True)
    if not month_options:
        empty_state("No months available yet.")
        return
    default_month = budget_months[0] if budget_months else month_options[0]
    month = st.selectbox(
        "Budget month", month_options,
        index=month_options.index(default_month),
        format_func=month_label,
    )

    left_col, right_col = st.columns([1.4, 1], gap="large")
    with left_col:
        section_header(f"Budgets for {month_label(month)}")
        _render_budget_list(budgets, user_id, month, df)

    with right_col:
        section_header("Create or update a budget")
        with st.form("budget_form"):
            category = st.selectbox(
                "Category",
                [BUDGET_ALL_CATEGORY] + EXPENSE_CATEGORIES,
                help="'All Categories' budgets cover every expense type.",
            )
            amount = st.number_input("Monthly budget amount (₹)",
                                     min_value=1.0, value=5000.0, step=500.0)
            submitted = st.form_submit_button("💾 Save budget",
                                              type="primary",
                                              width='stretch')
        if submitted:
            try:
                budgets.set_budget(user_id, month, category, float(amount))
                st.toast(
                    f"Budget saved: {category} = "
                    f"{format_currency(amount)} for {month_label(month)}.",
                    icon="✅",
                )
            except ValidationError as exc:
                st.error(f"⚠️ {exc}")

        section_header("Budget alert thresholds")
        thresholds = budgets.get_thresholds(user_id)
        st.caption(
            "Alerts trigger when spending crosses these percentages of the "
            "budget. Thresholds are configurable and stored per user."
        )
        with st.form("threshold_form"):
            approaching = st.slider(
                "🔔 Approaching budget (%)", 10, 99,
                int(thresholds["approaching"]),
                help="Shown as 'Approaching'.",
            )
            warning = st.slider(
                "⏳ Nearly exhausted (%)", 10, 100,
                int(thresholds["warning"]),
                help="Shown as 'Nearly Exhausted'. At 100% the status "
                     "becomes 'Exceeded'.",
            )
            saved = st.form_submit_button("💾 Save thresholds",
                                          width='stretch')
        if saved:
            try:
                budgets.set_thresholds(user_id, approaching, warning)
                st.toast("Alert thresholds updated.", icon="✅")
            except ValidationError as exc:
                st.error(f"⚠️ {exc}")

        note(
            "Budget statuses are calculated from your stored transactions "
            "for the selected month. They are informational - not "
            "professional financial advice.", "info",
        )
