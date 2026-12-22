"""
PAGE 1 - Overview Dashboard.

KPI cards (income, expenses, net cash flow, savings rate), monthly budget
status, income vs expense chart, category breakdown, recent transactions
and the most important insights - all computed from the stored
transactions of the selected period.
"""

import pandas as pd
import streamlit as st

from src.analytics.category_analysis import expense_category_summary
from src.analytics.financial_metrics import financial_totals, monthly_summary
from src.budgets.budget_manager import BudgetManager
from src.config import format_currency
from src.insights.engine import generate_insights
from src.utils import month_label

from app.components.charts import (
    fig_category_bar,
    fig_category_donut,
    fig_income_vs_expense,
    show_chart,
)
from app.components.ui import (
    empty_state,
    insight_card,
    kpi_card,
    kpi_row,
    money,
    note,
    page_header,
    section_header,
    status_chip,
)
from app.state import get_period_df, period_label


def _budget_strip(user_id: int, df: pd.DataFrame) -> None:
    """Compact overall-budget status for the latest month with budgets."""
    if df.empty:
        return
    budgets = BudgetManager()
    months = budgets.budget_months(user_id)
    if not months:
        return
    month = months[0]
    status = budgets.budget_status(user_id, month, df)
    overall = status[status["category"] == "All Categories"]
    if overall.empty:
        overall = status
    if overall.empty:
        return
    row = overall.iloc[0]
    pct = row["percent_used"]
    progress = 0 if pct is None else min(pct, 100) / 100
    st.markdown(
        f"**🎯 Monthly budget — {month_label(month)} · "
        f"All Categories:** {status_chip(row['status'])}",
        unsafe_allow_html=True,
    )
    if pct is not None:
        st.progress(progress, text=(
            f"{money(row['spent'])} spent of {money(row['budget_amount'])} "
            f"budget ({pct}% used, {money(row['remaining'])} remaining)"
        ))
    else:
        note("No expense transactions exist for this budget month yet, so "
             "no budget warning is shown.", "info")


def run() -> None:
    user = st.session_state["user"]
    df = get_period_df()

    page_header(
        "📊 Overview Dashboard",
        f"Period: {period_label()}",
    )

    if df.empty:
        empty_state(
            "No transactions in the selected period.",
            "Add transactions on the Transactions page or import a CSV/Excel "
            "file, then return here.",
        )
        return

    totals = financial_totals(df)

    # --- KPI row ---------------------------------------------------------
    savings_foot = ("of income kept as savings" if totals["savings_rate"]
                    is not None else "no income in period")
    kpi_row([
        kpi_card("Total Income", money(totals["total_income"]),
                 tone="income", icon="💰",
                 foot=f"{totals['income_count']} income transactions"),
        kpi_card("Total Expenses", money(totals["total_expense"]),
                 tone="expense", icon="🧾",
                 foot=f"{totals['expense_count']} expense transactions"),
        kpi_card("Net Cash Flow", money(totals["net_cash_flow"]),
                 tone="net", icon="⚖️",
                 foot="income − expenses (period flow, not a balance)"),
        kpi_card(
            "Savings Rate",
            f"{totals['savings_rate']}%" if totals["savings_rate"]
            is not None else "n/a",
            tone="rate", icon="🏦", foot=savings_foot,
        ),
    ])

    # --- Budget strip ------------------------------------------------------
    section_header("Monthly budget status")
    _budget_strip(user["id"], df)

    # --- Charts --------------------------------------------------------------
    left, right = st.columns([1.35, 1], gap="large")
    with left:
        section_header("Income vs Expenses by month")
        show_chart(
            fig_income_vs_expense(monthly_summary(df)),
            "Add income and expense transactions across at least one month.",
        )
    with right:
        section_header("Where the money went")
        cat_summary = expense_category_summary(df)
        show_chart(
            fig_category_donut(cat_summary),
            "No expense transactions in this period.",
        )

    section_header("Top expense categories")
    show_chart(
        fig_category_bar(cat_summary.head(10)),
        "No expense transactions in this period.",
    )

    # --- Recent transactions ---------------------------------------------------
    left, right = st.columns([1.35, 1], gap="large")
    with left:
        section_header("Recent transactions")
        recent = df.sort_values(["date", "transaction_id"],
                                ascending=[False, False]).head(8)
        display = pd.DataFrame({
            "Date": pd.to_datetime(recent["date"]).dt.strftime("%d %b %Y"),
            "Description": recent["description"],
            "Category": recent["category"],
            "Amount": [format_currency(v) for v in recent["amount"]],
            "Type": recent["transaction_type"],
            "Method": recent["payment_method"],
        })
        st.dataframe(display, width='stretch', hide_index=True)
    with right:
        section_header("Key insights")
        insights = generate_insights(df)
        for ins in insights[:5]:
            st.markdown(insight_card(
                ins["icon"], ins["title"], ins["detail"], ins["basis"],
                ins["tone"],
            ), unsafe_allow_html=True)

    note(
        "ℹ️ Net cash flow compares the income and expenses of the selected "
        "period. It is NOT an account balance — no opening balance is tracked.",
        "info",
    )
