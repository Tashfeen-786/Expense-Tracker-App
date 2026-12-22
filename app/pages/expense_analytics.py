"""
PAGE 4 - Expense Analytics.

Expense totals, category distribution, monthly trends with month-over-month
changes, highest spending categories and a category-vs-month heatmap.
"""

import pandas as pd
import streamlit as st

from src.analytics.category_analysis import (
    category_monthly_pivot,
    expense_category_summary,
)
from src.analytics.financial_metrics import (
    financial_totals,
    month_over_month_change,
    monthly_summary,
)
from src.config import format_currency
from src.utils import month_label

from app.components.charts import (
    C_EXPENSE,
    fig_category_bar,
    fig_category_donut,
    fig_category_month_heatmap,
    fig_monthly_trend,
    show_chart,
)
from app.components.ui import (
    empty_state,
    kpi_card,
    kpi_row,
    money,
    note,
    page_header,
)
from app.state import get_period_df


def run() -> None:
    df = get_period_df()
    page_header("🧾 Expense Analytics",
                "Category distribution, monthly trends and highest spending "
                "categories for the selected period.")

    if df.empty:
        empty_state("No transactions in the selected period.")
        return

    expense_df = df[df["transaction_type"] == "Expense"]
    if expense_df.empty:
        empty_state("No expense transactions in this period.",
                    "Record an expense to unlock expense analytics.")
        return

    totals = financial_totals(df)
    categories = expense_category_summary(df)
    largest = totals["largest_expense"]

    kpi_row([
        kpi_card("Total Expenses", money(totals["total_expense"]),
                 tone="expense", icon="🧾",
                 foot=f"{len(expense_df)} expense transactions"),
        kpi_card("Average Expense", money(expense_df["amount"].mean()),
                 tone="net", icon="📏"),
        kpi_card("Largest Single Expense",
                 money(largest["amount"]) if largest else "n/a",
                 tone="warning", icon="💸",
                 foot=(f"{largest['description'][:28]} ({largest['date']})"
                       if largest else "")),
        kpi_card("Top Category",
                 categories.iloc[0]["category"], tone="net", icon="🥇",
                 foot=f"{money(categories.iloc[0]['total'])} "
                      f"({categories.iloc[0]['share_pct']}%)"),
    ])

    # --- Category distribution ------------------------------------------------
    left, right = st.columns([1, 1.25], gap="large")
    with left:
        st.markdown("**Category distribution**")
        show_chart(fig_category_donut(categories),
                   "No expense data to plot.")
    with right:
        st.markdown("**Spending by category (₹)**")
        show_chart(fig_category_bar(categories.head(12), horizontal=True),
                   "No expense data to plot.")

    # --- Monthly trend + MoM table ---------------------------------------------
    st.markdown("**Monthly expense trend**")
    show_chart(
        fig_monthly_trend(monthly_summary(df), "expense", C_EXPENSE,
                          "Total Expenses by Month", "Expense"),
        "No expense data to plot.",
    )

    monthly = month_over_month_change(monthly_summary(df))
    mom = monthly[["year_month", "expense", "expense_change_pct"]].rename(
        columns={"year_month": "Month", "expense": "Expenses",
                 "expense_change_pct": "Change vs previous (%)"}
    )
    mom["Month"] = mom["Month"].apply(month_label)
    mom["Expenses"] = [format_currency(v) for v in mom["Expenses"]]
    st.markdown("**Month-over-month expense change**")
    st.dataframe(mom, width='stretch', hide_index=True)

    # --- Category detail table ---------------------------------------------------
    st.markdown("**Category detail**")
    detail = categories.copy()
    detail_out = pd.DataFrame({
        "Category": detail["category"],
        "Total": [format_currency(v) for v in detail["total"]],
        "Transactions": detail["count"].astype(int),
        "Average": [format_currency(v) for v in detail["avg"]],
        "Largest": [format_currency(v) for v in detail["max"]],
        "Share": [f"{v}%" for v in detail["share_pct"]],
    })
    st.dataframe(detail_out, width='stretch', hide_index=True)

    # --- Heatmap ---------------------------------------------------------------------
    st.markdown("**Category × month heatmap**")
    pivot = category_monthly_pivot(df, "Expense")
    if pivot.empty:
        note("Not enough data for the heatmap yet.", "info")
    else:
        show_chart(fig_category_month_heatmap(pivot), "No data.")
