"""
Static EDA chart generation (Matplotlib + Seaborn).

Reads the cleaned transactions stored in the SQLite database (the same
data the dashboard uses) and writes professional static charts under
images/graphs/ - the classic EDA outputs referenced by the README and
presentation:

01 category-wise expense bar chart
02 expense distribution pie chart
03 monthly income vs expense line chart
04 monthly expense trend chart
05 payment method distribution
06 transactions by weekday
07 yearly comparison
08 top spending categories
09 income vs expense comparison bars
10 weekday expense box plot
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import matplotlib
matplotlib.use("Agg")  # headless rendering
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from src.analytics.category_analysis import expense_category_summary
from src.analytics.financial_metrics import monthly_summary, yearly_summary
from src.analytics.patterns import weekday_pattern
from src.config import (
    CURRENCY_SYMBOL,
    GRAPH_DIR,
    PROCESSED_DATA_DIR,
    SAMPLE_DATA_DIR,
    format_compact_currency,
)
from src.database.connection import init_db
from src.database.user_repository import get_or_create_guest
from src.preprocessing.features import add_time_features
from src.transactions.manager import TransactionManager

sns.set_theme(style="whitegrid", context="talk")
plt.rcParams.update({
    "figure.dpi": 130,
    "savefig.dpi": 130,
    "savefig.bbox": "tight",
    "axes.titlepad": 14,
})

PRIMARY = "#2563eb"
INCOME = "#16a34a"
EXPENSE = "#dc2626"
PALETTE = sns.color_palette("viridis", 13)


def _label_rupees(value, _pos=None):
    return format_compact_currency(value)


def load_transactions() -> pd.DataFrame:
    """Load the guest demo dataset from SQLite (created if needed)."""
    init_db()
    guest = get_or_create_guest()
    manager = TransactionManager()
    df = manager.get_transactions_df(guest["id"])
    if df.empty:
        # Fall back to the generated CSV files if the database is empty
        csv = PROCESSED_DATA_DIR / "sample_transactions_clean.csv"
        if csv.exists():
            df = pd.read_csv(csv)
            df["date"] = pd.to_datetime(df["date"])
        else:
            raise SystemExit(
                "No data found. Run scripts/generate_dataset.py first."
            )
    return add_time_features(df)


def save(fig, name: str) -> None:
    path = GRAPH_DIR / name
    fig.savefig(path)
    plt.close(fig)
    print(f"  ✔ {path.name} ({path.stat().st_size // 1024} KB)")


def main() -> None:
    GRAPH_DIR.mkdir(parents=True, exist_ok=True)
    print("=" * 64)
    print("STATIC EDA CHART GENERATION (from stored transactions)")
    print("=" * 64)
    df = load_transactions()
    expenses = df[df["transaction_type"] == "Expense"]
    incomes = df[df["transaction_type"] == "Income"]
    print(f"Transactions: {len(df)} ({len(expenses)} expenses, "
          f"{len(incomes)} incomes)")
    print()

    months_order = sorted(df["year_month"].unique())
    month_names = [pd.Timestamp(f"{m}-01").strftime("%b %y")
                   for m in months_order]

    # 1. Category-wise expense bar chart ------------------------------------
    cats = expense_category_summary(df)
    fig, ax = plt.subplots(figsize=(11, 6))
    sns.barplot(data=cats, x="total", y="category", ax=ax,
                palette=PALETTE, hue="category", legend=False)
    ax.set_title("Total Expense by Category (full year 2025)")
    ax.set_xlabel(f"Amount ({CURRENCY_SYMBOL})")
    ax.set_ylabel("")
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(_label_rupees))
    save(fig, "01_category_wise_expenses_bar.png")

    # 2. Expense distribution pie chart ---------------------------------------
    fig, ax = plt.subplots(figsize=(8.5, 8.5))
    top = cats.head(7).copy()
    others = cats.tail(len(cats) - 7)["total"].sum()
    pie = pd.concat(
        [top[["category", "total"]],
         pd.DataFrame([{"category": "Others", "total": others}])],
        ignore_index=True,
    )
    ax.pie(pie["total"], labels=pie["category"], autopct="%1.1f%%",
           startangle=140, colors=sns.color_palette("viridis", len(pie)),
           wedgeprops=dict(width=0.55, edgecolor="white"),
           textprops={"fontsize": 12})
    ax.set_title("Expense Distribution by Category (2025)")
    save(fig, "02_expense_distribution_pie.png")

    # 3. Monthly income vs expense line chart ---------------------------------
    monthly = monthly_summary(df)
    fig, ax = plt.subplots(figsize=(12, 6))
    x = np.arange(len(monthly))
    ax.plot(x, monthly["income"], marker="o", linewidth=2.5,
            label="Income", color=INCOME)
    ax.plot(x, monthly["expense"], marker="s", linewidth=2.5,
            label="Expense", color=EXPENSE)
    ax.fill_between(x, monthly["expense"], alpha=0.08, color=EXPENSE)
    ax.set_xticks(x, month_names)
    ax.set_title("Monthly Income vs Expense (2025)")
    ax.set_xlabel("Month")
    ax.set_ylabel(f"Amount ({CURRENCY_SYMBOL})")
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(_label_rupees))
    ax.legend()
    save(fig, "03_monthly_income_vs_expense_line.png")

    # 4. Monthly expense trend --------------------------------------------------
    fig, ax = plt.subplots(figsize=(12, 5.5))
    sns.barplot(x=month_names, y=monthly["expense"], ax=ax,
                color=EXPENSE, alpha=0.85)
    avg = monthly["expense"].mean()
    ax.axhline(avg, color=PRIMARY, linestyle="--", linewidth=1.6,
               label=f"Average {format_compact_currency(avg)}")
    ax.set_title("Monthly Expense Trend (2025)")
    ax.set_xlabel("Month")
    ax.set_ylabel(f"Expenses ({CURRENCY_SYMBOL})")
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(_label_rupees))
    ax.tick_params(axis="x", rotation=45)
    ax.legend()
    save(fig, "04_monthly_expense_trend.png")

    # 5. Payment-method distribution ----------------------------------------------
    pay = expenses.groupby("payment_method").agg(
        count=("amount", "count"), total=("amount", "sum")
    ).sort_values("count", ascending=False)
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.5))
    sns.barplot(x=pay.index, y=pay["count"], ax=axes[0],
                palette="crest", hue=pay.index, legend=False)
    axes[0].set_title("Payment Methods: Transaction Count")
    axes[0].set_ylabel("Transactions")
    axes[0].set_xlabel("")
    axes[0].bar_label(axes[0].containers[0], fontsize=11)
    sns.barplot(x=pay.index, y=pay["total"], ax=axes[1],
                palette="flare", hue=pay.index, legend=False)
    axes[1].set_title("Payment Methods: Expense Amount")
    axes[1].set_ylabel("")
    axes[1].set_xlabel("")
    axes[1].yaxis.set_major_formatter(
        matplotlib.ticker.FuncFormatter(_label_rupees))
    axes[1].tick_params(axis="x", rotation=20)
    save(fig, "05_payment_method_distribution.png")

    # 6. Transactions by weekday -----------------------------------------------------
    weekday = weekday_pattern(df)
    weekend_colors = ["#f59e0b" if d in ("Saturday", "Sunday") else PRIMARY
                      for d in weekday["weekday"]]
    fig, ax = plt.subplots(figsize=(11, 5.5))
    sns.barplot(data=weekday, x="weekday", y="total", ax=ax,
                palette=weekend_colors, hue="weekday", legend=False)
    ax.set_title("Expenses by Weekday (weekends highlighted)")
    ax.set_xlabel("")
    ax.set_ylabel(f"Expenses ({CURRENCY_SYMBOL})")
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(_label_rupees))
    ax.set_xticks(range(len(weekday)))
    ax.set_xticklabels([d[:3] for d in weekday["weekday"]])
    save(fig, "06_transactions_by_weekday.png")

    # 7. Yearly comparison (per-year totals; one year here, still honest) ----
    yearly = yearly_summary(df)
    fig, ax = plt.subplots(figsize=(9, 5.5))
    years = yearly["year"].astype(str)
    xpos = np.arange(len(yearly))
    ax.bar(xpos - 0.2, yearly["income"], width=0.4, label="Income",
           color=INCOME)
    ax.bar(xpos + 0.2, yearly["expense"], width=0.4, label="Expense",
           color=EXPENSE)
    for i, (inc, exp) in enumerate(zip(yearly["income"],
                                       yearly["expense"])):
        ax.text(i - 0.2, inc, format_compact_currency(inc), ha="center",
                va="bottom", fontsize=11)
        ax.text(i + 0.2, exp, format_compact_currency(exp), ha="center",
                va="bottom", fontsize=11)
    ax.set_xticks(xpos, years)
    ax.set_title("Yearly Income vs Expense")
    ax.set_ylabel(f"Amount ({CURRENCY_SYMBOL})")
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(_label_rupees))
    ax.legend()
    save(fig, "07_yearly_comparison.png")

    # 8. Top spending categories (horizontal, ranked) --------------------------------
    top10 = cats.head(10).iloc[::-1]
    fig, ax = plt.subplots(figsize=(11, 6))
    sns.barplot(data=top10, x="total", y="category", ax=ax,
                palette="rocket_r", hue="category", legend=False)
    for container in ax.containers:
        ax.bar_label(container, labels=[
            format_compact_currency(v.get_width())
            for v in container
        ], fontsize=11, padding=4)
    ax.set_title("Top 10 Spending Categories (2025)")
    ax.set_xlabel(f"Total spent ({CURRENCY_SYMBOL})")
    ax.set_ylabel("")
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(_label_rupees))
    save(fig, "08_top_spending_categories.png")

    # 9. Income vs expense comparison -------------------------------------------------
    fig, ax = plt.subplots(figsize=(12, 6))
    ax.bar(x - 0.2, monthly["income"], width=0.4, label="Income",
           color=INCOME)
    ax.bar(x + 0.2, monthly["expense"], width=0.4, label="Expense",
           color=EXPENSE)
    net = monthly["net_cash_flow"]
    ax.plot(x, net, color=PRIMARY, marker="d", linewidth=2,
            label="Net cash flow")
    ax.axhline(0, color="#64748b", linewidth=0.8)
    ax.set_xticks(x, month_names)
    ax.set_title("Income vs Expenses with Net Cash Flow (2025)")
    ax.set_xlabel("Month")
    ax.set_ylabel(f"Amount ({CURRENCY_SYMBOL})")
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(_label_rupees))
    ax.tick_params(axis="x", rotation=45)
    ax.legend(loc="lower left", ncols=3)
    save(fig, "09_income_vs_expense_comparison.png")

    # 10. Weekday expense box plot (distribution of amounts) ----------------------------
    order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday",
             "Saturday", "Sunday"]
    fig, ax = plt.subplots(figsize=(11, 5.5))
    sns.boxplot(data=expenses, x="weekday", y="amount", order=order, ax=ax,
                palette="crest", hue="weekday", legend=False,
                fliersize=3, linewidth=1.2)
    ax.set_title("Expense Amount Distribution by Weekday")
    ax.set_xlabel("")
    ax.set_ylabel(f"Transaction amount ({CURRENCY_SYMBOL})")
    ax.set_xticks(range(len(order)))
    ax.set_xticklabels([d[:3] for d in order])
    ax.set_yscale("log")
    ax.set_ylabel(f"Transaction amount ({CURRENCY_SYMBOL}, log scale)")
    save(fig, "10_weekday_expense_boxplot.png")

    print()
    print("All EDA charts written to", GRAPH_DIR)


if __name__ == "__main__":
    main()
