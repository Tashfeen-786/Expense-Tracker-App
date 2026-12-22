"""
Report generation: monthly summaries, category/income/budget reports,
transaction summaries and a multi-section PDF report.

All numbers come from stored transactions - reports never fabricate data.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pandas as pd

from src.analytics.category_analysis import (
    category_monthly_pivot,
    expense_category_summary,
    income_category_summary,
)
from src.analytics.financial_metrics import (
    financial_totals,
    month_over_month_change,
    monthly_summary,
    yearly_summary,
)
from src.config import AUTHOR_CREDIT, CURRENCY_SYMBOL, REPORT_DIR, format_currency
from src.utils import month_label


def _timestamp() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def period_label(df: pd.DataFrame) -> str:
    """Human label of the period covered by the transactions DataFrame."""
    if df.empty:
        return "No data"
    dates = pd.to_datetime(df["date"])
    start, end = dates.min(), dates.max()
    if start == end:
        return start.strftime("%d %b %Y")
    return f"{start.strftime('%d %b %Y')} – {end.strftime('%d %b %Y')}"


# ---------------------------------------------------------------------------
# Report tables (DataFrames)
# ---------------------------------------------------------------------------
def monthly_financial_summary_report(df: pd.DataFrame) -> pd.DataFrame:
    """Monthly income / expense / net / savings-rate with MoM changes."""
    summary = monthly_summary(df)
    out = month_over_month_change(summary)
    if not out.empty:
        out.insert(0, "month", out["year_month"].apply(month_label))
    return out


def category_expense_report(df: pd.DataFrame) -> pd.DataFrame:
    """Category-wise expense report with monthly breakdown columns."""
    summary = expense_category_summary(df)
    if summary.empty:
        return summary
    pivot = category_monthly_pivot(df, "Expense")
    pivot.columns = [month_label(m) for m in pivot.columns]
    out = summary.merge(pivot, left_on="category", right_index=True,
                        how="left")
    return out


def income_report(df: pd.DataFrame) -> pd.DataFrame:
    """Income source report: total, count, average and share per source."""
    return income_category_summary(df)


def budget_report(budget_status_df: pd.DataFrame) -> pd.DataFrame:
    """Budget vs actual report (input: BudgetManager.budget_status output)."""
    if budget_status_df is None or budget_status_df.empty:
        return pd.DataFrame(columns=["category", "budget_amount", "spent",
                                     "remaining", "percent_used", "status"])
    out = budget_status_df[
        ["month_label", "category", "budget_amount", "spent", "remaining",
         "percent_used", "status"]
    ].copy()
    return out


def transaction_summary_text(df: pd.DataFrame) -> str:
    """Plain-text transaction summary (used for .txt report export)."""
    totals = financial_totals(df)
    lines = [
        "=" * 60,
        "EXPENSE TRACKER APP - TRANSACTION SUMMARY",
        "=" * 60,
        f"Generated on : {datetime.now().strftime('%d %b %Y %H:%M')}",
        f"Period       : {period_label(df)}",
        "",
        f"Transactions : {totals['transaction_count']}",
        f"  Income     : {totals['income_count']} "
        f"({format_currency(totals['total_income'])})",
        f"  Expense    : {totals['expense_count']} "
        f"({format_currency(totals['total_expense'])})",
        "",
        f"Total Income      : {format_currency(totals['total_income'])}",
        f"Total Expenses    : {format_currency(totals['total_expense'])}",
        f"Net Cash Flow     : {format_currency(totals['net_cash_flow'])}",
        (
            f"Savings Rate      : {totals['savings_rate']}%"
            if totals["savings_rate"] is not None
            else "Savings Rate      : n/a (no income in period)"
        ),
        "",
        "Note: Net cash flow is a period calculation, not a bank balance.",
        "",
        "-" * 60,
        "CATEGORY-WISE EXPENSES",
        "-" * 60,
    ]
    cat = expense_category_summary(df)
    if cat.empty:
        lines.append("  No expense transactions in this period.")
    else:
        for _, row in cat.iterrows():
            lines.append(
                f"  {row['category']:<15} {format_currency(row['total']):>12}  "
                f"({row['share_pct']}%)  {row['count']} txn"
            )
    lines += [
        "",
        "-" * 60,
        AUTHOR_CREDIT,
        "=" * 60,
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# File exports
# ---------------------------------------------------------------------------
def save_report_csv(df: pd.DataFrame, filename: str, directory=None) -> Path:
    directory = Path(directory) if directory else REPORT_DIR
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / filename
    df.to_csv(path, index=False)
    return path


def save_report_excel(sheets: dict[str, pd.DataFrame], filename: str,
                      directory=None) -> Path:
    directory = Path(directory) if directory else REPORT_DIR
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / filename
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        for sheet, frame in sheets.items():
            frame.to_excel(writer, index=False, sheet_name=sheet[:31])
    return path


def save_report_text(text: str, filename: str, directory=None) -> Path:
    directory = Path(directory) if directory else REPORT_DIR
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / filename
    path.write_text(text, encoding="utf-8")
    return path


# ---------------------------------------------------------------------------
# PDF report (reportlab)
# ---------------------------------------------------------------------------
def generate_pdf_report(df: pd.DataFrame,
                        budget_status_df: pd.DataFrame | None,
                        insights: list[dict],
                        user_display_name: str,
                        path=None,
                        directory=None) -> Path:
    """Build a multi-section PDF financial report from real data."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import (
        HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
    )

    directory = Path(directory) if directory else REPORT_DIR
    directory.mkdir(parents=True, exist_ok=True)
    if path is None:
        path = directory / f"financial_report_{_timestamp()}.pdf"
    path = Path(path)

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle", parent=styles["Title"], fontSize=20, spaceAfter=4,
        textColor=colors.HexColor("#1e3a5f"),
    )
    heading_style = ParagraphStyle(
        "ReportHeading", parent=styles["Heading2"], fontSize=14,
        textColor=colors.HexColor("#1e3a5f"), spaceBefore=14, spaceAfter=6,
    )
    small_style = ParagraphStyle(
        "Small", parent=styles["Normal"], fontSize=8.5,
        textColor=colors.HexColor("#555555"),
    )

    doc = SimpleDocTemplate(
        str(path), pagesize=A4,
        leftMargin=1.6 * cm, rightMargin=1.6 * cm,
        topMargin=1.6 * cm, bottomMargin=1.6 * cm,
        title="Expense Tracker - Financial Report",
    )
    story: list = []

    # ---- Header ----
    story.append(Paragraph("Expense Tracker App", title_style))
    story.append(Paragraph(
        "Financial Report — generated from your stored transactions",
        styles["Normal"],
    ))
    story.append(Spacer(1, 4))
    story.append(HRFlowable(width="100%", thickness=1,
                            color=colors.HexColor("#2563eb")))
    story.append(Spacer(1, 10))

    totals = financial_totals(df)

    # ---- KPI table ----
    kpi_rows = [
        ["Period", period_label(df)],
        ["Total Income", format_currency(totals["total_income"])],
        ["Total Expenses", format_currency(totals["total_expense"])],
        ["Net Cash Flow", format_currency(totals["net_cash_flow"])],
        [
            "Savings Rate",
            f"{totals['savings_rate']}%"
            if totals["savings_rate"] is not None
            else "n/a (no income in period)",
        ],
        ["Transactions", str(totals["transaction_count"])],
    ]
    kpi_table = Table(kpi_rows, colWidths=[5 * cm, 12 * cm])
    kpi_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#1e3a5f")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#c9d6e3")),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1),
         [colors.white, colors.HexColor("#f2f7fc")]),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(Paragraph("Key Financial Indicators", heading_style))
    story.append(kpi_table)

    note = ParagraphStyle("Note", parent=small_style, spaceBefore=6)
    story.append(Paragraph(
        "Note: Net cash flow = total income − total expenses for the period "
        "shown. It is not an account balance (no opening balance is tracked).",
        note,
    ))

    # ---- Category table ----
    cat = expense_category_summary(df)
    if not cat.empty:
        story.append(Paragraph("Category-wise Expenses", heading_style))
        cat_rows = [["Category", "Total", "Transactions", "Average", "Share"]]
        for _, row in cat.iterrows():
            cat_rows.append([
                row["category"],
                format_currency(row["total"]),
                str(int(row["count"])),
                format_currency(row["avg"]),
                f"{row['share_pct']}%",
            ])
        cat_table = Table(cat_rows, colWidths=[4.5 * cm, 3.5 * cm, 3 * cm, 3.5 * cm, 2.5 * cm])
        cat_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a5f")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#c9d6e3")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1),
             [colors.white, colors.HexColor("#f2f7fc")]),
            ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(cat_table)

    # ---- Monthly summary table ----
    monthly = monthly_financial_summary_report(df)
    if not monthly.empty:
        story.append(Paragraph("Monthly Summary", heading_style))
        m_rows = [["Month", "Income", "Expense", "Net", "Savings %"]]
        for _, row in monthly.iterrows():
            m_rows.append([
                row["month"],
                format_currency(row["income"]),
                format_currency(row["expense"]),
                format_currency(row["net_cash_flow"]),
                f"{row['savings_rate']}%" if pd.notna(row["savings_rate"]) else "n/a",
            ])
        m_table = Table(m_rows, colWidths=[4 * cm, 3.6 * cm, 3.6 * cm, 3.6 * cm, 2.6 * cm])
        m_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a5f")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#c9d6e3")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1),
             [colors.white, colors.HexColor("#f2f7fc")]),
            ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(m_table)

    # ---- Budget report ----
    if budget_status_df is not None and not budget_status_df.empty:
        story.append(Paragraph("Budget Status", heading_style))
        b_rows = [["Month", "Category", "Budget", "Spent", "Remaining", "Status"]]
        for _, row in budget_status_df.iterrows():
            b_rows.append([
                row["month_label"], row["category"],
                format_currency(row["budget_amount"]),
                format_currency(row["spent"]),
                format_currency(row["remaining"]),
                row["status"],
            ])
        b_table = Table(
            b_rows, colWidths=[2.6 * cm, 4.2 * cm, 2.9 * cm, 2.9 * cm, 2.9 * cm, 3 * cm]
        )
        b_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a5f")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#c9d6e3")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1),
             [colors.white, colors.HexColor("#f2f7fc")]),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(b_table)

    # ---- Insights ----
    if insights:
        story.append(Paragraph("Financial Insights", heading_style))
        for ins in insights[:10]:
            story.append(Paragraph(
                f"<b>{ins['icon']} {ins['title']}</b> — {ins['detail']}",
                styles["Normal"],
            ))
            story.append(Paragraph(f"<i>Basis: {ins['basis']}</i>", small_style))
            story.append(Spacer(1, 6))

    # ---- Footer ----
    story.append(Spacer(1, 16))
    story.append(HRFlowable(width="100%", thickness=0.8,
                            color=colors.HexColor("#c9d6e3")))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        f"{AUTHOR_CREDIT} · Report generated on "
        f"{datetime.now().strftime('%d %b %Y at %H:%M')} · "
        f"All amounts in {CURRENCY_SYMBOL} (INR)",
        small_style,
    ))
    story.append(Paragraph(
        "This is an educational Data Science project. Figures shown are "
        "computed from the transactions stored in the local database "
        "(sample data is synthetic and clearly labelled).",
        small_style,
    ))

    doc.build(story)
    return path


def generate_all_reports(df: pd.DataFrame,
                         budget_status_df: pd.DataFrame | None,
                         insights: list[dict],
                         user_display_name: str,
                         directory=None) -> list[Path]:
    """Generate the full report set and return the list of files written."""
    directory = Path(directory) if directory else REPORT_DIR
    files: list[Path] = []
    files.append(save_report_csv(
        monthly_financial_summary_report(df), "monthly_financial_summary.csv",
        directory,
    ))
    files.append(save_report_csv(
        category_expense_report(df), "category_expense_report.csv", directory,
    ))
    files.append(save_report_csv(
        income_report(df), "income_report.csv", directory,
    ))
    if budget_status_df is not None and not budget_status_df.empty:
        files.append(save_report_csv(
            budget_report(budget_status_df), "budget_report.csv", directory,
        ))
    files.append(save_report_text(
        transaction_summary_text(df), "transaction_summary.txt", directory,
    ))
    files.append(save_report_excel(
        {
            "Monthly Summary": monthly_financial_summary_report(df),
            "Category Expenses": category_expense_report(df),
            "Income Report": income_report(df),
        },
        f"financial_reports_{_timestamp()}.xlsx", directory,
    ))
    files.append(generate_pdf_report(
        df, budget_status_df, insights, user_display_name, directory=directory,
    ))
    return files
