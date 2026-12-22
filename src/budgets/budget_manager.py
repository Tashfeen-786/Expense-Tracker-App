"""
Monthly budget management: CRUD + utilisation status.

Budgets are stored per (user, month, category) where category can be
'All Categories'. Actual spending is always computed from stored
transactions for the selected month - budgets never fabricate numbers.

Alert thresholds (approaching / nearly exhausted / exceeded) are
configurable per user and stored in the settings table. Warnings are
suppressed when there is insufficient transaction information.
"""

from __future__ import annotations

from datetime import datetime

import pandas as pd

from src.config import (
    BUDGET_ALL_CATEGORY,
    BUDGET_THRESHOLD_KEYS,
    DEFAULT_APPROACHING_THRESHOLD,
    DEFAULT_WARNING_THRESHOLD,
    EXPENSE_CATEGORIES,
)
from src.database.connection import db_connection
from src.utils import ValidationError, month_label, safe_divide

VALID_BUDGET_CATEGORIES = [BUDGET_ALL_CATEGORY] + EXPENSE_CATEGORIES


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


class BudgetManager:
    """Create / update / delete monthly budgets and compute their status."""

    def __init__(self, db_path=None):
        self.db_path = db_path

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------
    def set_budget(self, user_id: int, month: str, category: str,
                   amount) -> int:
        """Create or update (upsert) one budget. Returns budget id."""
        month = str(month).strip()
        category = str(category).strip()
        if not month or "-" not in month:
            raise ValidationError("Budget month must be in 'YYYY-MM' format.")
        try:
            amount = round(float(amount), 2)
        except (TypeError, ValueError) as exc:
            raise ValidationError("Budget amount must be a number.") from exc
        if amount <= 0:
            raise ValidationError("Budget amount must be greater than zero.")
        if category not in VALID_BUDGET_CATEGORIES:
            raise ValidationError(
                f"Budget category must be '{BUDGET_ALL_CATEGORY}' or one of: "
                f"{', '.join(EXPENSE_CATEGORIES)}."
            )
        stamp = _now()
        with db_connection(self.db_path) as conn:
            existing = conn.execute(
                """SELECT id FROM budgets
                   WHERE user_id = ? AND month = ? AND category = ?""",
                (user_id, month, category),
            ).fetchone()
            if existing:
                conn.execute(
                    """UPDATE budgets SET amount = ?, updated_at = ?
                       WHERE id = ?""",
                    (amount, stamp, existing["id"]),
                )
                return int(existing["id"])
            cursor = conn.execute(
                """INSERT INTO budgets
                       (user_id, month, category, amount, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (user_id, month, category, amount, stamp, stamp),
            )
            return int(cursor.lastrowid)

    def delete_budget(self, user_id: int, budget_id: int) -> bool:
        with db_connection(self.db_path) as conn:
            cursor = conn.execute(
                "DELETE FROM budgets WHERE id = ? AND user_id = ?",
                (budget_id, user_id),
            )
            return cursor.rowcount > 0

    def get_budgets(self, user_id: int, month: str | None = None) -> pd.DataFrame:
        """Budgets for a user, optionally restricted to one month."""
        query = """SELECT id, month, category, amount, created_at, updated_at
                   FROM budgets WHERE user_id = ?"""
        params: list = [user_id]
        if month:
            query += " AND month = ?"
            params.append(month)
        query += " ORDER BY month DESC, category"
        with db_connection(self.db_path) as conn:
            df = pd.read_sql_query(query, conn, params=params)
        if df.empty:
            return pd.DataFrame(columns=["id", "month", "category", "amount",
                                         "created_at", "updated_at"])
        return df

    def budget_months(self, user_id: int) -> list[str]:
        """Months that have at least one budget, newest first."""
        with db_connection(self.db_path) as conn:
            rows = conn.execute(
                """SELECT DISTINCT month FROM budgets WHERE user_id = ?
                   ORDER BY month DESC""",
                (user_id,),
            ).fetchall()
        return [r["month"] for r in rows]

    # ------------------------------------------------------------------
    # THRESHOLD SETTINGS
    # ------------------------------------------------------------------
    def get_thresholds(self, user_id: int) -> dict:
        """Return the user's alert thresholds (defaults when unset)."""
        with db_connection(self.db_path) as conn:
            rows = conn.execute(
                "SELECT key, value FROM settings WHERE user_id = ?",
                (user_id,),
            ).fetchall()
        stored = {r["key"]: r["value"] for r in rows}
        try:
            approaching = float(
                stored.get(BUDGET_THRESHOLD_KEYS["approaching"],
                           DEFAULT_APPROACHING_THRESHOLD)
            )
        except (TypeError, ValueError):
            approaching = DEFAULT_APPROACHING_THRESHOLD
        try:
            warning = float(
                stored.get(BUDGET_THRESHOLD_KEYS["warning"],
                           DEFAULT_WARNING_THRESHOLD)
            )
        except (TypeError, ValueError):
            warning = DEFAULT_WARNING_THRESHOLD
        return {"approaching": approaching, "warning": warning}

    def set_thresholds(self, user_id: int, approaching: float,
                       warning: float) -> None:
        """Persist alert thresholds (validated, 0-100)."""
        approaching = float(approaching)
        warning = float(warning)
        if not (0 < approaching <= 100 and 0 < warning <= 100):
            raise ValidationError("Thresholds must be between 0 and 100.")
        if approaching >= warning:
            raise ValidationError(
                "The 'approaching' threshold must be below the "
                "'nearly exhausted' threshold."
            )
        stamp = _now()
        with db_connection(self.db_path) as conn:
            for key, value in (
                (BUDGET_THRESHOLD_KEYS["approaching"], approaching),
                (BUDGET_THRESHOLD_KEYS["warning"], warning),
            ):
                conn.execute(
                    """INSERT INTO settings (user_id, key, value, updated_at)
                       VALUES (?, ?, ?, ?)
                       ON CONFLICT(user_id, key)
                       DO UPDATE SET value = excluded.value,
                                     updated_at = excluded.updated_at""",
                    (user_id, key, str(value), stamp),
                )

    # ------------------------------------------------------------------
    # STATUS CALCULATION
    # ------------------------------------------------------------------
    def budget_status(self, user_id: int, month: str,
                      transactions_df: pd.DataFrame) -> pd.DataFrame:
        """Compute budget vs actual spending for every budget of a month.

        Returns one row per budget with: budget_amount, spent, remaining,
        percent_used, status. Status values:
        - 'No Data'      : no expense transactions exist for that scope
        - 'On Track'     : below the approaching threshold
        - 'Approaching'  : >= approaching threshold
        - 'Nearly Exhausted': >= warning threshold but still under 100%
        - 'Exceeded'     : over 100%
        """
        budgets = self.get_budgets(user_id, month)
        thresholds = self.get_thresholds(user_id)
        # Empty input still needs proper columns so scope filters work
        month_expenses = transactions_df.iloc[0:0].copy()
        if not transactions_df.empty:
            expenses = transactions_df[
                transactions_df["transaction_type"] == "Expense"
            ].copy()
            # Accept raw DataFrames too: derive year_month from the date
            if "year_month" not in expenses.columns:
                expenses["year_month"] = pd.to_datetime(
                    expenses["date"]
                ).dt.strftime("%Y-%m")
            month_expenses = expenses[expenses["year_month"] == month]

        rows = []
        for _, budget in budgets.iterrows():
            if budget["category"] == BUDGET_ALL_CATEGORY:
                spent_series = month_expenses["amount"]
                scope = BUDGET_ALL_CATEGORY
            else:
                spent_series = month_expenses[
                    month_expenses["category"] == budget["category"]
                ]["amount"]
                scope = budget["category"]

            spent = round(float(spent_series.sum()), 2) if not spent_series.empty else 0.0
            remaining = round(float(budget["amount"]) - spent, 2)

            if month_expenses.empty:
                # No expense transactions exist for this month at all:
                # report 'No Data', never a fabricated warning.
                pct = None
                status = "No Data"
            else:
                pct = safe_divide(spent, budget["amount"])
                pct = None if pct is None else round(pct * 100, 1)

            if month_expenses.empty:
                status = "No Data"  # keep the transparent status
            elif pct is None:
                status = "No Data"
            elif pct >= 100:
                status = "Exceeded"
            elif pct >= thresholds["warning"]:
                status = "Nearly Exhausted"
            elif pct >= thresholds["approaching"]:
                status = "Approaching"
            else:
                status = "On Track"

            rows.append({
                "budget_id": int(budget["id"]),
                "month": budget["month"],
                "month_label": month_label(budget["month"]),
                "category": scope,
                "budget_amount": round(float(budget["amount"]), 2),
                "spent": spent,
                "remaining": remaining,
                "percent_used": pct,
                "status": status,
            })
        return pd.DataFrame(rows)

    def month_has_data(self, user_id: int, month: str) -> bool:
        """True when at least one budget exists for the month."""
        return not self.get_budgets(user_id, month).empty
