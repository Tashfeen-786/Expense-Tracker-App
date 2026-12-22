"""
Monthly income / expense trend analysis with period-safe comparisons.

For month-over-month comparisons we only compare comparable periods:
- If the selected period is one full month, compare it with the previous
  full month.
- If the selected period is partial (e.g. 10 days), compare those days
  with the SAME day range of the previous month, so the maths stays fair.
"""

from __future__ import annotations

import pandas as pd

from src.utils import previous_month_key, safe_divide


def monthly_expense_trend(df: pd.DataFrame) -> pd.DataFrame:
    """Monthly expense totals as a tidy DataFrame (year_month, expense)."""
    expenses = df[df["transaction_type"] == "Expense"]
    if expenses.empty:
        return pd.DataFrame(columns=["year_month", "expense"])
    trend = (
        expenses.groupby("year_month")["amount"].sum().round(2)
        .reset_index().sort_values("year_month")
        .rename(columns={"amount": "expense"})
    )
    return trend


def monthly_income_trend(df: pd.DataFrame) -> pd.DataFrame:
    """Monthly income totals as a tidy DataFrame (year_month, income)."""
    income = df[df["transaction_type"] == "Income"]
    if income.empty:
        return pd.DataFrame(columns=["year_month", "income"])
    trend = (
        income.groupby("year_month")["amount"].sum().round(2)
        .reset_index().sort_values("year_month")
        .rename(columns={"amount": "income"})
    )
    return trend


def highest_expense_month(df: pd.DataFrame) -> dict | None:
    """Month with the highest total expense in the current selection."""
    trend = monthly_expense_trend(df)
    if trend.empty:
        return None
    row = trend.loc[trend["expense"].idxmax()]
    return {"year_month": row["year_month"], "expense": float(row["expense"])}


def comparable_period_spend(df: pd.DataFrame) -> dict | None:
    """Compare the latest month of spending with its previous month.

    Fairness rules (stated transparently in the result):
    - The latest month is compared with the previous calendar month.
    - If the latest month looks PARTIAL (its last transaction is more than
      2 days before month end, suggesting the month is still ongoing), the
      same day-range of the previous month is used instead of its total.

    Returns dict {current_total, previous_total, change_pct, comparable}
    or None when there is not enough valid information to compare.
    """
    expenses = df[df["transaction_type"] == "Expense"]
    if expenses.empty:
        return None

    dates = pd.to_datetime(expenses["date"])
    end = dates.max()
    latest_key = f"{end.year:04d}-{end.month:02d}"
    prev_key = previous_month_key(latest_key)
    prev_year, prev_month = (int(x) for x in prev_key.split("-"))

    prev_mask = (dates.dt.year == prev_year) & (dates.dt.month == prev_month)
    if not prev_mask.any():
        return None  # no previous-month data; do not invent a comparison

    prev_expenses = expenses.loc[prev_mask]
    prev_dates = pd.to_datetime(prev_expenses["date"])

    # Is the latest month partial? (no activity near the month's end)
    month_end = pd.Timestamp(f"{latest_key}-01") + pd.offsets.MonthEnd(0)
    is_partial = (month_end - end).days > 2

    if is_partial:
        # Compare the same day-range within the previous month
        day_limit = end.day
        prev_slice = prev_dates[prev_dates.dt.day <= day_limit]
        prev_total = float(
            prev_expenses.loc[prev_slice.index, "amount"].sum()
        )
        basis = (
            f"{pd.Timestamp(f'{latest_key}-01').strftime('%d %b')}–"
            f"{end.strftime('%d %b %Y')} vs same days of "
            f"{pd.Timestamp(f'{prev_key}-01').strftime('%b %Y')}"
        )
    else:
        prev_total = float(prev_expenses["amount"].sum())
        basis = (
            f"{pd.Timestamp(f'{latest_key}-01').strftime('%b %Y')} vs "
            f"{pd.Timestamp(f'{prev_key}-01').strftime('%b %Y')} "
            "(full months)"
        )

    current_total = float(expenses.loc[dates.dt.strftime("%Y-%m") == latest_key,
                                       "amount"].sum())
    change = safe_divide(current_total - prev_total, prev_total)
    return {
        "current_total": round(current_total, 2),
        "previous_total": round(prev_total, 2),
        "change_pct": None if change is None else round(change * 100, 1),
        "comparable": basis,
    }
