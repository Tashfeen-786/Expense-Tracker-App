"""
PAGE 7 - Financial Insights.

Every insight is rule-based and computed from the user's actual stored
transactions, with its calculation basis shown. Includes unusual
transactions for user review and transparent data-based recommendations
(with an explicit not-financial-advice disclaimer).
"""

import pandas as pd
import streamlit as st

from src.budgets.budget_manager import BudgetManager
from src.insights.engine import (
    budget_recommendations,
    generate_insights,
    savings_rate_summary,
)
from src.analytics.patterns import detect_recurring_payments, unusual_expenses
from src.config import format_currency

from app.components.ui import (
    empty_state,
    insight_card,
    kpi_card,
    kpi_row,
    money,
    note,
    page_header,
    section_header,
)
from app.state import get_period_df


def run() -> None:
    user = st.session_state["user"]
    df = get_period_df()
    page_header("🔍 Financial Insights",
                "Transparent, rule-based findings from your own data. Every "
                "insight shows exactly how it was calculated.")

    if df.empty:
        empty_state("No transactions in the selected period.")
        return

    # Budget context (latest month with budgets)
    budgets = BudgetManager()
    months = budgets.budget_months(user["id"])
    budget_status = None
    if months and not df.empty:
        budget_status = budgets.budget_status(user["id"], months[0], df)

    insights = generate_insights(df, budget_status)

    # --- Savings-rate summary ------------------------------------------------------
    savings = savings_rate_summary(df)
    section_header("Savings-rate summary")
    kpi_row([
        kpi_card("Total income", money(savings["total_income"]),
                 tone="income", icon="💰"),
        kpi_card("Total expenses", money(savings["total_expense"]),
                 tone="expense", icon="🧾"),
        kpi_card("Net cash flow", money(savings["net_cash_flow"]),
                 tone="net", icon="⚖️"),
        kpi_card("Savings rate",
                 f"{savings['savings_rate']}%"
                 if savings["savings_rate"] is not None else "n/a",
                 tone="rate", icon="🏦",
                 foot="n/a when there is no income in the period"),
    ])

    # --- Insight cards ---------------------------------------------------------------
    section_header("All insights")
    for ins in insights:
        st.markdown(insight_card(
            ins["icon"], ins["title"], ins["detail"], ins["basis"],
            ins["tone"],
        ), unsafe_allow_html=True)

    # --- Unusual transactions (for review, never labelled as fraud) ---------------
    section_header("Transactions worth reviewing")
    unusual = unusual_expenses(df)
    if unusual.empty:
        st.info("No transactions stand far outside their category's usual "
                "range in this period.")
    else:
        table = pd.DataFrame({
            "Date": unusual["date"],
            "Description": unusual["description"],
            "Category": unusual["category"],
            "Amount": [format_currency(v) for v in unusual["amount"]],
            "Category average": [format_currency(v) for v in
                                 unusual["category_avg"]],
        })
        st.dataframe(table, width='stretch', hide_index=True)
        note(
            "These transactions are far above their category's typical "
            "amount (more than 2 standard deviations from the category "
            "average). They are listed for YOUR review only - the app does "
            "not label any transaction as fraud or unauthorised.", "warn",
        )

    # --- Recurring -----------------------------------------------------------------
    section_header("Recurring payments detected")
    recurring = detect_recurring_payments(df)
    if recurring.empty:
        st.info("No recurring pattern detected with the current data "
                "(needs ≥3 months of similar transactions).")
    else:
        table = pd.DataFrame({
            "Description": recurring["description"],
            "Category": recurring["category"],
            "Months": recurring["months_seen"].astype(int),
            "Typical amount": [format_currency(v) for v in
                               recurring["median_amount"]],
            "Total paid": [format_currency(v) for v in recurring["total_paid"]],
        })
        st.dataframe(table, width='stretch', hide_index=True)

    # --- Recommendations -------------------------------------------------------------
    section_header("Data-based recommendations")
    for rec in budget_recommendations(df, budget_status):
        st.markdown(
            f"<div class='insight-card tone-neutral'>"
            f"<div class='insight-detail'>{rec['icon']} {rec['text']}</div>"
            f"</div>",
            unsafe_allow_html=True,
        )
