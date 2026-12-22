"""
Category-wise financial analysis (kept separate for income and expense).
"""

from __future__ import annotations

import pandas as pd

from src.utils import safe_divide


def category_summary(df: pd.DataFrame, transaction_type: str) -> pd.DataFrame:
    """Aggregate one transaction type by category.

    Returns columns: category, total, count, avg, min, max, share_pct.
    share_pct is the category's share of that type's total (0 when total 0).
    """
    subset = df[df["transaction_type"] == transaction_type]
    if subset.empty:
        return pd.DataFrame(columns=["category", "total", "count", "avg",
                                     "min", "max", "share_pct"])
    summary = (
        subset.groupby("category")["amount"]
        .agg(total="sum", count="count", avg="mean", min="min", max="max")
        .reset_index()
        .sort_values("total", ascending=False)
    )
    grand_total = summary["total"].sum()
    summary["share_pct"] = summary["total"].apply(
        lambda t: round(safe_divide(t, grand_total) * 100, 1) or 0.0
    )
    for col in ("total", "avg", "min", "max"):
        summary[col] = summary[col].round(2)
    return summary.reset_index(drop=True)


def expense_category_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Category summary for expenses only."""
    return category_summary(df, "Expense")


def income_category_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Category summary for income only."""
    return category_summary(df, "Income")


def category_monthly_pivot(df: pd.DataFrame, transaction_type: str) -> pd.DataFrame:
    """Pivot table: rows = category, columns = year_month, values = total."""
    subset = df[df["transaction_type"] == transaction_type]
    if subset.empty:
        return pd.DataFrame()
    pivot = subset.pivot_table(
        index="category", columns="year_month", values="amount",
        aggfunc="sum", fill_value=0,
    )
    return pivot.sort_index(axis=1)


def top_categories(df: pd.DataFrame, transaction_type: str, n: int = 5) -> pd.DataFrame:
    """Top-n categories for a transaction type by total amount."""
    summary = category_summary(df, transaction_type)
    return summary.head(n)


def largest_expense_category(df: pd.DataFrame) -> dict | None:
    """The single biggest expense category in the current selection."""
    summary = expense_category_summary(df)
    if summary.empty:
        return None
    row = summary.iloc[0]
    return {
        "category": row["category"],
        "total": float(row["total"]),
        "share_pct": float(row["share_pct"]),
        "count": int(row["count"]),
    }
