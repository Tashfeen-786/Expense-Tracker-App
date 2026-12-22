"""
Tests for cleaning, feature engineering and data-quality reporting.
"""

import numpy as np
import pandas as pd

from src.preprocessing.cleaning import (
    clean_transactions,
    standardize_category,
    standardize_payment,
    standardize_type,
)
from src.preprocessing.features import add_time_features, monthly_period_summary


class TestStandardizers:
    def test_category_aliases(self):
        assert standardize_category("food") == "Food"
        assert standardize_category("  FOOD ") == "Food"
        assert standardize_category("dining out") == "Food"
        assert standardize_category("salary credit") == "Salary"
        assert standardize_category("gpay bill") is None  # unknown

    def test_payment_aliases(self):
        assert standardize_payment("gpay") == "UPI"
        assert standardize_payment("CREDIT CARD") == "Credit Card"
        assert standardize_payment("neft") == "Bank Transfer"
        assert standardize_payment("pigeon post") is None

    def test_type_aliases(self):
        assert standardize_type("debit") == "Expense"
        assert standardize_type("CREDIT") == "Income"
        assert standardize_type("Expnse") is None


class TestCleaning:
    def test_clean_pipeline_counts(self, dirty_dataframe):
        clean_df, report = clean_transactions(dirty_dataframe)
        assert report["original_rows"] == 8
        assert report["valid_rows"] == len(clean_df)
        assert report["valid_rows"] + report["invalid_rows"] \
            + report["duplicate_rows_in_file"] == report["original_rows"]

    def test_recoverable_rows_cleaned(self, dirty_dataframe):
        clean_df, _ = clean_transactions(dirty_dataframe)
        # 'food' -> Food, 'cash' -> Cash, "1,250.50" -> 1250.50, 'debit' -> Expense
        assert (clean_df["amount"] > 0).all()
        assert set(clean_df["transaction_type"]) <= {"Income", "Expense"}

    def test_empty_and_missing_values(self):
        df = pd.DataFrame({
            "date": [None, "2025-01-02"],
            "description": [None, "Coffee"],
            "category": ["Food", "Food"],
            "amount": [np.nan, 120],
            "transaction_type": ["Expense", "Expense"],
            "payment_method": ["Cash", "Cash"],
            "notes": ["", ""],
        })
        clean_df, report = clean_transactions(df)
        assert len(clean_df) == 1  # first row has no valid date/amount
        assert report["invalid_rows"] >= 1

    def test_all_empty_rows_dropped(self):
        df = pd.DataFrame({
            "date": [np.nan, "2025-01-05"],
            "description": [np.nan, "Tea"],
            "category": [np.nan, "Food"],
            "amount": [np.nan, 20],
            "transaction_type": [np.nan, "Expense"],
            "payment_method": [np.nan, "Cash"],
        })
        clean_df, report = clean_transactions(df)
        assert len(clean_df) == 1
        assert any("empty" in r["reason"] for r in report["rejected"])

    def test_missing_value_summary(self, dirty_dataframe):
        _, report = clean_transactions(dirty_dataframe)
        assert "missing_values" in report
        assert isinstance(report["missing_values"], dict)

    def test_duplicate_rows_in_file_detected(self):
        df = pd.DataFrame({
            "date": ["2025-01-05", "2025-01-05"],
            "description": ["Tea", "Tea"],
            "category": ["Food", "Food"],
            "amount": [20, 20],
            "transaction_type": ["Expense", "Expense"],
            "payment_method": ["Cash", "Cash"],
        })
        clean_df, report = clean_transactions(df)
        assert len(clean_df) == 1
        assert report["duplicate_rows_in_file"] == 1


class TestFeatureEngineering:
    def test_time_features(self):
        df = pd.DataFrame({
            "date": pd.to_datetime(["2025-01-05", "2025-12-31"]),
            "description": ["A", "B"],
            "category": ["Food", "Salary"],
            "amount": [100.0, 5000.0],
            "transaction_type": ["Expense", "Income"],
            "payment_method": ["Cash", "Bank Transfer"],
        })
        out = add_time_features(df)
        assert out.iloc[0]["year"] == 2025
        assert out.iloc[0]["month"] == 1
        assert out.iloc[0]["month_name"] == "Jan"
        assert out.iloc[0]["year_month"] == "2025-01"
        assert out.iloc[0]["weekday"] == "Sunday"
        assert out.iloc[0]["day_of_month"] == 5
        assert out.iloc[0]["is_expense"] == 1
        assert out.iloc[0]["is_income"] == 0
        assert out.iloc[0]["signed_amount"] == -100.0
        assert out.iloc[1]["signed_amount"] == 5000.0

    def test_monthly_period_summary_savings(self):
        df = pd.DataFrame({
            "date": pd.to_datetime(
                ["2025-01-01", "2025-01-10", "2025-02-01", "2025-02-05"]),
            "description": ["S", "E", "S", "E"],
            "category": ["Salary", "Food", "Salary", "Food"],
            "amount": [5000.0, 1500.0, 4000.0, 5000.0],
            "transaction_type": ["Income", "Expense", "Income", "Expense"],
            "payment_method": ["Cash"] * 4,
        })
        out = add_time_features(df)
        summary = monthly_period_summary(out)
        jan = summary[summary["year_month"] == "2025-01"].iloc[0]
        assert jan["income"] == 5000.0
        assert jan["expense"] == 1500.0
        assert jan["net_cash_flow"] == 3500.0
        assert jan["savings_rate"] == 70.0
        feb = summary[summary["year_month"] == "2025-02"].iloc[0]
        assert feb["savings_rate"] == -25.0  # negative income months handled
