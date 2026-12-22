"""
PAGE 9 - Reports.

Generates the full report set (monthly summary, category expenses, income,
budget, transaction summary, Excel workbook and a multi-section PDF) from
the actual stored transactions, saves them under outputs/reports/ and
offers browser downloads.
"""

import pandas as pd
import streamlit as st

from src.budgets.budget_manager import BudgetManager
from src.insights.engine import generate_insights
from src.reports.report_generator import (
    budget_report,
    category_expense_report,
    generate_pdf_report,
    income_report,
    monthly_financial_summary_report,
    save_report_csv,
    save_report_excel,
    save_report_text,
    transaction_summary_text,
)
from src.config import REPORT_DIR, format_currency
from src.utils import month_label

from app.components.ui import empty_state, note, page_header, section_header
from app.state import get_period_df


def _download_card(label: str, data: bytes, filename: str, mime: str) -> None:
    st.download_button(label, data=data, file_name=filename, mime=mime,
                       width='stretch')


def run() -> None:
    user = st.session_state["user"]
    df = get_period_df()
    page_header("📑 Reports",
                "Generate financial reports from your stored transactions. "
                "Files are also saved under outputs/reports/.")

    if df.empty:
        empty_state("No transactions in the selected period.",
                    "Reports are generated from real stored data only.")
        return

    budgets = BudgetManager()
    months = budgets.budget_months(user["id"])
    budget_status = (budgets.budget_status(user["id"], months[0], df)
                     if months else None)
    insights = generate_insights(df, budget_status)

    # Build all report DataFrames once
    monthly = monthly_financial_summary_report(df)
    category = category_expense_report(df)
    income = income_report(df)
    budget = budget_report(budget_status) if budget_status is not None else None
    summary_text = transaction_summary_text(df)

    section_header("1 · Monthly financial summary")
    display = monthly.copy()
    for col in ("income", "expense", "net_cash_flow"):
        display[col] = [format_currency(v) for v in display[col]]
    display["savings_rate"] = display["savings_rate"].apply(
        lambda v: f"{v}%" if pd.notna(v) else "n/a")
    st.dataframe(display, width='stretch', hide_index=True)
    _download_card("⬇️ Monthly summary (CSV)",
                   monthly.to_csv(index=False).encode("utf-8"),
                   "monthly_financial_summary.csv", "text/csv")

    section_header("2 · Category-wise expense report")
    cat_display = category.copy()
    for col in ("total", "avg", "min", "max"):
        if col in cat_display.columns:
            cat_display[col] = [format_currency(v) for v in cat_display[col]]
    st.dataframe(cat_display, width='stretch', hide_index=True)
    _download_card("⬇️ Category expense report (CSV)",
                   category.to_csv(index=False).encode("utf-8"),
                   "category_expense_report.csv", "text/csv")

    section_header("3 · Income report")
    inc_display = income.copy()
    for col in ("total", "avg", "min", "max"):
        if col in inc_display.columns:
            inc_display[col] = [format_currency(v) for v in inc_display[col]]
    st.dataframe(inc_display, width='stretch', hide_index=True)
    _download_card("⬇️ Income report (CSV)",
                   income.to_csv(index=False).encode("utf-8"),
                   "income_report.csv", "text/csv")

    section_header("4 · Budget report")
    if budget is None or budget.empty:
        st.info("No budgets defined yet - create budgets to unlock this "
                "report.")
    else:
        b_display = budget.copy()
        for col in ("budget_amount", "spent", "remaining"):
            b_display[col] = [format_currency(v) for v in b_display[col]]
        b_display["percent_used"] = b_display["percent_used"].apply(
            lambda v: f"{v}%" if pd.notna(v) else "n/a")
        st.dataframe(b_display, width='stretch', hide_index=True)
        _download_card("⬇️ Budget report (CSV)",
                       budget.to_csv(index=False).encode("utf-8"),
                       "budget_report.csv", "text/csv")

    section_header("5 · Transaction summary")
    with st.expander("👁️ Preview summary text"):
        st.code(summary_text, language="text")
    _download_card("⬇️ Transaction summary (TXT)",
                   summary_text.encode("utf-8"),
                   "transaction_summary.txt", "text/plain")

    section_header("6 · Full report pack")
    st.caption("Everything above combined into an Excel workbook, plus a "
               "multi-section PDF report with insights.")
    c1, c2 = st.columns(2)
    with c1:
        if st.button("📦 Generate Excel workbook", width='stretch'):
            path = save_report_excel(
                {
                    "Monthly Summary": monthly,
                    "Category Expenses": category,
                    "Income Report": income,
                    **({"Budget Report": budget} if budget is not None else {}),
                },
                f"financial_reports_{pd.Timestamp.now():%Y%m%d_%H%M%S}.xlsx",
            )
            st.session_state["excel_path"] = str(path)
            st.toast(f"Workbook saved: {path.name}", icon="✅")
        if st.session_state.get("excel_path"):
            path = st.session_state["excel_path"]
            _download_card(
                "⬇️ Download Excel workbook",
                open(path, "rb").read(), path.split("/")[-1],
                "application/vnd.openxmlformats-officedocument"
                ".spreadsheetml.sheet",
            )
    with c2:
        if st.button("📄 Generate PDF report", type="primary",
                     width='stretch'):
            path = generate_pdf_report(
                df, budget_status, insights, user["display_name"],
            )
            st.session_state["pdf_path"] = str(path)
            st.toast(f"PDF report saved: {path.name}", icon="✅")
        if st.session_state.get("pdf_path"):
            path = st.session_state["pdf_path"]
            _download_card("⬇️ Download PDF report", open(path, "rb").read(),
                           path.split("/")[-1], "application/pdf")

    note(
        "Reports are also saved on disk under <code>outputs/reports/</code>. "
        "All amounts in ₹ (INR). Net cash flow is a period calculation, "
        "not an account balance.", "info",
    )
