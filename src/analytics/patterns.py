"""
Spending-pattern analysis: weekday behaviour, payment methods,
transaction frequency and recurring-payment detection.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

WEEKDAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday",
                 "Friday", "Saturday", "Sunday"]


def weekday_pattern(df: pd.DataFrame, transaction_type: str = "Expense") -> pd.DataFrame:
    """Expense totals and counts per weekday, Monday-first order."""
    subset = df[df["transaction_type"] == transaction_type].copy()
    if subset.empty:
        return pd.DataFrame(columns=["weekday", "total", "count"])
    subset["weekday"] = pd.to_datetime(subset["date"]).dt.day_name()
    pattern = (
        subset.groupby("weekday")["amount"]
        .agg(total="sum", count="count")
        .reindex(WEEKDAY_ORDER)
        .dropna(how="all")
        .reset_index()
    )
    pattern["total"] = pattern["total"].fillna(0.0).round(2)
    pattern["count"] = pattern["count"].fillna(0).astype(int)
    return pattern


def weekend_vs_weekday(df: pd.DataFrame) -> dict:
    """Compare weekend (Sat+Sun) expenses with weekday expenses."""
    expenses = df[df["transaction_type"] == "Expense"].copy()
    if expenses.empty:
        return {"weekend_total": 0.0, "weekday_total": 0.0,
                "weekend_share_pct": 0.0, "weekend_days": 0}
    dates = pd.to_datetime(expenses["date"])
    is_weekend = dates.dt.dayofweek >= 5
    weekend_total = float(expenses.loc[is_weekend, "amount"].sum())
    weekday_total = float(expenses.loc[~is_weekend, "amount"].sum())
    total = weekend_total + weekday_total
    return {
        "weekend_total": round(weekend_total, 2),
        "weekday_total": round(weekday_total, 2),
        "weekend_share_pct": round(
            (weekend_total / total * 100) if total else 0.0, 1
        ),
        "weekend_days": int(
            pd.to_datetime(expenses.loc[is_weekend, "date"]).dt.date.nunique()
        ),
    }


def payment_method_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Usage and spend per payment method (expenses analysed separately)."""
    if df.empty:
        return pd.DataFrame(columns=["payment_method", "count", "total",
                                     "expense_total"])
    summary = (
        df.groupby("payment_method")
        .agg(count=("amount", "count"), total=("amount", "sum"))
        .reset_index()
    )
    expense_totals = (
        df[df["transaction_type"] == "Expense"]
        .groupby("payment_method")["amount"].sum()
        .rename("expense_total")
    )
    summary = summary.merge(expense_totals, on="payment_method", how="left")
    summary["expense_total"] = summary["expense_total"].fillna(0.0)
    for col in ("total", "expense_total"):
        summary[col] = summary[col].round(2)
    return summary.sort_values("count", ascending=False).reset_index(drop=True)


def most_used_payment_method(df: pd.DataFrame) -> dict | None:
    """The payment method with the highest transaction count."""
    if df.empty:
        return None
    counts = df["payment_method"].value_counts()
    if counts.empty:
        return None
    method = counts.index[0]
    expense_only = df[df["payment_method"] == method]
    return {
        "method": method,
        "count": int(counts.iloc[0]),
        "share_pct": round(counts.iloc[0] / counts.sum() * 100, 1),
        "expense_total": round(
            float(expense_only[expense_only["transaction_type"] == "Expense"]
                  ["amount"].sum()), 2),
    }


def transaction_frequency(df: pd.DataFrame) -> pd.DataFrame:
    """Transactions per month with averages (counts + amounts)."""
    if df.empty:
        return pd.DataFrame(columns=["year_month", "transactions",
                                     "avg_amount"])
    freq = (
        df.groupby("year_month")["amount"]
        .agg(transactions="count", avg_amount="mean")
        .round(2).reset_index().sort_values("year_month")
    )
    return freq


def day_of_month_pattern(df: pd.DataFrame) -> pd.DataFrame:
    """Average expense by day-of-month (1..31) where data exists."""
    expenses = df[df["transaction_type"] == "Expense"].copy()
    if expenses.empty:
        return pd.DataFrame(columns=["day_of_month", "total", "count"])
    expenses["day_of_month"] = pd.to_datetime(expenses["date"]).dt.day
    pattern = (
        expenses.groupby("day_of_month")["amount"]
        .agg(total="sum", count="count")
        .reset_index()
    )
    pattern["total"] = pattern["total"].round(2)
    return pattern.sort_values("day_of_month")


def detect_recurring_payments(df: pd.DataFrame,
                              min_months: int = 3,
                              amount_tolerance: float = 0.20) -> pd.DataFrame:
    """Detect likely recurring payments from actual transaction history.

    A (description, category) group counts as recurring when:
    - it appears in at least `min_months` DISTINCT months, and
    - its amounts stay within `amount_tolerance` (relative std/median).

    This is a transparent heuristic for patterns like subscriptions - it
    is presented as 'likely recurring', never as a guaranteed fact.
    """
    expenses = df[df["transaction_type"] == "Expense"].copy()
    if expenses.empty:
        return pd.DataFrame(columns=["description", "category",
                                     "months_seen", "median_amount",
                                     "total_paid", "last_paid_on"])
    expenses["description_norm"] = (
        expenses["description"].astype(str).str.lower().str.strip()
    )
    expenses["date"] = pd.to_datetime(expenses["date"])

    results = []
    grouped = expenses.groupby(["description_norm", "category"])
    for (desc, category), group in grouped:
        months = group["date"].dt.to_period("M").nunique()
        if months < min_months:
            continue
        amounts = group["amount"]
        median = float(amounts.median())
        if median <= 0:
            continue
        spread = float((amounts - median).abs().median()) / median
        if spread > amount_tolerance:
            continue
        results.append({
            "description": str(desc).title(),
            "category": category,
            "months_seen": int(months),
            "median_amount": round(median, 2),
            "total_paid": round(float(amounts.sum()), 2),
            "last_paid_on": group["date"].max().strftime("%d %b %Y"),
        })
    if not results:
        return pd.DataFrame(columns=["description", "category",
                                     "months_seen", "median_amount",
                                     "total_paid", "last_paid_on"])
    out = pd.DataFrame(results).sort_values("total_paid", ascending=False)
    return out.reset_index(drop=True)


def unusual_expenses(df: pd.DataFrame, std_threshold: float = 2.0) -> pd.DataFrame:
    """Flag expense transactions far above their category's typical range.

    A transaction is flagged when its amount exceeds the category average
    by more than `std_threshold` standard deviations (and the category has
    at least 3 records, so the statistics are meaningful).

    These are surfaced for USER REVIEW only - the app never labels a
    transaction as fraud or unauthorised.
    """
    expenses = df[df["transaction_type"] == "Expense"].copy()
    if expenses.empty:
        return pd.DataFrame(columns=["date", "description", "category",
                                     "amount", "category_avg"])
    stats = expenses.groupby("category")["amount"].agg(["mean", "std", "count"])
    flagged = []
    for _, row in expenses.iterrows():
        if row["category"] not in stats.index:
            continue
        s = stats.loc[row["category"]]
        if s["count"] < 3 or np.isnan(s["std"]):
            continue
        if row["amount"] > s["mean"] + std_threshold * s["std"]:
            flagged.append({
                "date": pd.Timestamp(row["date"]).strftime("%d %b %Y"),
                "description": row["description"],
                "category": row["category"],
                "amount": round(float(row["amount"]), 2),
                "category_avg": round(float(s["mean"]), 2),
            })
    out = pd.DataFrame(flagged)
    if not out.empty:
        out = out.sort_values("amount", ascending=False)
    return out.reset_index(drop=True)
