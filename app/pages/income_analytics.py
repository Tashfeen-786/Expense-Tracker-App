"""
PAGE 3 - Income Analytics.

Income totals, sources, monthly trends, month-over-month comparisons and
the income transaction history for the selected period.
"""

import pandas as pd
import streamlit as st

from src.analytics.category_analysis import income_category_summary
from src.analytics.financial_metrics import (
    financial_totals,
    month_over_month_change,
    monthly_summary,
)
from src.config import format_currency
from src.utils import month_label

from app.components.charts import fig_income_sources, fig_monthly_trend, show_chart
from app.components.ui import empty_state, kpi_card, kpi_row, money, page_header
from app.state import get_period_df

C_INCOME = "#16a34a"


def run() -> None:
    df = get_period_df()
    page_header("💰 Income Analytics",
                "All figures from the selected period. Income and expense "
                "calculations are kept strictly separate.")

    if df.empty:
        empty_state("No transactions in the selected period.")
        return

    income_df = df[df["transaction_type"] == "Income"]
    totals = financial_totals(df)
    sources = income_category_summary(df)

    if income_df.empty:
        empty_state(
            "No income transactions in this period.",
            "Add income (Salary, Freelance, Business, Investments, Other) "
            "to unlock income analytics.",
        )
        return

    top_source = sources.iloc[0]
    kpi_row([
        kpi_card("Total Income", money(totals["total_income"]),
                 tone="income", icon="💰",
                 foot=f"{len(income_df)} income transactions"),
        kpi_card("Average per Income", money(income_df["amount"].mean()),
                 tone="net", icon="📏"),
        kpi_card("Top Income Source",
                 f"{top_source['category']}", tone="rate", icon="🥇",
                 foot=f"{money(top_source['total'])} "
                      f"({top_source['share_pct']}% of income)"),
        kpi_card("Income Months", str(income_df["year_month"].nunique()),
                 tone="net", icon="📅"),
    ])

    # --- Monthly income trend ----------------------------------------------
    monthly = monthly_summary(df)
    left, right = st.columns([1.35, 1], gap="large")
    with left:
        st.markdown("**Monthly income trend**")
        show_chart(
            fig_monthly_trend(monthly, "income", C_INCOME,
                              "Income by Month", "Income"),
            "No income data to plot.",
        )
    with right:
        st.markdown("**Income sources**")
        show_chart(fig_income_sources(sources), "No income data.")

    # --- Month-over-month comparison ---------------------------------------
    st.markdown("**Month-over-month income comparison**")
    compare = month_over_month_change(monthly)[
        ["year_month", "income", "income_change_pct", "transaction_count"]
    ]
    compare = compare.rename(columns={
        "year_month": "Month", "income": "Income",
        "income_change_pct": "Change vs previous month (%)",
        "transaction_count": "Transactions",
    })
    compare["Month"] = compare["Month"].apply(month_label)
    compare["Income"] = [format_currency(v) for v in compare["Income"]]
    st.dataframe(compare, width='stretch', hide_index=True)

    # --- Income history -------------------------------------------------------
    st.markdown("**Income transaction history**")
    history = pd.DataFrame({
        "Date": pd.to_datetime(income_df["date"]).dt.strftime("%d %b %Y"),
        "Description": income_df["description"],
        "Source": income_df["category"],
        "Amount": [format_currency(v) for v in income_df["amount"]],
        "Received via": income_df["payment_method"],
    }).sort_values("Date", ascending=False)
    st.dataframe(history, width='stretch', hide_index=True,
                 height=320)
