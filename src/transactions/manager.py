"""
Transaction CRUD operations backed by SQLite.

Every method validates its input, uses parameterised SQL and persists
immediately - Streamlit session state is never the source of truth.
"""

from __future__ import annotations

from datetime import datetime

import pandas as pd

from src.config import (
    ALL_CATEGORIES,
    EXPENSE_CATEGORIES,
    INCOME_CATEGORIES,
    PAYMENT_METHODS,
)
from src.database.connection import db_connection
from src.preprocessing.cleaning import standardize_category, standardize_payment
from src.utils import ValidationError, clean_text, parse_amount, parse_date

VALID_CATEGORIES = set(ALL_CATEGORIES)


def _normalize_category(raw) -> str:
    """Normalize any reasonable category spelling to a canonical one."""
    standardized = standardize_category(raw)
    if standardized:
        return standardized
    text = clean_text(str(raw)).title()
    if text in VALID_CATEGORIES:
        return text
    return clean_text(str(raw))


def _normalize_payment(raw) -> str:
    """Normalize any reasonable payment-method spelling to a canonical one."""
    standardized = standardize_payment(raw)
    if standardized:
        return standardized
    text = clean_text(str(raw))
    if text in PAYMENT_METHODS:
        return text
    return text.title()


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def validate_transaction(
    date_value,
    description,
    amount_value,
    category,
    transaction_type,
    payment_method,
    notes="",
) -> dict:
    """Validate one transaction payload and return the normalised record.

    Raises ValidationError with a human-readable message on any problem.
    Amounts are stored as positive numbers; transaction_type carries the
    financial meaning (Income or Expense).
    """
    tx_date = parse_date(date_value)
    amount = parse_amount(amount_value)

    description = clean_text(description)
    if not description:
        raise ValidationError("Description cannot be empty.")

    transaction_type = clean_text(transaction_type).title()
    if transaction_type not in ("Income", "Expense"):
        raise ValidationError(
            "Transaction type must be 'Income' or 'Expense'."
        )

    category = _normalize_category(category)
    if category not in VALID_CATEGORIES:
        valid = (
            ", ".join(INCOME_CATEGORIES)
            if transaction_type == "Income"
            else ", ".join(EXPENSE_CATEGORIES)
        )
        raise ValidationError(
            f"Category '{category}' is not valid for {transaction_type}. "
            f"Valid options: {valid}."
        )

    # Category/type consistency: keep income and expense lists separate.
    if transaction_type == "Income" and category in EXPENSE_CATEGORIES:
        raise ValidationError(f"'{category}' is an expense category, not income.")
    if transaction_type == "Expense" and category in INCOME_CATEGORIES:
        raise ValidationError(f"'{category}' is an income category, not an expense.")

    payment_method = _normalize_payment(payment_method)
    if payment_method not in PAYMENT_METHODS:
        raise ValidationError(
            f"Payment method '{payment_method}' is not valid. "
            f"Valid options: {', '.join(PAYMENT_METHODS)}."
        )

    return {
        "date": tx_date.strftime("%Y-%m-%d"),
        "description": description,
        "amount": amount,
        "category": category,
        "transaction_type": transaction_type,
        "payment_method": payment_method,
        "notes": clean_text(notes),
    }


class TransactionManager:
    """Create / read / update / delete transactions for one user."""

    def __init__(self, db_path=None):
        self.db_path = db_path

    # ------------------------------------------------------------------
    # CREATE
    # ------------------------------------------------------------------
    def add_transaction(self, user_id: int, **fields) -> int:
        """Insert one validated transaction; returns its database id."""
        record = validate_transaction(
            date_value=fields.get("date"),
            description=fields.get("description"),
            amount_value=fields.get("amount"),
            category=fields.get("category"),
            transaction_type=fields.get("transaction_type"),
            payment_method=fields.get("payment_method"),
            notes=fields.get("notes", ""),
        )
        stamp = _now()
        with db_connection(self.db_path) as conn:
            cursor = conn.execute(
                """INSERT INTO transactions
                       (user_id, date, description, category, amount,
                        transaction_type, payment_method, notes,
                        created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    user_id,
                    record["date"],
                    record["description"],
                    record["category"],
                    record["amount"],
                    record["transaction_type"],
                    record["payment_method"],
                    record["notes"],
                    stamp,
                    stamp,
                ),
            )
            return int(cursor.lastrowid)

    # ------------------------------------------------------------------
    # READ
    # ------------------------------------------------------------------
    def get_transaction(self, user_id: int, transaction_id: int):
        """Fetch a single transaction as a dict, or None."""
        with db_connection(self.db_path) as conn:
            row = conn.execute(
                """SELECT id AS transaction_id, date, description, category,
                          amount, transaction_type, payment_method, notes,
                          created_at, updated_at
                   FROM transactions
                   WHERE id = ? AND user_id = ?""",
                (transaction_id, user_id),
            ).fetchone()
        return dict(row) if row else None

    def get_transactions_df(
        self,
        user_id: int,
        start_date=None,
        end_date=None,
        categories=None,
        transaction_type=None,
        payment_methods=None,
        min_amount=None,
        max_amount=None,
        search_text=None,
        order_desc: bool = True,
    ) -> pd.DataFrame:
        """Return transactions as a DataFrame, optionally filtered.

        All filters are optional; every combination is applied with
        parameterised SQL so user data stays isolated and injection-safe.
        """
        query = """SELECT id AS transaction_id, date, description, category,
                          amount, transaction_type, payment_method, notes,
                          created_at, updated_at
                   FROM transactions WHERE user_id = ?"""
        params: list = [user_id]

        if start_date is not None:
            query += " AND date >= ?"
            params.append(pd.Timestamp(start_date).strftime("%Y-%m-%d"))
        if end_date is not None:
            query += " AND date <= ?"
            params.append(pd.Timestamp(end_date).strftime("%Y-%m-%d"))
        if categories:
            placeholders = ",".join("?" for _ in categories)
            query += f" AND category IN ({placeholders})"
            params.extend(categories)
        if transaction_type and transaction_type != "All":
            query += " AND transaction_type = ?"
            params.append(transaction_type)
        if payment_methods:
            placeholders = ",".join("?" for _ in payment_methods)
            query += f" AND payment_method IN ({placeholders})"
            params.extend(payment_methods)
        if min_amount is not None:
            query += " AND amount >= ?"
            params.append(float(min_amount))
        if max_amount is not None:
            query += " AND amount <= ?"
            params.append(float(max_amount))
        if search_text:
            query += " AND (description LIKE ? OR notes LIKE ?)"
            like = f"%{search_text}%"
            params.extend([like, like])

        query += " ORDER BY date DESC, id DESC" if order_desc else " ORDER BY date, id"

        with db_connection(self.db_path) as conn:
            df = pd.read_sql_query(query, conn, params=params)

        if df.empty:
            return pd.DataFrame(
                columns=[
                    "transaction_id", "date", "description", "category",
                    "amount", "transaction_type", "payment_method", "notes",
                    "created_at", "updated_at",
                ]
            )
        df["date"] = pd.to_datetime(df["date"])
        df["amount"] = df["amount"].astype(float)
        return df

    def count_transactions(self, user_id: int) -> int:
        with db_connection(self.db_path) as conn:
            row = conn.execute(
                "SELECT COUNT(*) AS n FROM transactions WHERE user_id = ?",
                (user_id,),
            ).fetchone()
        return int(row["n"])

    # ------------------------------------------------------------------
    # UPDATE
    # ------------------------------------------------------------------
    def update_transaction(self, user_id: int, transaction_id: int, **fields) -> bool:
        """Update an existing transaction after validating the new values.

        Accepts any subset of: date, description, amount, category,
        transaction_type, payment_method, notes. Returns True when a row
        was updated.
        """
        current = self.get_transaction(user_id, transaction_id)
        if current is None:
            raise ValidationError("Transaction not found for this user.")

        merged = {
            "date": fields.get("date", current["date"]),
            "description": fields.get("description", current["description"]),
            "amount": fields.get("amount", current["amount"]),
            "category": fields.get("category", current["category"]),
            "transaction_type": fields.get("transaction_type", current["transaction_type"]),
            "payment_method": fields.get("payment_method", current["payment_method"]),
            "notes": fields.get("notes", current["notes"]),
        }
        record = validate_transaction(
            date_value=merged["date"],
            description=merged["description"],
            amount_value=merged["amount"],
            category=merged["category"],
            transaction_type=merged["transaction_type"],
            payment_method=merged["payment_method"],
            notes=merged["notes"],
        )
        with db_connection(self.db_path) as conn:
            cursor = conn.execute(
                """UPDATE transactions
                   SET date = ?, description = ?, category = ?, amount = ?,
                       transaction_type = ?, payment_method = ?, notes = ?,
                       updated_at = ?
                   WHERE id = ? AND user_id = ?""",
                (
                    record["date"], record["description"], record["category"],
                    record["amount"], record["transaction_type"],
                    record["payment_method"], record["notes"], _now(),
                    transaction_id, user_id,
                ),
            )
            return cursor.rowcount > 0

    # ------------------------------------------------------------------
    # DELETE
    # ------------------------------------------------------------------
    def delete_transaction(self, user_id: int, transaction_id: int) -> bool:
        """Delete one transaction belonging to the user."""
        with db_connection(self.db_path) as conn:
            cursor = conn.execute(
                "DELETE FROM transactions WHERE id = ? AND user_id = ?",
                (transaction_id, user_id),
            )
            return cursor.rowcount > 0

    def delete_all_transactions(self, user_id: int) -> int:
        """Remove every transaction for a user (used by 'clear demo data')."""
        with db_connection(self.db_path) as conn:
            cursor = conn.execute(
                "DELETE FROM transactions WHERE user_id = ?", (user_id,)
            )
            return cursor.rowcount

    # ------------------------------------------------------------------
    # DUPLICATE DETECTION (used by the importer)
    # ------------------------------------------------------------------
    def find_existing_duplicates(self, user_id: int, candidate_df: pd.DataFrame) -> pd.Series:
        """Flag rows of candidate_df that already exist in the database.

        A duplicate matches on (date, description, category, amount,
        transaction_type, payment_method). Returns a boolean Series aligned
        with candidate_df.
        """
        if candidate_df.empty:
            return pd.Series(dtype=bool)

        existing = self.get_transactions_df(user_id)
        if existing.empty:
            return pd.Series(False, index=candidate_df.index)

        key_cols = ["date", "description", "category", "amount",
                    "transaction_type", "payment_method"]

        existing = existing.copy()
        existing["date"] = pd.to_datetime(existing["date"]).dt.strftime("%Y-%m-%d")
        existing["amount"] = existing["amount"].astype(float).round(2)
        candidates = candidate_df.copy()
        candidates["date"] = pd.to_datetime(candidates["date"]).dt.strftime("%Y-%m-%d")
        candidates["amount"] = candidates["amount"].astype(float).round(2)

        existing_keys = set(
            map(tuple, existing[key_cols].astype(str).itertuples(index=False))
        )
        candidate_keys = list(
            map(tuple, candidates[key_cols].astype(str).itertuples(index=False))
        )
        return pd.Series([k in existing_keys for k in candidate_keys],
                         index=candidate_df.index)
