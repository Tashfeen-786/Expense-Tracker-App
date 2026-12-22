"""
Data cleaning and preprocessing pipeline.

Turns messy transaction data (user imports, synthetic raw dataset) into a
consistent, validated DataFrame, producing a transparent data-quality
report. Invalid rows are rejected with reasons - never silently converted
into valid-looking transactions.
"""

from __future__ import annotations

import re

import numpy as np
import pandas as pd

from src.config import (
    EXPENSE_CATEGORIES,
    INCOME_CATEGORIES,
    PAYMENT_METHODS,
)
from src.utils import ValidationError, clean_text, parse_amount, parse_date_flexible

# Category aliases -> canonical names (title-cased before matching)
CATEGORY_ALIASES = {
    "food": "Food", "foods": "Food", "dining": "Food", "dining out": "Food",
    "restaurant": "Food", "restaurant bill": "Food",
    "restaurants": "Food", "eating out": "Food", "meal": "Food",
    "transport": "Transport", "transportation": "Transport",
    "travel local": "Transport", "commute": "Transport", "cab": "Transport",
    "auto": "Transport", "fuel": "Transport", "petrol": "Transport",
    "rent": "Rent", "house rent": "Rent", "accommodation": "Rent",
    "bill": "Bills", "bills": "Bills", "utilities": "Bills",
    "electricity": "Bills", "electricity bill": "Bills", "water": "Bills",
    "internet": "Bills", "broadband": "Bills", "mobile": "Bills",
    "phone": "Bills", "gas": "Bills", "recharge": "Bills",
    "shopping": "Shopping", "clothes": "Shopping", "clothing": "Shopping",
    "electronics": "Shopping", "apparel": "Shopping",
    "healthcare": "Healthcare", "health": "Healthcare", "medical": "Healthcare",
    "medicine": "Healthcare", "pharmacy": "Healthcare", "doctor": "Healthcare",
    "education": "Education", "study": "Education", "books": "Education",
    "course": "Education", "courses": "Education", "tuition": "Education",
    "entertainment": "Entertainment", "fun": "Entertainment",
    "movies": "Entertainment", "movie": "Entertainment", "games": "Entertainment",
    "travel": "Travel", "trip": "Travel", "vacation": "Travel",
    "holiday": "Travel", "tour": "Travel", "flight": "Travel",
    "groceries": "Groceries", "grocery": "Groceries",
    "supermarket": "Groceries", "vegetables": "Groceries",
    "subscription": "Subscriptions", "subscriptions": "Subscriptions",
    "ott": "Subscriptions", "netflix": "Subscriptions", "spotify": "Subscriptions",
    "personal care": "Personal Care", "personalcare": "Personal Care",
    "grooming": "Personal Care", "salon": "Personal Care",
    "fitness": "Personal Care", "gym": "Personal Care",
    "other": "Other", "misc": "Other", "miscellaneous": "Other",
    # income
    "salary": "Salary", "salary credit": "Salary", "paycheck": "Salary",
    "wages": "Salary",
    "freelance": "Freelance", "freelancing": "Freelance",
    "business": "Business",
    "investment": "Investments", "investments": "Investments",
    "dividend": "Investments", "interest": "Investments",
    "other income": "Other Income", "bonus": "Other Income",
    "gift": "Other Income", "refund": "Other Income",
}

PAYMENT_ALIASES = {
    "cash": "Cash",
    "upi": "UPI", "gpay": "UPI", "google pay": "UPI", "phonepe": "UPI",
    "paytm": "UPI", "bhim": "UPI", "upi-id": "UPI", "online": "UPI",
    "debit card": "Debit Card", "debitcard": "Debit Card", "debit": "Debit Card",
    "credit card": "Credit Card", "creditcard": "Credit Card", "credit": "Credit Card",
    "bank transfer": "Bank Transfer", "neft": "Bank Transfer",
    "imps": "Bank Transfer", "rtgs": "Bank Transfer", "bank": "Bank Transfer",
    "net banking": "Bank Transfer", "netbanking": "Bank Transfer",
    "cheque": "Bank Transfer", "check": "Bank Transfer",
    "other": "Other",
}

TYPE_ALIASES = {
    "income": "Income", "credit": "Income", "cr": "Income",
    "received": "Income", "earning": "Income", "earnings": "Income",
    "in": "Income", "credit amount": "Income", "salary credit": "Income",
    "expense": "Expense", "debit": "Expense", "dr": "Expense",
    "spent": "Expense", "spend": "Expense", "purchase": "Expense",
    "out": "Expense", "paid": "Expense", "payment": "Expense",
}


def standardize_category(raw) -> str | None:
    """Map any category spelling to a canonical category.

    Returns None when no sensible mapping exists (row is rejected with a
    clear reason instead of being silently accepted).
    """
    if raw is None or (isinstance(raw, float) and np.isnan(raw)):
        return None
    text = " ".join(str(raw).split()).lower().strip()
    if not text or text in ("nan", "none", "null", ""):
        return None
    canonical = {c.lower(): c for c in EXPENSE_CATEGORIES + INCOME_CATEGORIES}
    if text in canonical:
        return canonical[text]
    if text in CATEGORY_ALIASES:
        return CATEGORY_ALIASES[text]
    return None


def standardize_payment(raw) -> str | None:
    """Map any payment-method spelling to a canonical method."""
    if raw is None or (isinstance(raw, float) and np.isnan(raw)):
        return None
    text = " ".join(str(raw).split()).lower().strip()
    if not text or text in ("nan", "none", "null", ""):
        return None
    canonical = {p.lower(): p for p in PAYMENT_METHODS}
    if text in canonical:
        return canonical[text]
    if text in PAYMENT_ALIASES:
        return PAYMENT_ALIASES[text]
    return None


def standardize_type(raw) -> str | None:
    """Map a transaction-type value to Income / Expense."""
    if raw is None or (isinstance(raw, float) and np.isnan(raw)):
        return None
    text = " ".join(str(raw).split()).lower().strip()
    if not text or text in ("nan", "none", "null", ""):
        return None
    if text in TYPE_ALIASES:
        return TYPE_ALIASES[text]
    return None


def clean_description(raw) -> str:
    """Trim/collapse whitespace; empty becomes a readable placeholder."""
    if raw is None or (isinstance(raw, float) and np.isnan(raw)):
        return "Unspecified"
    text = re.sub(r"\s+", " ", str(raw)).strip()
    return text if text else "Unspecified"


def clean_transactions(raw_df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Run the full cleaning pipeline on a raw transactions DataFrame.

    Returns (clean_df, quality_report). The clean DataFrame has canonical
    columns: date (datetime), description, category, amount (float > 0),
    transaction_type ('Income'|'Expense'), payment_method, notes.

    The quality report documents every decision:
    original rows, valid rows, rejected rows with reasons, duplicates,
    missing values per column.
    """
    report = {
        "original_rows": int(len(raw_df)),
        "valid_rows": 0,
        "invalid_rows": 0,
        "duplicate_rows_in_file": 0,
        "missing_values": {},
        "rejected": [],  # list of dicts {row_number, reason}
        "standardized_categories": 0,
        "standardized_payments": 0,
        "standardized_types": 0,
    }

    df = raw_df.copy()

    # Missing-value summary on the raw data (before any cleaning)
    report["missing_values"] = {
        str(col): int(df[col].isna().sum()) for col in df.columns
    }

    # Ensure the columns we need exist; fill absent ones with NaN so rows
    # get rejected for the right reason later.
    required = ["date", "description", "category", "amount",
                "transaction_type", "payment_method"]
    for col in required + ["notes"]:
        if col not in df.columns:
            df[col] = np.nan

    # Track original row numbers for reporting (1-based, excluding header)
    df["__row_number"] = np.arange(1, len(df) + 1)

    # Drop rows where every field is empty
    all_empty = df[required].isna().all(axis=1)
    for _, row in df[all_empty].iterrows():
        report["rejected"].append(
            {"row_number": int(row["__row_number"]),
             "reason": "Row is completely empty"}
        )
    df = df[~all_empty]

    cleaned_rows: list[dict] = []
    for _, row in df.iterrows():
        row_number = int(row["__row_number"])
        reasons = []

        # --- Date -------------------------------------------------------
        tx_date = None
        raw_date = row["date"]
        if raw_date is None or (isinstance(raw_date, float) and np.isnan(raw_date)):
            reasons.append("date is missing")
        else:
            try:
                tx_date = parse_date_flexible(str(raw_date).strip())
            except ValidationError:
                reasons.append(f"invalid date '{raw_date}'")

        # --- Description ------------------------------------------------
        description = clean_description(row["description"])

        # --- Amount -----------------------------------------------------
        try:
            amount = parse_amount(row["amount"])
        except ValidationError as exc:
            reasons.append(str(exc).lower())
            amount = None

        # --- Transaction type -------------------------------------------
        tx_type = standardize_type(row["transaction_type"])
        if tx_type is None:
            reasons.append(
                f"invalid transaction type '{row['transaction_type']}' "
                "(expected Income/Expense)"
            )
        else:
            if str(row["transaction_type"]) != tx_type:
                report["standardized_types"] += 1

        # --- Category ----------------------------------------------------
        category = standardize_category(row["category"])
        if category is None:
            reasons.append(
                f"unknown category '{row['category']}'"
            )
        elif str(row["category"]) != category:
            report["standardized_categories"] += 1

        # Type/category consistency
        if tx_type and category:
            if tx_type == "Income" and category in EXPENSE_CATEGORIES:
                reasons.append(
                    f"category '{category}' does not match type Income"
                )
            if tx_type == "Expense" and category in INCOME_CATEGORIES:
                reasons.append(
                    f"category '{category}' does not match type Expense"
                )

        # --- Payment method ----------------------------------------------
        payment = standardize_payment(row["payment_method"])
        if payment is None:
            reasons.append(f"unknown payment method '{row['payment_method']}'")
        elif str(row["payment_method"]) != payment:
            report["standardized_payments"] += 1

        if reasons:
            report["rejected"].append(
                {"row_number": row_number, "reason": "; ".join(reasons)}
            )
        else:
            cleaned_rows.append(
                {
                    "date": tx_date,
                    "description": description,
                    "category": category,
                    "amount": amount,
                    "transaction_type": tx_type,
                    "payment_method": payment,
                    "notes": clean_text(row.get("notes", "")),
                    "__row_number": row_number,
                }
            )

    clean_df = pd.DataFrame(cleaned_rows)

    # --- Duplicate detection within the file -----------------------------
    # Two identical (date, description, category, amount, type, payment)
    # rows in one file are treated as duplicates; the first is kept, the
    # rest are reported (not silently kept, not silently dropped).
    if not clean_df.empty:
        key_cols = ["date", "description", "category", "amount",
                    "transaction_type", "payment_method"]
        dup_mask = clean_df.duplicated(subset=key_cols, keep="first")
        for _, row in clean_df[dup_mask].iterrows():
            report["rejected"].append(
                {"row_number": int(row["__row_number"]),
                 "reason": "duplicate of an earlier row in the same file"}
            )
        report["duplicate_rows_in_file"] = int(dup_mask.sum())
        clean_df = clean_df[~dup_mask].drop(columns="__row_number")
    else:
        clean_df = pd.DataFrame(
            columns=["date", "description", "category", "amount",
                     "transaction_type", "payment_method", "notes"]
        )

    report["valid_rows"] = int(len(clean_df))
    report["invalid_rows"] = int(
        report["original_rows"] - report["valid_rows"] - report["duplicate_rows_in_file"]
    )
    return clean_df.reset_index(drop=True), report
