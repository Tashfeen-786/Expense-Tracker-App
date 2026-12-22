"""
PAGE 6 - Spending Patterns.

Weekly and weekday behaviour, weekend vs weekday comparison, payment-method
patterns, transaction frequency, day-of-month profile and recurring
payments detected from the user's own history.
"""

import pandas as pd
import streamlit as st

from src.analytics.financial_metrics import (
    average_expense_per_day,
    financial_totals,
)
from src.analytics.patterns import (
    day_of_month_pattern,
    detect_recurring_payments,
    most_used_payment_method,
    payment_method_summary,
    transaction_frequency,
    weekend_vs_weekday,
    weekday_pattern,
)
from src.config import format_currency

from app.components.charts import (
    fig_day_of_month,
    fig_payment_methods,
    fig_transaction_frequency,
    fig_weekday_pattern,
    show_chart,
)
from app.components.ui import (
    empty_state,
    kpi_card,
    kpi_row,
    money,
    page_header,
    section_header,
)
from app.state import get_period_df


def run() -> None:
    df = get_period_df()
    page_header("📈 Spending Patterns",
                "How, when and with what you spend - computed from the "
                "selected period's transactions.")

    if df.empty:
        empty_state("No transactions in the selected period.")
        return
    expenses = df[df["transaction_type"] == "Expense"]
    if expenses.empty:
        empty_state("No expense transactions in this period.")
        return

    totals = financial_totals(df)
    weekend = weekend_vs_weekday(expenses)
    payment = most_used_payment_method(expenses)

    kpi_row([
        kpi_card("Avg expense / transaction",
                 money(expenses["amount"].mean()), tone="net", icon="📏"),
        kpi_card("Avg expense / active day",
                 money(average_expense_per_day(df)) if
                 average_expense_per_day(df) else "n/a",
                 tone="net", icon="📅"),
        kpi_card("Weekend share of spending",
                 f"{weekend['weekend_share_pct']}%", tone="warning",
                 icon="🎉",
                 foot=f"{money(weekend['weekend_total'])} on weekends"),
        kpi_card("Most-used payment method",
                 payment["method"] if payment else "n/a",
                 tone="rate", icon="💳",
                 foot=(f"{payment['count']} transactions "
                       f"({payment['share_pct']}%)" if payment else "")),
    ])

    # --- Weekday patterns --------------------------------------------------------
    left, right = st.columns([1.35, 1], gap="large")
    with left:
        section_header("Expenses by weekday")
        show_chart(fig_weekday_pattern(weekday_pattern(expenses)),
                   "No expense data.")
    with right:
        section_header("Average expense by day of month")
        show_chart(fig_day_of_month(day_of_month_pattern(expenses)),
                   "No expense data.")

    # --- Payment methods ------------------------------------------------------------
    section_header("Payment method patterns")
    left, right = st.columns([1.2, 1], gap="large")
    with left:
        show_chart(fig_payment_methods(payment_method_summary(expenses)),
                   "No expense data.")
    with right:
        summary = payment_method_summary(expenses)
        table = pd.DataFrame({
            "Method": summary["payment_method"],
            "Transactions": summary["count"].astype(int),
            "Expense total": [format_currency(v) for v in
                              summary["expense_total"]],
        })
        st.dataframe(table, width='stretch', hide_index=True)

    # --- Frequency -----------------------------------------------------------------------
    section_header("Transaction frequency per month")
    show_chart(fig_transaction_frequency(transaction_frequency(expenses)),
               "No expense data.")

    # --- Recurring payments -----------------------------------------------------------------
    section_header("Likely recurring payments")
    recurring = detect_recurring_payments(df)
    if recurring.empty:
        empty_state(
            "No recurring pattern detected.",
            "Recurring detection needs the same description+category in at "
            "least 3 different months with stable amounts.",
        )
    else:
        table = pd.DataFrame({
            "Description": recurring["description"],
            "Category": recurring["category"],
            "Months seen": recurring["months_seen"].astype(int),
            "Typical amount": [format_currency(v) for v in
                               recurring["median_amount"]],
            "Total paid": [format_currency(v) for v in recurring["total_paid"]],
            "Last paid": recurring["last_paid_on"],
        })
        st.dataframe(table, width='stretch', hide_index=True)
        st.caption(
            "Detection rule: same description + category appearing in ≥3 "
            "distinct months with amounts stable within ±20%. "
            "'Likely recurring' is a heuristic, not a guarantee."
        )
