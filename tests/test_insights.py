"""
Tests 18 + patterns: insight generation, recurring detection, unusual
transaction flagging and report generation.
"""

import pandas as pd
import pytest

from src.analytics.patterns import (
    detect_recurring_payments,
    most_used_payment_method,
    payment_method_summary,
    transaction_frequency,
    unusual_expenses,
    weekend_vs_weekday,
    weekday_pattern,
)
from src.insights.engine import (
    budget_recommendations,
    generate_insights,
    savings_rate_summary,
)
from src.preprocessing.features import add_time_features
from src.reports.report_generator import (
    generate_pdf_report,
    monthly_financial_summary_report,
    transaction_summary_text,
)


@pytest.fixture()
def rich_df(seeded_user, manager):
    return add_time_features(manager.get_transactions_df(seeded_user))


class TestInsightGeneration:
    def test_generates_insights_from_real_data(self, rich_df):
        insights = generate_insights(rich_df)
        assert len(insights) >= 5
        titles = [i["title"] for i in insights]
        assert any("biggest expense category" in t for t in titles)
        assert any("savings rate" in t.lower() for t in titles)

    def test_every_insight_has_basis(self, rich_df):
        insights = generate_insights(rich_df)
        for ins in insights:
            assert ins["basis"], f"insight '{ins['title']}' lacks basis"
            assert ins["icon"] and ins["detail"]

    def test_negative_cashflow_detected(self, user_id, manager):
        manager.add_transaction(
            user_id, date="2025-01-02", description="Expensive gadget",
            amount=90000, category="Shopping", transaction_type="Expense",
            payment_method="Credit Card",
        )
        manager.add_transaction(
            user_id, date="2025-01-01", description="Salary", amount=30000,
            category="Salary", transaction_type="Income",
            payment_method="Bank Transfer",
        )
        df = add_time_features(manager.get_transactions_df(user_id))
        insights = generate_insights(df)
        assert any("exceeded income" in i["title"] for i in insights)

    def test_empty_data_no_crash(self):
        empty = pd.DataFrame(columns=["date", "amount", "transaction_type",
                                      "year_month"])
        insights = generate_insights(empty)
        assert insights  # informative message instead of crash

    def test_budget_warning_insights(self, rich_df):
        budget_status = pd.DataFrame([{
            "budget_id": 1, "month": "2025-02", "month_label": "Feb 2025",
            "category": "Shopping", "budget_amount": 40000, "spent": 45000,
            "remaining": -5000, "percent_used": 112.5, "status": "Exceeded",
        }])
        insights = generate_insights(rich_df, budget_status)
        assert any("Budget exceeded" in i["title"] for i in insights)

    def test_no_fraud_language(self, rich_df):
        insights = generate_insights(rich_df)
        blob = " ".join(i["title"] + i["detail"] + i["basis"] for i in insights)
        assert "fraud" not in blob.lower()
        assert "unauthor" not in blob.lower()


class TestUnusualAndRecurring:
    def test_unusual_transactions_flagged(self, user_id, manager):
        # Establish Food pattern (~100), then one large outlier
        for i in range(6):
            manager.add_transaction(
                user_id, date=f"2025-01-0{i + 1}", description=f"Meal {i}",
                amount=100 + i, category="Food", transaction_type="Expense",
                payment_method="Cash",
            )
        manager.add_transaction(
            user_id, date="2025-01-20", description="Fancy dinner party",
            amount=8000, category="Food", transaction_type="Expense",
            payment_method="Credit Card",
        )
        df = add_time_features(manager.get_transactions_df(user_id))
        unusual = unusual_expenses(df)
        assert len(unusual) == 1
        assert unusual.iloc[0]["amount"] == 8000

    def test_recurring_payments_detected(self, user_id, manager):
        # Netflix-like subscription: same amount, 4 distinct months
        for month in ["2025-01", "2025-02", "2025-03", "2025-04"]:
            manager.add_transaction(
                user_id, date=f"{month}-10",
                description="Netflix subscription", amount=649,
                category="Subscriptions", transaction_type="Expense",
                payment_method="Credit Card",
            )
        df = add_time_features(manager.get_transactions_df(user_id))
        recurring = detect_recurring_payments(df)
        assert len(recurring) == 1
        assert recurring.iloc[0]["months_seen"] == 4
        assert recurring.iloc[0]["median_amount"] == 649

    def test_irregular_amounts_not_recurring(self, user_id, manager):
        for month, amount in [("2025-01", 100), ("2025-02", 5000),
                              ("2025-03", 50), ("2025-04", 20000)]:
            manager.add_transaction(
                user_id, date=f"{month}-10", description="Random shopping",
                amount=amount, category="Shopping",
                transaction_type="Expense", payment_method="UPI",
            )
        df = add_time_features(manager.get_transactions_df(user_id))
        assert detect_recurring_payments(df).empty


class TestPatterns:
    def test_weekday_pattern(self, rich_df):
        pattern = weekday_pattern(rich_df)
        assert set(pattern["weekday"]) <= {
            "Monday", "Tuesday", "Wednesday", "Thursday", "Friday",
            "Saturday", "Sunday",
        }

    def test_weekend_vs_weekday(self, rich_df):
        result = weekend_vs_weekday(rich_df)
        assert result["weekend_total"] >= 0
        assert 0 <= result["weekend_share_pct"] <= 100

    def test_payment_method_summary(self, rich_df):
        summary = payment_method_summary(rich_df)
        assert not summary.empty
        assert summary.iloc[0]["count"] >= summary.iloc[-1]["count"]

    def test_most_used_payment(self, rich_df):
        result = most_used_payment_method(rich_df)
        assert result["method"] == "Bank Transfer"  # all incomes + rent
        assert 0 < result["share_pct"] <= 100

    def test_transaction_frequency(self, rich_df):
        freq = transaction_frequency(rich_df)
        assert len(freq) == 3
        assert freq.iloc[0]["transactions"] == 4


class TestSavingsAndRecommendations:
    def test_savings_summary(self, rich_df):
        summary = savings_rate_summary(rich_df)
        assert summary["has_income"] is True
        assert summary["total_income"] == 191000

    def test_recommendations_have_disclaimer(self, rich_df):
        recs = budget_recommendations(rich_df, None)
        assert recs
        blob = " ".join(r["text"] for r in recs)
        assert "not professional financial advice" in blob


class TestReports:
    def test_monthly_report_structure(self, rich_df):
        report = monthly_financial_summary_report(rich_df)
        assert list(report.columns) == [
            "month", "year_month", "income", "expense", "net_cash_flow",
            "savings_rate", "transaction_count", "income_change_pct",
            "expense_change_pct",
        ]

    def test_transaction_summary_text(self, rich_df):
        text = transaction_summary_text(rich_df)
        assert "EXPENSE TRACKER APP" in text
        assert "Developed by Mohammad Tashfeen" in text
        assert "not a bank balance" in text

    def test_pdf_report_generated(self, rich_df, tmp_path):
        path = generate_pdf_report(
            rich_df, None, generate_insights(rich_df), "Test User",
            path=tmp_path / "report.pdf",
        )
        assert path.exists()
        content = path.read_bytes()
        assert content[:5] == b"%PDF-"  # real PDF header
        assert len(content) > 5000  # multi-section report, not a stub
