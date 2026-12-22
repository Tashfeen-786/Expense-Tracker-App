"""
Tests 2-6: transaction CRUD, duplicate handling and validation.
"""

import pandas as pd
import pytest

from src.transactions.manager import TransactionManager, validate_transaction
from src.utils import ValidationError


class TestValidation:
    def test_valid_payload_normalises(self):
        record = validate_transaction(
            "2025-01-05", "  Dinner   out ", "₹1,250.50", "Food",
            "expense", "upi", "  tasty  ",
        )
        assert record["amount"] == 1250.50
        assert record["description"] == "Dinner out"
        assert record["transaction_type"] == "Expense"
        assert record["payment_method"] == "UPI"
        assert record["date"] == "2025-01-05"

    def test_zero_amount_rejected(self):
        with pytest.raises(ValidationError):
            validate_transaction("2025-01-05", "x", 0, "Food",
                                 "Expense", "Cash")

    def test_negative_amount_rejected(self):
        with pytest.raises(ValidationError):
            validate_transaction("2025-01-05", "x", -10, "Food",
                                 "Expense", "Cash")

    def test_non_numeric_amount_rejected(self):
        with pytest.raises(ValidationError):
            validate_transaction("2025-01-05", "x", "abc", "Food",
                                 "Expense", "Cash")

    def test_invalid_date_rejected(self):
        with pytest.raises(ValidationError):
            validate_transaction("35/45/2025", "x", 10, "Food",
                                 "Expense", "Cash")

    def test_invalid_type_rejected(self):
        with pytest.raises(ValidationError):
            validate_transaction("2025-01-05", "x", 10, "Food",
                                 "Transfer", "Cash")

    def test_invalid_category_rejected(self):
        with pytest.raises(ValidationError):
            validate_transaction("2025-01-05", "x", 10, "Bananas",
                                 "Expense", "Cash")

    def test_type_category_mismatch_rejected(self):
        with pytest.raises(ValidationError):
            validate_transaction("2025-01-05", "x", 10, "Food",
                                 "Income", "Cash")
        with pytest.raises(ValidationError):
            validate_transaction("2025-01-05", "x", 10, "Salary",
                                 "Expense", "Cash")

    def test_invalid_payment_method_rejected(self):
        with pytest.raises(ValidationError):
            validate_transaction("2025-01-05", "x", 10, "Food",
                                 "Expense", "Barter")

    def test_empty_description_rejected(self):
        with pytest.raises(ValidationError):
            validate_transaction("2025-01-05", "   ", 10, "Food",
                                 "Expense", "Cash")

    def test_day_first_dates_accepted(self):
        record = validate_transaction("05/01/2025", "Lunch", 300, "Food",
                                      "Expense", "Cash")
        assert record["date"] == "2025-01-05"


class TestCRUD:
    def test_create_and_read(self, user_id, manager):
        tx_id = manager.add_transaction(
            user_id, date="2025-01-05", description="Groceries",
            amount=2400.55, category="Groceries", transaction_type="Expense",
            payment_method="UPI", notes="monthly stock",
        )
        row = manager.get_transaction(user_id, tx_id)
        assert row["amount"] == 2400.55
        assert row["category"] == "Groceries"
        assert row["notes"] == "monthly stock"

    def test_edit_transaction(self, seeded_user, manager):
        df = manager.get_transactions_df(seeded_user)
        tx_id = int(df.iloc[0]["transaction_id"])
        ok = manager.update_transaction(
            seeded_user, tx_id, amount=999.99, category="Shopping",
        )
        assert ok is True
        row = manager.get_transaction(seeded_user, tx_id)
        assert row["amount"] == 999.99
        assert row["category"] == "Shopping"

    def test_edit_invalid_value_rejected(self, seeded_user, manager):
        df = manager.get_transactions_df(seeded_user)
        tx_id = int(df.iloc[0]["transaction_id"])
        with pytest.raises(ValidationError):
            manager.update_transaction(seeded_user, tx_id, amount=-5)

    def test_delete_transaction(self, seeded_user, manager):
        df = manager.get_transactions_df(seeded_user)
        tx_id = int(df.iloc[0]["transaction_id"])
        assert manager.delete_transaction(seeded_user, tx_id) is True
        assert manager.get_transaction(seeded_user, tx_id) is None
        assert manager.delete_transaction(seeded_user, tx_id) is False

    def test_filters_date_range(self, seeded_user, manager):
        df = manager.get_transactions_df(
            seeded_user, start_date="2025-02-01", end_date="2025-02-28"
        )
        assert set(df["year_month"] if "year_month" in df else
                   pd.to_datetime(df["date"]).dt.strftime("%Y-%m")) == {"2025-02"}

    def test_filters_type_and_category(self, seeded_user, manager):
        df = manager.get_transactions_df(
            seeded_user, transaction_type="Income"
        )
        assert (df["transaction_type"] == "Income").all()
        df = manager.get_transactions_df(seeded_user, categories=["Rent"])
        assert (df["category"] == "Rent").all()

    def test_filters_payment_method_and_amount(self, seeded_user, manager):
        df = manager.get_transactions_df(
            seeded_user, payment_methods=["Credit Card"]
        )
        assert (df["payment_method"] == "Credit Card").all()
        df = manager.get_transactions_df(
            seeded_user, min_amount=1000, max_amount=5000
        )
        assert ((df["amount"] >= 1000) & (df["amount"] <= 5000)).all()

    def test_search_text(self, seeded_user, manager):
        df = manager.get_transactions_df(seeded_user, search_text="salary")
        assert len(df) == 3

    def test_count(self, seeded_user, manager):
        assert manager.count_transactions(seeded_user) == 11

    def test_duplicate_detection_in_database(self, user_id, manager):
        payload = dict(
            date="2025-01-15", description="Exact duplicate check",
            amount=300, category="Food", transaction_type="Expense",
            payment_method="UPI",
        )
        manager.add_transaction(user_id, **payload)
        import pandas as pd

        candidate_df = pd.DataFrame([payload])
        dup_mask = manager.find_existing_duplicates(user_id, candidate_df)
        assert bool(dup_mask.iloc[0]) is True

        different = pd.DataFrame([{**payload, "amount": 301}])
        dup_mask2 = manager.find_existing_duplicates(user_id, different)
        assert bool(dup_mask2.iloc[0]) is False

