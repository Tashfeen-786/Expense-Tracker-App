"""
Session state helpers shared by all pages.

Holds the signed-in user, the global period filter and a cached,
feature-enriched transactions DataFrame. Any write operation bumps
`data_version` so the cache refreshes immediately - the database is
always the source of truth.
"""

from __future__ import annotations

from datetime import date

import pandas as pd
import streamlit as st

from src.config import DB_PATH, PROCESSED_DATA_DIR
from src.preprocessing.features import add_time_features
from src.transactions.manager import TransactionManager

SAMPLE_CSV = PROCESSED_DATA_DIR / "sample_transactions_clean.csv"


def manager() -> TransactionManager:
    return TransactionManager(DB_PATH)


def current_user() -> dict | None:
    return st.session_state.get("user")


def bump_data_version() -> None:
    st.session_state["data_version"] = \
        st.session_state.get("data_version", 0) + 1


@st.cache_data(show_spinner=False)
def _load_transactions(user_id: int, version: int) -> pd.DataFrame:
    """Load + enrich all transactions for a user (cached per version)."""
    df = TransactionManager(DB_PATH).get_transactions_df(user_id)
    if df.empty:
        return df
    return add_time_features(df)


def all_transactions() -> pd.DataFrame:
    user = current_user()
    if user is None:
        return pd.DataFrame()
    return _load_transactions(
        user["id"], st.session_state.get("data_version", 0)
    )


def data_bounds() -> tuple[date, date] | None:
    df = all_transactions()
    if df.empty:
        return None
    dates = pd.to_datetime(df["date"])
    return dates.min().date(), dates.max().date()


def init_period_filters() -> None:
    """Set default global period filter (full data range) once."""
    if "period_start" in st.session_state and "period_end" in st.session_state:
        return
    bounds = data_bounds()
    if bounds:
        st.session_state["period_start"] = bounds[0]
        st.session_state["period_end"] = bounds[1]
    else:
        today = date.today()
        first = today.replace(day=1)
        st.session_state["period_start"] = first
        st.session_state["period_end"] = today


def get_period_df() -> pd.DataFrame:
    """Transactions for the user filtered by the sidebar period."""
    df = all_transactions()
    if df.empty:
        return df
    start = st.session_state.get("period_start")
    end = st.session_state.get("period_end")
    if start:
        df = df[pd.to_datetime(df["date"]) >= pd.Timestamp(start)]
    if end:
        df = df[pd.to_datetime(df["date"]) <= pd.Timestamp(end)]
    return df


def period_label() -> str:
    start = st.session_state.get("period_start")
    end = st.session_state.get("period_end")
    if not start or not end:
        return "All data"
    return f"{pd.Timestamp(start):%d %b %Y} – {pd.Timestamp(end):%d %b %Y}"


def has_data() -> bool:
    return not all_transactions().empty


# ---------------------------------------------------------------------------
# Sample dataset seeding (always synthetic, clearly labelled)
# ---------------------------------------------------------------------------
def seed_sample_data(user_id: int, with_budgets: bool = True) -> int:
    """Import the synthetic sample dataset into the user's account.

    Used for the guest/demo account automatically and via a button for
    other accounts. Returns the number of transactions inserted.
    """
    from src.transactions.importer import import_dataframe

    if not SAMPLE_CSV.exists():
        return 0
    sample = pd.read_csv(SAMPLE_CSV)
    result = import_dataframe(sample, user_id, DB_PATH)
    if with_budgets and result.imported_count:
        from src.budgets.budget_manager import BudgetManager

        budgets = BudgetManager(DB_PATH)
        demo_budgets = [
            ("2025-12", "All Categories", 65000),
            ("2025-12", "Food", 7000),
            ("2025-12", "Shopping", 9000),
            ("2025-12", "Transport", 4000),
            ("2025-12", "Entertainment", 3500),
        ]
        for month, category, amount in demo_budgets:
            budgets.set_budget(user_id, month, category, amount)
    bump_data_version()
    return result.imported_count
