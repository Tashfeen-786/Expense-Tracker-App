"""
Rule-based financial insights engine.

Every insight is computed from the actual transactions in the currently
selected period. Each insight carries a `basis` string explaining the
calculation, so nothing is a black box. The engine:
- compares month-over-month spending ONLY across comparable periods
- reports budget warnings using the user's thresholds
- flags unusual transactions for USER REVIEW (never calls them fraud)
- emits no insight when there is insufficient data (no fabricated results)
"""

from __future__ import annotations

import pandas as pd

from src.analytics.category_analysis import (
    expense_category_summary,
    largest_expense_category,
)
from src.analytics.financial_metrics import (
    average_monthly_expense,
    financial_totals,
    monthly_summary,
)
from src.analytics.monthly_analysis import (
    comparable_period_spend,
    highest_expense_month,
)
from src.analytics.patterns import (
    detect_recurring_payments,
    most_used_payment_method,
    unusual_expenses,
)
from src.config import format_currency, format_compact_currency
from src.utils import month_label


def generate_insights(df: pd.DataFrame,
                      budget_status_df: pd.DataFrame | None = None) -> list[dict]:
    """Generate a list of transparent, data-derived insights.

    Each insight: {icon, title, detail, basis, tone}
    tone in {'positive', 'neutral', 'warning', 'alert'}.
    """
    insights: list[dict] = []
    if df.empty:
        return [{
            "icon": "ℹ️",
            "title": "No transactions in this period",
            "detail": "Add or import transactions to generate insights.",
            "basis": "Insights require at least one transaction.",
            "tone": "neutral",
        }]

    totals = financial_totals(df)

    # --- 1. Income vs expenses gap --------------------------------------
    if totals["income_count"] > 0 and totals["expense_count"] > 0:
        if totals["net_cash_flow"] >= 0:
            insights.append({
                "icon": "✅",
                "title": "You are spending less than you earn",
                "detail": (
                    f"Net cash flow for this period is "
                    f"{format_currency(totals['net_cash_flow'])}: income "
                    f"{format_currency(totals['total_income'])} against "
                    f"expenses {format_currency(totals['total_expense'])}."
                ),
                "basis": "net cash flow = total income − total expenses",
                "tone": "positive",
            })
        else:
            insights.append({
                "icon": "⚠️",
                "title": "Expenses exceeded income in this period",
                "detail": (
                    f"Expenses ({format_currency(totals['total_expense'])}) "
                    f"are higher than income "
                    f"({format_currency(totals['total_income'])}), giving a "
                    f"negative net cash flow of "
                    f"{format_currency(totals['net_cash_flow'])}."
                ),
                "basis": "net cash flow = total income − total expenses",
                "tone": "alert",
            })
        if totals["savings_rate"] is not None:
            tone = ("positive" if totals["savings_rate"] >= 20
                    else "neutral" if totals["savings_rate"] >= 0 else "alert")
            insights.append({
                "icon": "🏦",
                "title": f"Savings rate: {totals['savings_rate']}%",
                "detail": (
                    f"Of every {format_currency(100)} earned in this period, "
                    f"about {format_currency(max(totals['savings_rate'], 0))} "
                    f"was kept as savings (when positive)."
                ),
                "basis": "savings rate = net cash flow ÷ total income × 100",
                "tone": tone,
            })
    elif totals["expense_count"] > 0:
        insights.append({
            "icon": "ℹ️",
            "title": "No income recorded in this period",
            "detail": (
                "Add income transactions to calculate net cash flow and "
                "savings rate for this period."
            ),
            "basis": "Savings rate needs income > 0; none found in period.",
            "tone": "neutral",
        })

    # --- 2. Highest spending category ------------------------------------
    top_category = largest_expense_category(df)
    if top_category:
        insights.append({
            "icon": "🥇",
            "title": f"'{top_category['category']}' is your biggest expense category",
            "detail": (
                f"{format_currency(top_category['total'])} across "
                f"{top_category['count']} transactions "
                f"({top_category['share_pct']}% of all expenses)."
            ),
            "basis": "sum of expense amounts grouped by category, ranked",
            "tone": "neutral",
        })

    # --- 3. Highest expense month ----------------------------------------
    high_month = highest_expense_month(df)
    if high_month and df["year_month"].nunique() > 1:
        insights.append({
            "icon": "📅",
            "title": f"Highest spending month: {month_label(high_month['year_month'])}",
            "detail": f"Total expenses of {format_currency(high_month['expense'])}.",
            "basis": "monthly totals of expense transactions, ranked",
            "tone": "neutral",
        })

    # --- 4. Spending vs comparable previous period ------------------------
    comparison = comparable_period_spend(df)
    if comparison:
        change = comparison["change_pct"]
        if change is not None:
            direction = "increased" if change > 0 else "decreased"
            tone = "warning" if change > 10 else ("positive" if change < -5 else "neutral")
            insights.append({
                "icon": "📈" if change > 0 else "📉",
                "title": f"Spending {direction} by {abs(change)}%",
                "detail": (
                    f"Current period expenses: "
                    f"{format_currency(comparison['current_total'])} vs "
                    f"{format_currency(comparison['previous_total'])} in the "
                    f"comparable previous period."
                ),
                "basis": (
                    f"comparing {comparison['comparable']} "
                    "(same-length periods for a fair comparison)"
                ),
                "tone": tone,
            })

    # --- 5. Fastest-growing category (first vs second half of period) -----
    growing = _fastest_growing_category(df)
    if growing:
        insights.append({
            "icon": "📊",
            "title": f"'{growing['category']}' spending is increasing",
            "detail": (
                f"Average {format_currency(growing['later_avg'])} per month in "
                f"recent months vs {format_currency(growing['earlier_avg'])} "
                f"earlier (+{growing['change_pct']}%)."
            ),
            "basis": "mean monthly category spend: first half vs second half of the period",
            "tone": "warning",
        })

    # --- 6. Budget warnings ------------------------------------------------
    if budget_status_df is not None and not budget_status_df.empty:
        for _, row in budget_status_df.iterrows():
            if row["status"] == "Exceeded":
                insights.append({
                    "icon": "🚨",
                    "title": f"Budget exceeded: {row['category']}",
                    "detail": (
                        f"Spent {format_currency(row['spent'])} against a "
                        f"{format_currency(row['budget_amount'])} budget "
                        f"({row['percent_used']}% used)."
                    ),
                    "basis": f"actual {month_label(row['month'])} spending vs stored budget",
                    "tone": "alert",
                })
            elif row["status"] == "Nearly Exhausted":
                insights.append({
                    "icon": "⏳",
                    "title": f"Budget nearly exhausted: {row['category']}",
                    "detail": (
                        f"{row['percent_used']}% of the "
                        f"{format_currency(row['budget_amount'])} budget used "
                        f"({format_currency(row['remaining'])} left)."
                    ),
                    "basis": "percent_used = spent ÷ budget × 100 vs your warning threshold",
                    "tone": "warning",
                })
            elif row["status"] == "Approaching":
                insights.append({
                    "icon": "🔔",
                    "title": f"Approaching budget limit: {row['category']}",
                    "detail": (
                        f"{row['percent_used']}% of the "
                        f"{format_currency(row['budget_amount'])} budget used."
                    ),
                    "basis": "percent_used vs your approaching threshold",
                    "tone": "warning",
                })

    # --- 7. Most-used payment method ---------------------------------------
    payment = most_used_payment_method(df)
    if payment:
        insights.append({
            "icon": "💳",
            "title": f"Most-used payment method: {payment['method']}",
            "detail": (
                f"{payment['count']} transactions ({payment['share_pct']}% of "
                f"activity); {format_currency(payment['expense_total'])} of expenses."
            ),
            "basis": "transaction counts grouped by payment method",
            "tone": "neutral",
        })

    # --- 8. Average monthly expense -----------------------------------------
    avg_monthly = average_monthly_expense(df)
    if avg_monthly and df["year_month"].nunique() > 1:
        insights.append({
            "icon": "🧮",
            "title": f"Average monthly expenses: {format_currency(avg_monthly)}",
            "detail": "Mean of monthly expense totals across the selected period.",
            "basis": "mean(sum of expenses per month)",
            "tone": "neutral",
        })

    # --- 9. Largest single transaction ---------------------------------------
    if totals["largest_expense"]:
        largest = totals["largest_expense"]
        insights.append({
            "icon": "💸",
            "title": "Largest single expense",
            "detail": (
                f"{format_currency(largest['amount'])} — {largest['description']} "
                f"({largest['category']}) on {largest['date']}."
            ),
            "basis": "max(amount) among expense transactions",
            "tone": "neutral",
        })

    # --- 10. Unusual transactions (for user review only) ---------------------
    unusual = unusual_expenses(df)
    if not unusual.empty:
        top = unusual.iloc[0]
        insights.append({
            "icon": "🔍",
            "title": f"{len(unusual)} transaction(s) worth reviewing",
            "detail": (
                f"Largest: {format_currency(top['amount'])} — {top['description']} "
                f"vs a {format_currency(top['category_avg'])} category average. "
                f"Please review these yourself; the app does not judge them."
            ),
            "basis": "amount > category mean + 2 standard deviations",
            "tone": "warning",
        })

    # --- 11. Recurring payments ------------------------------------------------
    recurring = detect_recurring_payments(df)
    if not recurring.empty:
        top = recurring.iloc[0]
        insights.append({
            "icon": "🔁",
            "title": f"{len(recurring)} likely recurring payment(s) detected",
            "detail": (
                f"Largest: '{top['description']}' ≈ "
                f"{format_currency(top['median_amount'])}/month "
                f"({top['months_seen']} months seen)."
            ),
            "basis": "same description+category in ≥3 months with stable amounts",
            "tone": "neutral",
        })

    return insights


def _fastest_growing_category(df: pd.DataFrame,
                              min_total: float = 500.0) -> dict | None:
    """Find the expense category whose average monthly spend rose the most.

    Splits the period into first and second half by month, compares mean
    monthly spend per category, and requires the increase to exceed 15%.
    Returns None when the period is too short or data is insufficient.
    """
    expenses = df[df["transaction_type"] == "Expense"]
    months = sorted(expenses["year_month"].unique()) if not expenses.empty else []
    if len(months) < 4:
        return None

    mid = len(months) // 2
    first_half, second_half = set(months[:mid]), set(months[mid:])

    pivot = (
        expenses.groupby(["category", "year_month"])["amount"].sum().reset_index()
    )
    rows = []
    for category, group in pivot.groupby("category"):
        first = group[group["year_month"].isin(first_half)]["amount"]
        second = group[group["year_month"].isin(second_half)]["amount"]
        first_avg = float(first.mean()) if len(first) else 0.0
        second_avg = float(second.mean()) if len(second) else 0.0
        total = float(group["amount"].sum())
        if total < min_total or first_avg <= 0:
            continue
        change = (second_avg - first_avg) / first_avg * 100
        rows.append({
            "category": category,
            "earlier_avg": round(first_avg, 2),
            "later_avg": round(second_avg, 2),
            "change_pct": round(change, 1),
        })
    if not rows:
        return None
    best = max(rows, key=lambda r: r["change_pct"])
    return best if best["change_pct"] > 15 else None


def savings_rate_summary(df: pd.DataFrame) -> dict:
    """Savings-rate summary for the Insights page (handles zero income)."""
    totals = financial_totals(df)
    return {
        "total_income": totals["total_income"],
        "total_expense": totals["total_expense"],
        "net_cash_flow": totals["net_cash_flow"],
        "savings_rate": totals["savings_rate"],
        "has_income": totals["income_count"] > 0,
    }


def budget_recommendations(df: pd.DataFrame,
                           budget_status_df: pd.DataFrame | None) -> list[dict]:
    """Simple rule-based suggestions derived from the user's own data.

    These are descriptive calculations, NOT professional financial advice
    (this disclaimer is shown wherever recommendations appear).
    """
    recommendations: list[dict] = []
    if df.empty:
        return recommendations

    summary = expense_category_summary(df)
    total_expense = float(summary["total"].sum()) if not summary.empty else 0.0

    if not summary.empty and total_expense > 0:
        top3 = summary.head(3)
        share = float(top3["share_pct"].sum())
        recommendations.append({
            "icon": "🎯",
            "text": (
                f"Your top 3 categories ({', '.join(top3['category'])}) account "
                f"for {share:.1f}% of expenses — focusing budgets there gives "
                f"the most visibility."
            ),
        })

    if budget_status_df is not None and not budget_status_df.empty:
        exceeded = budget_status_df[budget_status_df["status"] == "Exceeded"]
        for _, row in exceeded.iterrows():
            over_by = row["spent"] - row["budget_amount"]
            recommendations.append({
                "icon": "🛠️",
                "text": (
                    f"'{row['category']}' exceeded its budget by "
                    f"{format_currency(over_by)} — review recent "
                    f"'{row['category']}' transactions or adjust the budget."
                ),
            })

    recurring = detect_recurring_payments(df)
    if not recurring.empty:
        yearly_total = float(recurring["median_amount"].sum() * 12)
        recommendations.append({
            "icon": "🔁",
            "text": (
                f"Recurring payments detected for {len(recurring)} items "
                f"(≈{format_currency(yearly_total)}/year at current rates). "
                f"Cancelling unused subscriptions is a common quick win."
            ),
        })

    avg_monthly = average_monthly_expense(df)
    if avg_monthly:
        recommendations.append({
            "icon": "📌",
            "text": (
                f"A monthly budget near {format_currency(avg_monthly)} matches "
                f"your current average spending; anything below it requires "
                f"cutting specific categories."
            ),
        })

    recommendations.append({
        "icon": "⚖️",
        "text": (
            "These observations are calculated from your own transaction "
            "data. They are informational, not professional financial advice."
        ),
    })
    return recommendations


def format_axis_currency(value) -> str:
    """Small helper used by charts to keep INR formatting consistent."""
    return format_compact_currency(value)
