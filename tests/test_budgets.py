"""
Tests 16-17: budget CRUD, calculations and alerts.
"""

import pandas as pd
import pytest

from src.budgets.budget_manager import BudgetManager
from src.utils import ValidationError


@pytest.fixture()
def budgets(temp_db, user_id):
    return BudgetManager(temp_db)


@pytest.fixture()
def january_expenses(manager, user_id):
    """Jan 2025 expenses totalling 5000: Food 3000, Transport 2000."""
    rows = [
        ("2025-01-03", "Lunch", "Food", 1500, "UPI"),
        ("2025-01-05", "Dinner", "Food", 1500, "Cash"),
        ("2025-01-08", "Cabs", "Transport", 2000, "UPI"),
    ]
    for date, desc, cat, amount, pay in rows:
        manager.add_transaction(
            user_id, date=date, description=desc, category=cat,
            amount=amount, transaction_type="Expense", payment_method=pay,
        )
    return manager.get_transactions_df(user_id)


class TestBudgetCRUD:
    def test_set_and_get(self, budgets, user_id):
        budgets.set_budget(user_id, "2025-01", "Food", 5000)
        df = budgets.get_budgets(user_id, "2025-01")
        assert len(df) == 1
        assert df.iloc[0]["amount"] == 5000
        assert df.iloc[0]["category"] == "Food"

    def test_upsert_updates_existing(self, budgets, user_id):
        budgets.set_budget(user_id, "2025-01", "Food", 5000)
        budgets.set_budget(user_id, "2025-01", "Food", 6000)
        df = budgets.get_budgets(user_id, "2025-01")
        assert len(df) == 1  # no duplicate row
        assert df.iloc[0]["amount"] == 6000

    def test_all_categories_budget_allowed(self, budgets, user_id):
        budgets.set_budget(user_id, "2025-01", "All Categories", 40000)
        df = budgets.get_budgets(user_id, "2025-01")
        assert df.iloc[0]["category"] == "All Categories"

    def test_delete_budget(self, budgets, user_id):
        bid = budgets.set_budget(user_id, "2025-01", "Food", 5000)
        assert budgets.delete_budget(user_id, bid) is True
        assert budgets.get_budgets(user_id, "2025-01").empty

    def test_invalid_amount_rejected(self, budgets, user_id):
        with pytest.raises(ValidationError):
            budgets.set_budget(user_id, "2025-01", "Food", 0)
        with pytest.raises(ValidationError):
            budgets.set_budget(user_id, "2025-01", "Food", -100)

    def test_invalid_month_rejected(self, budgets, user_id):
        with pytest.raises(ValidationError):
            budgets.set_budget(user_id, "January", "Food", 1000)

    def test_invalid_category_rejected(self, budgets, user_id):
        with pytest.raises(ValidationError):
            budgets.set_budget(user_id, "2025-01", "Bananas", 1000)

    def test_persistence_across_instances(self, temp_db, user_id):
        b1 = BudgetManager(temp_db)
        b1.set_budget(user_id, "2025-02", "Rent", 16000)
        b2 = BudgetManager(temp_db)  # fresh connection
        assert not b2.get_budgets(user_id, "2025-02").empty


class TestBudgetStatus:
    def test_spent_and_remaining(self, budgets, user_id, january_expenses):
        budgets.set_budget(user_id, "2025-01", "Food", 4000)
        status = budgets.budget_status(user_id, "2025-01", january_expenses)
        row = status[status["category"] == "Food"].iloc[0]
        assert row["spent"] == 3000
        assert row["remaining"] == 1000
        assert row["percent_used"] == 75.0

    def test_all_categories_budget_sums_everything(
        self, budgets, user_id, january_expenses
    ):
        budgets.set_budget(user_id, "2025-01", "All Categories", 10000)
        status = budgets.budget_status(user_id, "2025-01", january_expenses)
        row = status[status["category"] == "All Categories"].iloc[0]
        assert row["spent"] == 5000
        assert row["percent_used"] == 50.0

    def test_status_on_track(self, budgets, user_id, january_expenses):
        budgets.set_budget(user_id, "2025-01", "Transport", 10000)  # 20% used
        status = budgets.budget_status(user_id, "2025-01", january_expenses)
        assert status.iloc[0]["status"] == "On Track"

    def test_status_approaching_alert(self, budgets, user_id, january_expenses):
        budgets.set_budget(user_id, "2025-01", "Food", 4000)  # exactly 75%
        status = budgets.budget_status(user_id, "2025-01", january_expenses)
        assert status.iloc[0]["status"] == "Approaching"

    def test_status_nearly_exhausted_alert(
        self, budgets, user_id, january_expenses
    ):
        budgets.set_budget(user_id, "2025-01", "Food", 3100)  # ~96.8%
        status = budgets.budget_status(user_id, "2025-01", january_expenses)
        assert status.iloc[0]["status"] == "Nearly Exhausted"

    def test_status_exceeded_alert(self, budgets, user_id, january_expenses):
        budgets.set_budget(user_id, "2025-01", "Transport", 1000)  # 200%
        status = budgets.budget_status(user_id, "2025-01", january_expenses)
        row = status[status["category"] == "Transport"].iloc[0]
        assert row["status"] == "Exceeded"
        assert row["remaining"] == -1000

    def test_no_data_no_fake_warning(self, budgets, user_id, manager):
        """No expense transactions for the month -> status 'No Data'."""
        budgets.set_budget(user_id, "2025-06", "Food", 3000)
        empty_df = manager.get_transactions_df(user_id)
        status = budgets.budget_status(user_id, "2025-06", empty_df)
        assert status.iloc[0]["status"] == "No Data"
        assert status.iloc[0]["percent_used"] is None

    def test_configurable_thresholds(self, budgets, user_id, january_expenses):
        budgets.set_thresholds(user_id, approaching=50, warning=60)
        budgets.set_budget(user_id, "2025-01", "Food", 5000)  # 60% used
        status = budgets.budget_status(user_id, "2025-01", january_expenses)
        assert status.iloc[0]["status"] == "Nearly Exhausted"

    def test_threshold_validation(self, budgets, user_id):
        with pytest.raises(ValidationError):
            budgets.set_thresholds(user_id, approaching=90, warning=80)
        with pytest.raises(ValidationError):
            budgets.set_thresholds(user_id, approaching=120, warning=150)

    def test_income_ignored_in_budget_spent(
        self, budgets, user_id, january_expenses, manager
    ):
        manager.add_transaction(
            user_id, date="2025-01-01", description="Salary", amount=60000,
            category="Salary", transaction_type="Income",
            payment_method="Bank Transfer",
        )
        budgets.set_budget(user_id, "2025-01", "All Categories", 20000)
        status = budgets.budget_status(user_id, "2025-01",
                                       manager.get_transactions_df(user_id))
        row = status[status["category"] == "All Categories"].iloc[0]
        assert row["spent"] == 5000  # income never counts as spending
