"""
Generate the full offline report pack from the guest/demo dataset.

Produces under outputs/reports/:
- monthly_financial_summary.csv
- category_expense_report.csv
- income_report.csv
- transaction_summary.txt
- financial_reports_<timestamp>.xlsx  (multi-sheet workbook)
- financial_report_<timestamp>.pdf    (multi-section PDF)

Run AFTER the app has stored data (guest seeding happens automatically):
    python scripts/generate_reports.py
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.budgets.budget_manager import BudgetManager  # noqa: E402
from src.config import DB_PATH  # noqa: E402
from src.database.connection import init_db  # noqa: E402
from src.database.user_repository import get_or_create_guest  # noqa: E402
from src.insights.engine import generate_insights  # noqa: E402
from src.preprocessing.features import add_time_features  # noqa: E402
from src.reports.report_generator import (  # noqa: E402
    budget_report,
    category_expense_report,
    generate_all_reports,
    income_report,
    monthly_financial_summary_report,
    transaction_summary_text,
)
from src.transactions.importer import import_dataframe  # noqa: E402
from src.transactions.manager import TransactionManager  # noqa: E402


def ensure_demo_data() -> int:
    """Return the guest user's transaction count, seeding if needed."""
    init_db()
    guest = get_or_create_guest()
    manager = TransactionManager(DB_PATH)
    if manager.count_transactions(guest["id"]) == 0:
        import pandas as pd

        from app.state import SAMPLE_CSV

        if SAMPLE_CSV.exists():
            sample = pd.read_csv(SAMPLE_CSV)
            result = import_dataframe(sample, guest["id"], DB_PATH)
            print(f"Seeded {result.imported_count} synthetic transactions.")
    return manager.count_transactions(guest["id"])


def main() -> None:
    print("=" * 64)
    print("REPORT PACK GENERATION (from stored transactions)")
    print("=" * 64)

    count = ensure_demo_data()
    guest = get_or_create_guest()
    if count == 0:
        raise SystemExit(
            "No data available. Run scripts/generate_dataset.py first."
        )

    df = add_time_features(
        TransactionManager(DB_PATH).get_transactions_df(guest["id"])
    )
    print(f"Using {len(df)} transactions for guest '{guest['display_name']}'")

    budgets = BudgetManager(DB_PATH)
    months = budgets.budget_months(guest["id"])
    budget_status = (budgets.budget_status(guest["id"], months[0], df)
                     if months else None)
    insights = generate_insights(df, budget_status)

    files = generate_all_reports(df, budget_status, insights,
                                 guest["display_name"])

    print()
    print(f"Generated {len(files)} report files:")
    for f in files:
        print(f"  - {f.name} ({f.stat().st_size // 1024} KB)")

    print()
    print(transaction_summary_text(df))


if __name__ == "__main__":
    main()
