"""
Core financial metrics.

Sign convention: amounts are positive; transaction_type separates income
from expense. Net cash flow = total income - total expenses for the
selected period. It is NOT an account balance (no opening balance is
tracked) - the UI documents this explicitly.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.utils import safe_divide


def financial_totals(df: pd.DataFrame) -> dict:
    """KPI totals for a filtered transactions DataFrame.

    Returns dict with total_income, total_expense, net_cash_flow,
    savings_rate (None when income is zero), transaction_count,
    avg_transaction, largest_expense (dict or None),
    smallest/largest amounts.
    """
    if df.empty:
        return {
            "total_income": 0.0,
            "total_expense": 0.0,
            "net_cash_flow": 0.0,
            "savings_rate": None,
            "transaction_count": 0,
            "avg_transaction": None,
            "largest_expense": None,
            "income_count": 0,
            "expense_count": 0,
        }

    income = df.loc[df["transaction_type"] == "Income", "amount"].sum()
    expense = df.loc[df["transaction_type"] == "Expense", "amount"].sum()
    savings_rate = safe_divide(income - expense, income)
    savings_rate = None if savings_rate is None else savings_rate * 100

    expense_rows = df[df["transaction_type"] == "Expense"]
    largest = None
    if not expense_rows.empty:
        idx = expense_rows["amount"].idxmax()
        row = expense_rows.loc[idx]
        largest = {
            "amount": float(row["amount"]),
            "description": row["description"],
            "category": row["category"],
            "date": pd.Timestamp(row["date"]).strftime("%d %b %Y"),
        }

    return {
        "total_income": round(float(income), 2),
        "total_expense": round(float(expense), 2),
        "net_cash_flow": round(float(income - expense), 2),
        "savings_rate": None if savings_rate is None else round(savings_rate, 1),
        "transaction_count": int(len(df)),
        "avg_transaction": round(float(df["amount"].mean()), 2),
        "largest_expense": largest,
        "income_count": int((df["transaction_type"] == "Income").sum()),
        "expense_count": int((df["transaction_type"] == "Expense").sum()),
    }


def monthly_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Per-month income / expense / net / savings-rate table."""
    if df.empty:
        return pd.DataFrame(
            columns=["year_month", "income", "expense", "net_cash_flow",
                     "savings_rate", "transaction_count"]
        )
    income = (
        df[df["transaction_type"] == "Income"]
        .groupby("year_month")["amount"].sum()
        .rename("income")
    )
    expense = (
        df[df["transaction_type"] == "Expense"]
        .groupby("year_month")["amount"].sum()
        .rename("expense")
    )
    counts = df.groupby("year_month")["amount"].count().rename("transaction_count")
    summary = pd.concat([income, expense, counts], axis=1).fillna(0.0)
    summary = summary.sort_index().reset_index()
    summary["income"] = summary["income"].round(2)
    summary["expense"] = summary["expense"].round(2)
    summary["net_cash_flow"] = (summary["income"] - summary["expense"]).round(2)
    summary["savings_rate"] = np.where(
        summary["income"] > 0,
        (summary["net_cash_flow"] / summary["income"] * 100).round(1),
        np.nan,
    )
    # Consistent column order for reports and tables
    summary = summary[
        ["year_month", "income", "expense", "net_cash_flow",
         "savings_rate", "transaction_count"]
    ]
    return summary


def month_over_month_change(summary: pd.DataFrame) -> pd.DataFrame:
    """Add month-over-month % change columns to a monthly summary."""
    out = summary.copy()
    if out.empty:
        for col in ("income_change_pct", "expense_change_pct"):
            out[col] = pd.Series(dtype="float64")
        return out
    out["income_change_pct"] = (
        out["income"].pct_change() * 100
    ).replace([np.inf, -np.inf], np.nan).round(1)
    out["expense_change_pct"] = (
        out["expense"].pct_change() * 100
    ).replace([np.inf, -np.inf], np.nan).round(1)
    return out


def yearly_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Per-year income / expense / net totals."""
    if df.empty:
        return pd.DataFrame(columns=["year", "income", "expense",
                                     "net_cash_flow", "savings_rate"])
    income = (
        df[df["transaction_type"] == "Income"]
        .groupby("year")["amount"].sum().rename("income")
    )
    expense = (
        df[df["transaction_type"] == "Expense"]
        .groupby("year")["amount"].sum().rename("expense")
    )
    summary = pd.concat([income, expense], axis=1).fillna(0.0).reset_index()
    summary["net_cash_flow"] = summary["income"] - summary["expense"]
    summary["savings_rate"] = np.where(
        summary["income"] > 0,
        (summary["net_cash_flow"] / summary["income"] * 100).round(1),
        np.nan,
    )
    return summary


def average_monthly_expense(df: pd.DataFrame) -> float | None:
    """Average expense per month across months present in the data."""
    if df.empty:
        return None
    expense_by_month = (
        df[df["transaction_type"] == "Expense"]
        .groupby("year_month")["amount"].sum()
    )
    if expense_by_month.empty:
        return None
    return round(float(expense_by_month.mean()), 2)


def average_expense_per_day(df: pd.DataFrame) -> float | None:
    """Average expense per calendar day within the period with expenses."""
    expenses = df[df["transaction_type"] == "Expense"]
    if expenses.empty:
        return None
    days = pd.to_datetime(expenses["date"]).dt.date.nunique()
    if days == 0:
        return None
    return round(float(expenses["amount"].sum()) / days, 2)
