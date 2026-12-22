"""
Tests 10-15: income, expense, net cash flow, savings rate, monthly and
category summaries.
"""

import numpy as np
import pandas as pd

from src.analytics.category_analysis import (
    category_monthly_pivot,
    expense_category_summary,
    income_category_summary,
    largest_expense_category,
)
from src.analytics.financial_metrics import (
    average_expense_per_day,
    average_monthly_expense,
    financial_totals,
    month_over_month_change,
    monthly_summary,
    yearly_summary,
)
from src.analytics.monthly_analysis import (
    comparable_period_spend,
    highest_expense_month,
    monthly_expense_trend,
    monthly_income_trend,
)
from src.preprocessing.features import add_time_features


def enrich(df):
    return add_time_features(df)


class TestFinancialTotals:
    def test_income_and_expense_totals(self, seeded_user, manager):
        df = enrich(manager.get_transactions_df(seeded_user))
        totals = financial_totals(df)
        assert totals["total_income"] == 191000.0  # 60000+60000+62000+9000
        assert totals["expense_count"] == 7
        assert totals["net_cash_flow"] == round(
            totals["total_income"] - totals["total_expense"], 2
        )

    def test_net_cash_flow_math(self, seeded_user, manager):
        df = enrich(manager.get_transactions_df(seeded_user))
        totals = financial_totals(df)
        expected_expense = 2400 + 800 + 15000 + 649 + 450 + 45000 + 1750
        assert totals["total_expense"] == expected_expense
        assert totals["net_cash_flow"] == 191000 - expected_expense

    def test_savings_rate(self, seeded_user, manager):
        df = enrich(manager.get_transactions_df(seeded_user))
        totals = financial_totals(df)
        expected = (191000 - totals["total_expense"]) / 191000 * 100
        assert totals["savings_rate"] == round(expected, 1)

    def test_zero_income_savings_rate_is_none(self, user_id, manager):
        manager.add_transaction(
            user_id, date="2025-01-05", description="Only expense",
            amount=100, category="Food", transaction_type="Expense",
            payment_method="Cash",
        )
        df = enrich(manager.get_transactions_df(user_id))
        totals = financial_totals(df)
        assert totals["total_income"] == 0
        assert totals["savings_rate"] is None  # no division-by-zero crash

    def test_empty_dataframe_safe(self):
        empty = pd.DataFrame(columns=[
            "date", "description", "category", "amount",
            "transaction_type", "payment_method", "year_month",
        ])
        totals = financial_totals(empty)
        assert totals["total_income"] == 0
        assert totals["savings_rate"] is None
        assert totals["largest_expense"] is None

    def test_largest_expense_identified(self, seeded_user, manager):
        df = enrich(manager.get_transactions_df(seeded_user))
        totals = financial_totals(df)
        assert totals["largest_expense"]["amount"] == 45000
        assert totals["largest_expense"]["category"] == "Shopping"


class TestMonthlySummary:
    def test_monthly_summary_values(self, seeded_user, manager):
        df = enrich(manager.get_transactions_df(seeded_user))
        summary = monthly_summary(df)
        feb = summary[summary["year_month"] == "2025-02"].iloc[0]
        assert feb["income"] == 60000
        assert feb["expense"] == 45000 + 649 + 450
        mar = summary[summary["year_month"] == "2025-03"].iloc[0]
        assert mar["income"] == 71000

    def test_mom_change_columns(self, seeded_user, manager):
        df = enrich(manager.get_transactions_df(seeded_user))
        summary = month_over_month_change(monthly_summary(df))
        assert "income_change_pct" in summary.columns
        assert "expense_change_pct" in summary.columns
        # First row has no previous month -> NaN
        assert pd.isna(summary.iloc[0]["income_change_pct"])

    def test_yearly_summary(self, seeded_user, manager):
        df = enrich(manager.get_transactions_df(seeded_user))
        yearly = yearly_summary(df)
        assert yearly.iloc[0]["year"] == 2025
        assert yearly.iloc[0]["income"] == 191000

    def test_average_monthly_expense(self, seeded_user, manager):
        df = enrich(manager.get_transactions_df(seeded_user))
        avg = average_monthly_expense(df)
        assert avg == round((2400 + 800 + 15000 + 649 + 450 + 45000
                             + 1750) / 3, 2)

    def test_average_expense_per_day(self, user_id, manager):
        manager.add_transaction(
            user_id, date="2025-01-01", description="A", amount=100,
            category="Food", transaction_type="Expense", payment_method="Cash",
        )
        manager.add_transaction(
            user_id, date="2025-01-01", description="B", amount=200,
            category="Food", transaction_type="Expense", payment_method="Cash",
        )
        manager.add_transaction(
            user_id, date="2025-01-03", description="C", amount=300,
            category="Food", transaction_type="Expense", payment_method="Cash",
        )
        df = enrich(manager.get_transactions_df(user_id))
        assert average_expense_per_day(df) == 300  # 600 over 2 distinct days


class TestCategorySummary:
    def test_expense_categories_sorted(self, seeded_user, manager):
        df = enrich(manager.get_transactions_df(seeded_user))
        cat = expense_category_summary(df)
        assert cat.iloc[0]["category"] == "Shopping"
        assert cat["total"].is_monotonic_decreasing
        # Shares sum to ~100%
        assert abs(cat["share_pct"].sum() - 100) < 0.5

    def test_income_categories(self, seeded_user, manager):
        df = enrich(manager.get_transactions_df(seeded_user))
        income = income_category_summary(df)
        assert set(income["category"]) == {"Salary", "Freelance"}

    def test_pivot_months(self, seeded_user, manager):
        df = enrich(manager.get_transactions_df(seeded_user))
        pivot = category_monthly_pivot(df, "Expense")
        assert pivot.loc["Shopping", "2025-02"] == 45000

    def test_largest_expense_category(self, seeded_user, manager):
        df = enrich(manager.get_transactions_df(seeded_user))
        result = largest_expense_category(df)
        assert result["category"] == "Shopping"

    def test_empty_category_summary(self, user_id, manager):
        df = enrich(manager.get_transactions_df(user_id))
        assert expense_category_summary(df).empty


class TestTrends:
    def test_expense_and_income_trends(self, seeded_user, manager):
        df = enrich(manager.get_transactions_df(seeded_user))
        et = monthly_expense_trend(df)
        it = monthly_income_trend(df)
        assert list(et["year_month"]) == ["2025-01", "2025-02", "2025-03"]
        assert list(it["income"]) == [60000.0, 60000.0, 71000.0]

    def test_highest_expense_month(self, seeded_user, manager):
        df = enrich(manager.get_transactions_df(seeded_user))
        result = highest_expense_month(df)
        assert result["year_month"] == "2025-02"

    def test_comparable_period_partial_month(self, user_id, manager):
        # Feb ends mid-month (data up to the 15th) -> the comparison uses
        # the SAME day-range of January for fairness
        manager.add_transaction(
            user_id, date="2025-01-15", description="January expense",
            amount=1000, category="Food", transaction_type="Expense",
            payment_method="Cash",
        )
        manager.add_transaction(
            user_id, date="2025-02-15", description="February expense",
            amount=1500, category="Food", transaction_type="Expense",
            payment_method="Cash",
        )
        df = enrich(manager.get_transactions_df(user_id))
        result = comparable_period_spend(df)
        assert result is not None
        assert result["current_total"] == 1500
        assert result["previous_total"] == 1000
        assert result["change_pct"] == 50.0
        assert "same days of" in result["comparable"]

    def test_comparable_period_full_month(self, user_id, manager):
        # Feb data reaching near month end -> full-month comparison
        for date, amount in [("2025-01-10", 1000), ("2025-02-10", 1500),
                             ("2025-02-27", 500)]:
            manager.add_transaction(
                user_id, date=date, description="Expense", amount=amount,
                category="Food", transaction_type="Expense",
                payment_method="Cash",
            )
        df = enrich(manager.get_transactions_df(user_id))
        result = comparable_period_spend(df)
        assert result is not None
        assert result["current_total"] == 2000
        assert result["previous_total"] == 1000
        assert result["change_pct"] == 100.0
        assert "full months" in result["comparable"]

    def test_no_comparison_without_previous_data(self, user_id, manager):
        manager.add_transaction(
            user_id, date="2025-01-15", description="Only January",
            amount=500, category="Food", transaction_type="Expense",
            payment_method="Cash",
        )
        df = enrich(manager.get_transactions_df(user_id))
        assert comparable_period_spend(df) is None
