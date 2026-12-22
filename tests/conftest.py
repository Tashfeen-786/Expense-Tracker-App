"""
Shared pytest fixtures.

Each test runs against a temporary SQLite database so tests never touch
the real application database.
"""

import sys
from pathlib import Path

import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.database.connection import init_db, reset_db  # noqa: E402
from src.database.user_repository import create_user  # noqa: E402
from src.transactions.manager import TransactionManager  # noqa: E402


@pytest.fixture()
def temp_db(tmp_path):
    """A fresh, initialised temporary database path."""
    db = tmp_path / "test_expense.db"
    init_db(db)
    yield db
    reset_db(db)


@pytest.fixture()
def user_id(temp_db):
    """A registered test user."""
    return create_user("testuser", "Test User", "secret123", temp_db)


@pytest.fixture()
def manager(temp_db):
    return TransactionManager(temp_db)


@pytest.fixture()
def seeded_user(user_id, manager):
    """A user with a known set of transactions across 3 months."""
    transactions = [
        dict(date="2025-01-01", description="Monthly salary", category="Salary",
             amount=60000, transaction_type="Income", payment_method="Bank Transfer"),
        dict(date="2025-01-05", description="Groceries big shop", category="Groceries",
             amount=2400, transaction_type="Expense", payment_method="UPI"),
        dict(date="2025-01-07", description="Dinner out", category="Food",
             amount=800, transaction_type="Expense", payment_method="Cash"),
        dict(date="2025-01-01", description="House rent", category="Rent",
             amount=15000, transaction_type="Expense", payment_method="Bank Transfer"),
        dict(date="2025-02-01", description="Monthly salary", category="Salary",
             amount=60000, transaction_type="Income", payment_method="Bank Transfer"),
        dict(date="2025-02-03", description="Netflix subscription", category="Subscriptions",
             amount=649, transaction_type="Expense", payment_method="Credit Card"),
        dict(date="2025-02-10", description="Cab rides", category="Transport",
             amount=450, transaction_type="Expense", payment_method="UPI"),
        dict(date="2025-02-12", description="Big TV purchase", category="Shopping",
             amount=45000, transaction_type="Expense", payment_method="Credit Card"),
        dict(date="2025-03-01", description="Monthly salary", category="Salary",
             amount=62000, transaction_type="Income", payment_method="Bank Transfer"),
        dict(date="2025-03-04", description="Freelance invoice", category="Freelance",
             amount=9000, transaction_type="Income", payment_method="Bank Transfer"),
        dict(date="2025-03-06", description="Electricity bill", category="Bills",
             amount=1750, transaction_type="Expense", payment_method="UPI"),
    ]
    for tx in transactions:
        manager.add_transaction(user_id, **tx)
    return user_id


@pytest.fixture()
def dirty_dataframe():
    """A deliberately messy import DataFrame with recoverable + bad rows."""
    return pd.DataFrame(
        {
            "Date": ["2025-01-05", "05/01/2025", "not a date", "2025-01-08",
                     "2025-01-09", "2025-01-10", "", "2025-01-12"],
            "Description": ["Grocery shopping", "Lunch", "Mystery row",
                             "Cab ride", "Movie tickets", "Salary",
                             "Empty-ish row", "Medicines"],
            "Category": ["Groceries", "food", "Fod", "Transport",
                         "Entertainment", "Salary", "Food", "Healthcare"],
            "Amount": ["1,250.50", 300, 500, -50, "₹600", 0, 100, 480],
            "Transaction Type": ["Expense", "expense", "Expense", "Expense",
                                 "Expense", "Income", "Expense", "debit"],
            "Payment Method": ["UPI", "cash", "UPI", "UPI", "Paytm",
                               "Bank Transfer", "UPI", "Credit Card"],
            "Notes": ["", "", "", "", "", "", "", "pharmacy"],
        }
    )
