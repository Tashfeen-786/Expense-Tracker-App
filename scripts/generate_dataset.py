"""
Synthetic sample dataset generator for the Expense Tracker App.

Generates a full year (2025) of realistic-looking transactions with:
- monthly salary + occasional freelance income
- category-appropriate amounts and frequencies
- seasonal variation (festive shopping in Oct/Nov, summer travel May/Jun,
  higher electricity bills in summer, higher food spending in December)
- realistic Indian payment-method behaviour (UPI-heavy, cards, cash, rent
  via bank transfer, subscriptions via credit card)
- a controlled set of DIRTY rows (missing values, invalid dates, negative
  and zero amounts, unknown categories, duplicates, type typos) so the
  data-cleaning pipeline has genuine work to demonstrate.

The data is 100% SYNTHETIC and reproducible (fixed random seed). It does
not represent any real person's finances and is clearly labelled as
sample data wherever it appears.

Usage:
    python scripts/generate_dataset.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.config import (  # noqa: E402
    PROCESSED_DATA_DIR,
    RAW_DATA_DIR,
    SAMPLE_DATA_DIR,
    SAMPLE_DATA_END,
    SAMPLE_DATA_START,
    RANDOM_SEED,
)
from src.preprocessing.cleaning import clean_transactions  # noqa: E402

YEAR = 2025

# (category, count per month (min,max), amount range, payment methods with weights)
EXPENSE_PROFILES = {
    "Rent": {
        "count": (1, 1), "amount": (14500, 16000),
        "payments": {"Bank Transfer": 1.0},
        "descriptions": ["House rent"],
    },
    "Groceries": {
        "count": (3, 5), "amount": (350, 2200),
        "payments": {"UPI": 0.6, "Debit Card": 0.25, "Cash": 0.15},
        "descriptions": ["Grocery shopping", "Supermarket order",
                         "Vegetables and fruits", "Monthly provisions",
                         "Milk and essentials"],
    },
    "Food": {
        "count": (8, 14), "amount": (120, 850),
        "payments": {"UPI": 0.65, "Cash": 0.2, "Credit Card": 0.15},
        "descriptions": ["Restaurant dinner", "Food delivery", "Cafe visit",
                         "Lunch order", "Street food", "Office canteen",
                         "Late night snacks", "Weekend brunch"],
    },
    "Transport": {
        "count": (10, 18), "amount": (30, 420),
        "payments": {"UPI": 0.7, "Cash": 0.3},
        "descriptions": ["Cab ride", "Metro recharge", "Auto fare",
                         "Bus ticket", "Fuel top-up", "Parking fee"],
    },
    "Bills": {
        "count": (3, 4), "amount": (300, 2400),
        "payments": {"UPI": 0.55, "Bank Transfer": 0.35, "Debit Card": 0.1},
        "descriptions": ["Electricity bill", "Internet bill",
                         "Mobile recharge", "Cooking gas cylinder"],
    },
    "Shopping": {
        "count": (1, 4), "amount": (400, 4500),
        "payments": {"Credit Card": 0.5, "UPI": 0.4, "Debit Card": 0.1},
        "descriptions": ["Clothes shopping", "Electronics purchase",
                         "Home supplies", "Footwear", "Gift purchase"],
    },
    "Entertainment": {
        "count": (2, 5), "amount": (180, 1600),
        "payments": {"UPI": 0.6, "Credit Card": 0.4},
        "descriptions": ["Movie tickets", "Concert pass", "Gaming top-up",
                         "Bowling with friends", "Amusement park entry"],
    },
    "Subscriptions": {
        "count": (3, 3), "amount": (119, 799),
        "payments": {"Credit Card": 0.85, "UPI": 0.15},
        "descriptions": ["Netflix subscription", "Spotify subscription",
                         "Cloud storage subscription"],
    },
    "Healthcare": {
        "count": (0, 2), "amount": (250, 4200),
        "payments": {"UPI": 0.45, "Cash": 0.35, "Credit Card": 0.2},
        "descriptions": ["Doctor consultation", "Medicines",
                         "Lab tests", "Dental checkup"],
    },
    "Education": {
        "count": (1, 2), "amount": (400, 3200),
        "payments": {"Credit Card": 0.4, "UPI": 0.4, "Bank Transfer": 0.2},
        "descriptions": ["Online course", "Reference books",
                         "Certification exam fee", "Workshop registration"],
    },
    "Travel": {
        "count": (0, 1), "amount": (800, 12000),
        "payments": {"Credit Card": 0.55, "UPI": 0.25, "Bank Transfer": 0.2},
        "descriptions": ["Train tickets", "Flight booking",
                         "Hotel stay", "Weekend trip expenses"],
    },
    "Personal Care": {
        "count": (1, 3), "amount": (150, 1300),
        "payments": {"UPI": 0.5, "Cash": 0.3, "Credit Card": 0.2},
        "descriptions": ["Salon visit", "Gym membership",
                         "Toiletries", "Skincare products"],
    },
    "Other": {
        "count": (0, 2), "amount": (100, 1500),
        "payments": {"Cash": 0.5, "UPI": 0.5},
        "descriptions": ["Miscellaneous expense", "Charity donation",
                         "Repair work", "Stationery"],
    },
}

# Seasonal multipliers per month (1-indexed) applied to counts/amounts
SEASONAL = {
    # month: {category: multiplier on expected spend}
    1:  {"Food": 1.05, "Shopping": 0.8},
    2:  {"Shopping": 0.9},
    3:  {"Education": 1.4},                       # new academic sessions
    4:  {"Bills": 1.35, "Travel": 1.3},           # summer: AC bills, holidays
    5:  {"Bills": 1.5, "Travel": 1.8, "Food": 1.1},
    6:  {"Bills": 1.45, "Travel": 1.5, "Education": 1.3},
    7:  {"Healthcare": 1.4},                      # monsoon illness
    8:  {"Shopping": 1.1},
    9:  {"Shopping": 1.15},
    10: {"Shopping": 1.9, "Food": 1.3, "Travel": 1.4},   # festive season
    11: {"Shopping": 1.8, "Food": 1.25},                  # Diwali sales
    12: {"Food": 1.45, "Shopping": 1.5, "Travel": 1.3,
         "Entertainment": 1.4},                            # holidays
}

PAYMENT_NOTES = {
    "UPI": "", "Cash": "", "Credit Card": "", "Debit Card": "",
    "Bank Transfer": "",
}


def _pick(rng: np.random.Generator, weighted: dict) -> str:
    """Pick a key from {key: weight} using the seeded RNG."""
    keys = list(weighted.keys())
    weights = np.array([weighted[k] for k in keys], dtype=float)
    weights = weights / weights.sum()
    return rng.choice(keys, p=weights)


def generate_year(rng: np.random.Generator) -> list[dict]:
    """Generate one year of clean transactions."""
    rows: list[dict] = []
    tx_counter = 1

    def add(month, day, description, category, amount, tx_type,
            payment, notes=""):
        nonlocal tx_counter
        rows.append({
            "transaction_id": f"TXN{tx_counter:05d}",
            "date": pd.Timestamp(year=YEAR, month=month, day=day).strftime("%Y-%m-%d"),
            "description": description,
            "category": category,
            "amount": round(float(amount), 2),
            "transaction_type": tx_type,
            "payment_method": payment,
            "notes": notes,
        })
        tx_counter += 1

    for month in range(1, 13):
        season = SEASONAL.get(month, {})
        days_in_month = pd.Timestamp(year=YEAR, month=month, day=1).days_in_month

        # ---------------- INCOME ----------------
        # Monthly salary on the 1st (with small appraisal bumps mid-year)
        salary = 68000 + (4000 if month >= 7 else 0) + rng.integers(-500, 501)
        add(month, 1, "Monthly salary", "Salary", salary, "Income",
            "Bank Transfer", "Employer salary credit")
        # Festival bonus in October
        if month == 10:
            add(month, rng.integers(15, 25), "Festival bonus", "Other Income",
                rng.integers(8000, 15000), "Income", "Bank Transfer")
        # Freelance income some months
        if rng.random() < 0.55:
            add(month, int(rng.integers(8, days_in_month)),
                "Freelance project payment", "Freelance",
                rng.integers(4000, 14000), "Income", "Bank Transfer")
        # Occasional interest / dividend
        if rng.random() < 0.35:
            add(month, int(rng.integers(5, 28)), "Fixed deposit interest",
                "Investments", rng.integers(400, 2200), "Income",
                "Bank Transfer")

        # ---------------- EXPENSES ----------------
        for category, profile in EXPENSE_PROFILES.items():
            lo, hi = profile["count"]
            base_count = rng.integers(lo, hi + 1)
            # seasonal multiplier nudges the number of transactions for
            # high-frequency categories, and the amounts for all
            multiplier = season.get(category, 1.0)
            count = base_count
            if category in ("Food", "Transport", "Shopping",
                            "Entertainment", "Travel", "Bills"):
                count = int(np.clip(round(base_count * multiplier),
                                    lo, hi + 3))
            for _ in range(count):
                a_lo, a_hi = profile["amount"]
                amount = rng.uniform(a_lo, a_hi) * multiplier
                # Rent and subscriptions are stable, not random-wide
                if category in ("Rent", "Subscriptions"):
                    amount = min(max(amount, a_lo), a_hi)
                day = int(rng.integers(1, days_in_month + 1))
                payment = _pick(rng, profile["payments"])
                description = str(rng.choice(profile["descriptions"]))
                add(month, day, description, category, amount, "Expense",
                    payment)

    return rows


def make_dirty_rows(clean_rows: list[dict],
                    rng: np.random.Generator) -> list[dict]:
    """Create realistic dirty rows appended to the clean data.

    These demonstrate every cleaning rule: missing values, invalid dates,
    negative/zero amounts, unknown categories, type typos, duplicates and
    inconsistent payment-method spellings.
    """
    sample = list(rng.choice(len(clean_rows), size=14, replace=False))
    dirty: list[dict] = []

    # 1. Two exact duplicates of existing rows
    for idx in sample[:2]:
        dirty.append(dict(clean_rows[idx]))

    # 2. Missing amount
    row = dict(clean_rows[sample[2]])
    row.update({"amount": np.nan, "transaction_id": "TXN90001"})
    dirty.append(row)

    # 3. Missing date
    row = dict(clean_rows[sample[3]])
    row.update({"date": "", "transaction_id": "TXN90002"})
    dirty.append(row)

    # 4. Two invalid date strings
    row = dict(clean_rows[sample[4]])
    row.update({"date": "32/13/2025", "transaction_id": "TXN90003"})
    dirty.append(row)
    row = dict(clean_rows[sample[5]])
    row.update({"date": "not a date", "transaction_id": "TXN90004"})
    dirty.append(row)

    # 5. Negative amount
    row = dict(clean_rows[sample[6]])
    row.update({"amount": -abs(float(clean_rows[sample[6]]["amount"])),
                "transaction_id": "TXN90005"})
    dirty.append(row)

    # 6. Zero amount
    row = dict(clean_rows[sample[7]])
    row.update({"amount": 0, "transaction_id": "TXN90006"})
    dirty.append(row)

    # 7. Unknown category (lowercase variant that maps fine is clean, this
    #    one is genuinely unknown)
    row = dict(clean_rows[sample[8]])
    row.update({"category": "Electronics Gadget", "transaction_id": "TXN90007"})
    dirty.append(row)

    # 8. Transaction type typo (unmappable)
    row = dict(clean_rows[sample[9]])
    row.update({"transaction_type": "Expnse", "transaction_id": "TXN90008"})
    dirty.append(row)

    # 9. Category/type mismatch (income type with food category)
    row = dict(clean_rows[sample[10]])
    row.update({"transaction_type": "Income",
                "transaction_id": "TXN90009"})
    dirty.append(row)

    # 10. Amount stored as text with commas and currency (this one is
    #     RECOVERABLE and should be cleaned successfully)
    row = dict(clean_rows[sample[11]])
    row.update({"amount": f"\u20b9{float(clean_rows[sample[11]]['amount']):,.2f}",
                "transaction_id": "TXN90010"})
    dirty.append(row)

    # 11. Category with inconsistent case/spaces (RECOVERABLE)
    row = dict(clean_rows[sample[12]])
    row.update({"category": "  food ", "transaction_id": "TXN90011"})
    dirty.append(row)

    # 12. Payment method variant (RECOVERABLE: 'gpay' -> UPI)
    row = dict(clean_rows[sample[13]])
    row.update({"payment_method": "gpay", "transaction_id": "TXN90012"})
    dirty.append(row)

    return dirty


def generate_dataset(seed: int = RANDOM_SEED):
    """Generate the full raw dataset. Returns (raw_df, clean_df, report)."""
    rng = np.random.default_rng(seed)
    clean_rows = generate_year(rng)
    dirty_rows = make_dirty_rows(clean_rows, rng)

    raw_df = pd.DataFrame(clean_rows + dirty_rows)
    raw_df = raw_df.sample(frac=1.0, random_state=seed).reset_index(drop=True)
    raw_df["transaction_id"] = [f"TXN{i + 1:05d}" for i in range(len(raw_df))]

    # Run the actual cleaning pipeline so processed data = real output
    cleaned, report = clean_transactions(
        raw_df.drop(columns=["transaction_id"])
    )
    return raw_df, cleaned, report


def main() -> None:
    print("=" * 64)
    print("EXPENSE TRACKER APP - SYNTHETIC DATASET GENERATOR")
    print("=" * 64)
    print(f"Random seed     : {RANDOM_SEED}")
    print(f"Period          : {SAMPLE_DATA_START} to {SAMPLE_DATA_END}")
    print("Data status     : 100% SYNTHETIC (not real financial data)")
    print()

    raw_df, cleaned_df, report = generate_dataset()

    RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
    SAMPLE_DATA_DIR.mkdir(parents=True, exist_ok=True)

    raw_path = RAW_DATA_DIR / "sample_transactions_raw.csv"
    clean_path = PROCESSED_DATA_DIR / "sample_transactions_clean.csv"
    raw_df.to_csv(raw_path, index=False)

    # The processed file includes the engineered time features
    from src.preprocessing.features import add_time_features

    enriched = add_time_features(cleaned_df)
    enriched.to_csv(clean_path, index=False)

    # Import-ready copies for the in-app CSV/Excel importer demo
    import_template = (
        "Date,Description,Category,Amount,Transaction Type,Payment Method,Notes\n"
    )
    sample_csv = SAMPLE_DATA_DIR / "sample_transactions_import.csv"
    pd.read_csv(raw_path).head(200).to_csv(sample_csv, index=False)
    sample_xlsx = SAMPLE_DATA_DIR / "sample_transactions_import.xlsx"
    pd.read_csv(raw_path).head(200).to_excel(sample_xlsx, index=False)
    (SAMPLE_DATA_DIR / "import_template.csv").write_text(
        import_template
        + "2025-01-05,Grocery shopping,Groceries,1250.50,Expense,UPI,\n"
        + "2025-01-31,Monthly salary,Salary,55000,Income,Bank Transfer,\n",
        encoding="utf-8",
    )

    print(f"Raw dataset     : {len(raw_df)} rows -> {raw_path}")
    print(f"Clean dataset   : {len(cleaned_df)} rows -> {clean_path}")
    print()
    print("Data-quality report (from the cleaning pipeline):")
    print(f"  Original rows        : {report['original_rows']}")
    print(f"  Valid rows           : {report['valid_rows']}")
    print(f"  Duplicates in file   : {report['duplicate_rows_in_file']}")
    print(f"  Invalid rows         : {report['invalid_rows']}")
    print(f"  Categories standard. : {report['standardized_categories']}")
    print(f"  Payments standard.   : {report['standardized_payments']}")
    print(f"  Types standardized   : {report['standardized_types']}")
    print(f"  Rejected rows        : {len(report['rejected'])}")
    for item in report["rejected"][:20]:
        print(f"    - row {item['row_number']}: {item['reason']}")

    print()
    print("Income vs expense totals in the generated data:")
    income = cleaned_df[cleaned_df["transaction_type"] == "Income"]["amount"].sum()
    expense = cleaned_df[cleaned_df["transaction_type"] == "Expense"]["amount"].sum()
    print(f"  Total income  : {income:,.2f}")
    print(f"  Total expense : {expense:,.2f}")
    print(f"  Net cash flow : {income - expense:,.2f}")
    print()
    print("Done. Sample files also written under data/sample/.")


if __name__ == "__main__":
    main()
