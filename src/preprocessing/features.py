"""
Financial feature engineering.

Adds analytical time/flag features to a cleaned transactions DataFrame and
keeps income/expense maths strictly separate via a consistent sign
convention: entered amounts are always positive; transaction_type decides
whether a value adds to income or to expenses. A signed_amount column
(Income = +amount, Expense = -amount) is provided for net-flow charts.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

FEATURE_COLUMNS = [
    "year", "month", "month_name", "year_month", "weekday",
    "day_of_month", "is_income", "is_expense", "signed_amount",
]


def add_time_features(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy of df enriched with analytical features."""
    out = df.copy()
    if out.empty:
        for col in FEATURE_COLUMNS:
            out[col] = pd.Series(dtype="float64")
        return out

    dates = pd.to_datetime(out["date"])
    out["year"] = dates.dt.year
    out["month"] = dates.dt.month
    out["month_name"] = dates.dt.strftime("%b")
    out["year_month"] = dates.dt.strftime("%Y-%m")
    out["weekday"] = dates.dt.day_name()
    out["day_of_month"] = dates.dt.day
    out["is_income"] = (out["transaction_type"] == "Income").astype(int)
    out["is_expense"] = (out["transaction_type"] == "Expense").astype(int)
    out["signed_amount"] = np.where(
        out["transaction_type"] == "Income", out["amount"], -out["amount"]
    )
    return out


def monthly_period_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate transactions per month.

    Returns one row per year_month with:
    income, expense, net_cash_flow, savings_rate (%), transaction_count.
    Savings rate is None for months with zero income (handled safely).
    """
    if df.empty:
        return pd.DataFrame(
            columns=["year_month", "income", "expense", "net_cash_flow",
                     "savings_rate", "transaction_count"]
        )
    grouped = df.groupby("year_month").agg(
        income=("amount", lambda s: s[df.loc[s.index, "transaction_type"] == "Income"].sum()),
        expense=("amount", lambda s: s[df.loc[s.index, "transaction_type"] == "Expense"].sum()),
        transaction_count=("amount", "count"),
    )
    grouped["net_cash_flow"] = grouped["income"] - grouped["expense"]
    grouped["savings_rate"] = np.where(
        grouped["income"] > 0,
        (grouped["net_cash_flow"] / grouped["income"]) * 100,
        np.nan,
    )
    grouped = grouped.reset_index().sort_values("year_month")
    return grouped
