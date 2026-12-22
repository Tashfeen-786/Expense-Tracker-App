"""
PowerPoint presentation generator for the Expense Tracker App.

Builds a professional ~20-slide deck using GENUINE assets from this
project: real screenshots, real EDA charts and real computed numbers
(no invented statistics). Output: outputs/reports/Expense_Tracker_Presentation.pptx

Usage:  python scripts/generate_presentation.py
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from pptx import Presentation  # noqa: E402
from pptx.dml.color import RGBColor  # noqa: E402
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR  # noqa: E402
from pptx.util import Inches, Pt  # noqa: E402

from src.config import AUTHOR_CREDIT  # noqa: E402

SCREENSHOTS = PROJECT_ROOT / "images" / "screenshots"
GRAPHS = PROJECT_ROOT / "images" / "graphs"
OUTPUT = PROJECT_ROOT / "outputs" / "reports" / "Expense_Tracker_Presentation.pptx"

# Brand colours
NAVY = RGBColor(0x1E, 0x3A, 0x5F)
BLUE = RGBColor(0x25, 0x63, 0xEB)
INK = RGBColor(0x0F, 0x17, 0x2A)
MUTED = RGBColor(0x47, 0x55, 0x69)
GREEN = RGBColor(0x16, 0xA3, 0x4A)
RED = RGBColor(0xDC, 0x26, 0x26)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LIGHT = RGBColor(0xF2, 0xF7, 0xFC)

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)

prs = Presentation()
prs.slide_width = SLIDE_W
prs.slide_height = SLIDE_H
BLANK = prs.slide_layouts[6]


def add_slide() -> object:
    return prs.slides.add_slide(BLANK)


def solid_bg(slide, color):
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = color


def box(slide, x, y, w, h, fill=None, line=None):
    from pptx.enum.shapes import MSO_SHAPE

    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h)
    if fill is None:
        shape.fill.background()
    else:
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(1)
    shape.shadow.inherit = False
    return shape


def text(slide, x, y, w, h, content, size=18, color=INK, bold=False,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, font="Segoe UI"):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    lines = content if isinstance(content, list) else [content]
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = line
        p.alignment = align
        p.font.size = Pt(size)
        p.font.bold = bold
        p.font.color.rgb = color
        p.font.name = font
    return tb


def bullets(slide, x, y, w, h, items, size=15, color=INK, gap=6):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = "• " + item
        p.font.size = Pt(size)
        p.font.color.rgb = color
        p.font.name = "Segoe UI"
        p.space_after = Pt(gap)
    return tb


def header(slide, title, subtitle=None):
    box(slide, Inches(0.55), Inches(0.35), Inches(0.14), Inches(0.72), BLUE)
    text(slide, Inches(0.85), Inches(0.30), Inches(11.6), Inches(0.7),
         title, size=30, bold=True, color=NAVY)
    if subtitle:
        text(slide, Inches(0.85), Inches(0.98), Inches(11.6), Inches(0.4),
             subtitle, size=14, color=MUTED)


def image_fit(slide, path, x, y, max_w, max_h, border=True):
    """Insert image scaled to fit inside (max_w, max_h), centred in the box."""
    from PIL import Image

    with Image.open(path) as im:
        iw, ih = im.size
    scale = min(max_w / iw, max_h / ih)
    w = int(iw * scale)
    h = int(ih * scale)
    cx = x + (max_w - w) // 2
    cy = y + (max_h - h) // 2
    pic = slide.shapes.add_picture(str(path), cx, cy, width=w, height=h)
    if border:
        pic.line.color.rgb = RGBColor(0xC9, 0xD6, 0xE3)
        pic.line.width = Pt(1)
    return pic


def footer(slide, num):
    text(slide, Inches(0.55), Inches(7.08), Inches(9), Inches(0.3),
         f"{AUTHOR_CREDIT}  ·  Expense Tracker App using Data Science",
         size=10, color=MUTED)
    text(slide, Inches(12.3), Inches(7.08), Inches(0.7), Inches(0.3),
         str(num), size=10, color=MUTED, align=PP_ALIGN.RIGHT)


def kpi_card(slide, x, y, w, h, label, value, sub, color):
    box(slide, x, y, w, h, fill=WHITE, line=RGBColor(0xE2, 0xE8, 0xF0))
    box(slide, x, y, w, Inches(0.08), fill=color)
    text(slide, x + Inches(0.18), y + Inches(0.22), w - Inches(0.3),
         Inches(0.3), label, size=11, color=MUTED, bold=True)
    text(slide, x + Inches(0.18), y + Inches(0.52), w - Inches(0.3),
         Inches(0.55), value, size=24, bold=True, color=INK)
    text(slide, x + Inches(0.18), y + Inches(1.12), w - Inches(0.3),
         Inches(0.35), sub, size=10, color=MUTED)


n = 0

# ============================================================ 1. TITLE
n += 1
s = add_slide()
solid_bg(s, NAVY)
box(s, Inches(0), Inches(0), SLIDE_W, Inches(0.18), BLUE)
text(s, Inches(1), Inches(2.2), Inches(11.3), Inches(1.2),
     "💰 Expense Tracker App", size=52, bold=True, color=WHITE)
text(s, Inches(1), Inches(3.4), Inches(11.3), Inches(0.7),
     "using Data Science", size=30, color=RGBColor(0x93, 0xC5, 0xFD))
text(s, Inches(1), Inches(4.6), Inches(11.3), Inches(0.5),
     "Record · Organize · Analyze · Budget · Report — a complete working application",
     size=16, color=RGBColor(0xDB, 0xEA, 0xFE))
box(s, Inches(1), Inches(5.4), Inches(4.6), Inches(0.03),
    fill=RGBColor(0x3B, 0x82, 0xF6))
text(s, Inches(1), Inches(5.6), Inches(11.3), Inches(0.5),
     AUTHOR_CREDIT, size=17, bold=True, color=WHITE)
text(s, Inches(1), Inches(6.1), Inches(11.3), Inches(0.4),
     "Educational Data Science project · All sample data is synthetic and clearly labelled",
     size=12, color=RGBColor(0x93, 0xC5, 0xFD))

# ============================================================ 2. OVERVIEW
n += 1
s = add_slide()
header(s, "Project Overview", "What this project is and what it delivers")
bullets(s, Inches(0.9), Inches(1.7), Inches(6.3), Inches(4.8), [
    "A data-driven Expense Tracker App that helps individuals and small "
    "businesses record, organize, monitor and analyze financial transactions.",
    "Complete working software — not a notebook or static dashboard:",
    "   • 10-page Streamlit application with custom UI design",
    "   • SQLite persistence with per-user data isolation",
    "   • Validated CSV/Excel import with data-quality reports",
    "   • Monthly budgets with configurable alert thresholds",
    "   • Rule-based insights engine (every insight shows its calculation)",
    "   • CSV / Excel / TXT / PDF report exports",
    "Verified with 115 automated tests and 19 genuine app screenshots.",
], size=15)
image_fit(s, SCREENSHOTS / "01_main_overview_dashboard.png",
          Inches(7.4), Inches(1.55), Inches(5.4), Inches(3.1))
text(s, Inches(7.4), Inches(4.75), Inches(5.4), Inches(0.3),
     "Overview Dashboard — live KPIs from stored transactions",
     size=10, color=MUTED, align=PP_ALIGN.CENTER)
image_fit(s, SCREENSHOTS / "10_budget_management.png",
          Inches(7.4), Inches(5.05), Inches(5.4), Inches(1.9))
footer(s, n)

# ============================================================ 3. PROBLEM
n += 1
s = add_slide()
header(s, "Problem Statement", "Why manual expense tracking fails")
problems = [
    ("Poor expense tracking", "Receipts, UPI logs and statements scattered "
     "across places; entries get missed"),
    ("Unorganized records", "No single structured store of what was spent, "
     "when, on what, and how"),
    ("Hidden category patterns", "Where the money actually goes is unclear "
     "without analysis"),
    ("No monthly summaries", "Income-vs-expense comparisons require manual "
     "calculations every month"),
    ("Unnoticed overspending", "Spending increases and budget breaches are "
     "found too late"),
    ("Time-consuming calculations", "Every summary, trend and ratio is done "
     "by hand — slow and error-prone"),
]
for i, (t, d) in enumerate(problems):
    col = i % 2
    row = i // 2
    x = Inches(0.9 + col * 6.05)
    y = Inches(1.65 + row * 1.62)
    box(s, x, y, Inches(5.75), Inches(1.42), fill=LIGHT,
        line=RGBColor(0xC9, 0xD6, 0xE3))
    text(s, x + Inches(0.22), y + Inches(0.14), Inches(5.3), Inches(0.4),
         f"⚠️ {t}", size=15, bold=True, color=NAVY)
    text(s, x + Inches(0.22), y + Inches(0.55), Inches(5.3), Inches(0.8),
         d, size=12, color=MUTED)
footer(s, n)

# ============================================================ 4. OBJECTIVES
n += 1
s = add_slide()
header(s, "Project Objectives", "Eleven capabilities — all implemented and verified")
objs = [
    "Record income", "Record expenses", "Categorize transactions (5 income + 13 expense)",
    "View & search transaction history", "Analyze spending patterns",
    "Compare income vs expenses", "Monitor monthly financial trends",
    "Identify major spending categories", "Set and monitor budgets with alerts",
    "Generate transparent financial insights", "Export financial reports (CSV/Excel/PDF)",
]
for i, item in enumerate(objs):
    col = i % 3
    row = i // 3
    x = Inches(0.9 + col * 4.05)
    y = Inches(1.75 + row * 1.15)
    box(s, x, y, Inches(3.8), Inches(0.95), fill=WHITE,
        line=RGBColor(0xC9, 0xD6, 0xE3))
    text(s, x + Inches(0.18), y + Inches(0.12), Inches(0.5), Inches(0.6),
         f"{i + 1}", size=22, bold=True, color=BLUE)
    text(s, x + Inches(0.75), y, Inches(3.0), Inches(0.95),
         item, size=12.5, color=INK, anchor=MSO_ANCHOR.MIDDLE)
footer(s, n)

# ============================================================ 5. INDUSTRY RELEVANCE
n += 1
s = add_slide()
header(s, "Industry Relevance", "Where similar transaction-analytics capabilities are used")
bullets(s, Inches(0.9), Inches(1.7), Inches(6.0), Inches(4.6), [
    "Personal finance apps — budgeting, categorization, savings insights",
    "Banking apps — transaction summaries and spend analysis for customers",
    "FinTech platforms — categorised feeds, recurring-payment detection",
    "Business expense management — employee reimbursements, monthly cost reports",
    "Accounting services — visual client expense summaries",
    "E-commerce — operational spend and category analysis",
], size=14.5)
text(s, Inches(0.9), Inches(4.6), Inches(6.0), Inches(1.6),
     ["Platforms named in the source material that use comparable "
      "data-driven systems: Google Pay, CRED, Mint, Razorpay, Paytm, "
      "Splitwise, PhonePe.",
      "This project is an independent educational work — not affiliated "
      "with or endorsed by any of these companies."],
     size=11, color=MUTED)
image_fit(s, GRAPHS / "05_payment_method_distribution.png",
          Inches(7.15), Inches(1.7), Inches(5.6), Inches(4.4))
text(s, Inches(7.15), Inches(6.15), Inches(5.6), Inches(0.35),
     "Payment-method analysis from the project's dataset",
     size=10, color=MUTED, align=PP_ALIGN.CENTER)
footer(s, n)

# ============================================================ 6. SOLUTION
n += 1
s = add_slide()
header(s, "Proposed Solution", "One pipeline from input to decision support")
steps = [
    ("INPUT / IMPORT", "Forms + CSV/Excel with column mapping"),
    ("VALIDATION", "Dates, amounts > 0, canonical categories & types"),
    ("SQLITE STORAGE", "users / transactions / budgets / settings"),
    ("PROCESSING", "Pandas feature engineering (month, weekday, flags)"),
    ("ANALYTICS", "Totals, trends, categories, patterns, budgets"),
    ("VISUALIZATION", "Interactive Plotly dashboard + static EDA charts"),
    ("INSIGHTS", "Rule-based findings with calculation basis"),
    ("REPORTS", "CSV / Excel / TXT / multi-section PDF exports"),
]
for i, (t, d) in enumerate(steps):
    y = Inches(1.6 + i * 0.62)
    box(s, Inches(0.9), y, Inches(2.7), Inches(0.5), fill=NAVY)
    text(s, Inches(1.05), y + Inches(0.07), Inches(2.5), Inches(0.4),
         t, size=12.5, bold=True, color=WHITE)
    box(s, Inches(3.7), y, Inches(4.1), Inches(0.5), fill=LIGHT,
        line=RGBColor(0xC9, 0xD6, 0xE3))
    text(s, Inches(3.85), y + Inches(0.07), Inches(3.9), Inches(0.4),
         d, size=11.5, color=MUTED)
    if i < len(steps) - 1:
        text(s, Inches(2.1), y + Inches(0.42), Inches(0.4), Inches(0.3),
             "▼", size=10, color=BLUE)
image_fit(s, SCREENSHOTS / "13_csv_import_preview.png",
          Inches(8.2), Inches(1.7), Inches(4.6), Inches(4.6))
text(s, Inches(8.2), Inches(6.35), Inches(4.6), Inches(0.3),
     "Validation in action: preview + data-quality report",
     size=10, color=MUTED, align=PP_ALIGN.CENTER)
footer(s, n)

# ============================================================ 7. TECH STACK
n += 1
s = add_slide()
header(s, "Technology Stack", "Option B (Intermediate) selected after comparing three options")
rows = [
    ("Option A — Beginner", "CSV files + Jupyter + Matplotlib", "Static analysis only; no working app", "✗ Not selected"),
    ("Option B — Intermediate", "Python · Pandas · NumPy · SQLite · Streamlit · Plotly · Matplotlib/Seaborn · Openpyxl · ReportLab · Pytest", "Complete working app; real DB; tests; PDF reports; no paid APIs; no GPU", "✓ SELECTED"),
    ("Option C — Advanced", "FastAPI + PostgreSQL + extra services", "Enterprise-grade but unnecessary ops overhead for a local portfolio project", "✗ Not selected"),
]
y = Inches(1.7)
for name, tools, why, verdict in rows:
    box(s, Inches(0.9), y, Inches(11.5), Inches(1.28), fill=WHITE,
        line=RGBColor(0xC9, 0xD6, 0xE3))
    text(s, Inches(1.1), y + Inches(0.12), Inches(2.6), Inches(0.5),
         name, size=14, bold=True, color=NAVY)
    text(s, Inches(1.1), y + Inches(0.52), Inches(3.4), Inches(0.7),
         tools, size=10.5, color=MUTED)
    text(s, Inches(4.7), y + Inches(0.12), Inches(6.0), Inches(1.0),
         why, size=12, color=INK)
    text(s, Inches(10.9), y, Inches(1.4), Inches(1.28), verdict,
         size=13, bold=True, color=GREEN if "✓" in verdict else RED,
         anchor=MSO_ANCHOR.MIDDLE)
    y = Inches(y.inches + 1.5)
text(s, Inches(0.9), Inches(6.35), Inches(11.5), Inches(0.5),
     "Runs locally on Python 3.12 — no GPU, no paid APIs, no cloud subscriptions required.",
     size=13, bold=True, color=NAVY)
footer(s, n)

# ============================================================ 8. ARCHITECTURE
n += 1
s = add_slide()
header(s, "Project Architecture", "Three layers with a single source of truth")
arch = """USER INPUT / IMPORT
        |
        v
TRANSACTION MANAGEMENT (add / edit / delete / search)
        |
        v
DATA VALIDATION (dates, amounts, categories, types)
        |
        v
SQLITE DATABASE (users / transactions / budgets / settings)
        |
        v
PANDAS DATA PROCESSING (feature engineering)
        |
        v
DATA CLEANING AND QUALITY REPORTING
        |
        v
FINANCIAL ANALYTICS
        |
        v
VISUALIZATION AND REPORTS
        |
        v
FINANCIAL INSIGHTS
        |
        v
USER DASHBOARD AND EXPORTS"""
box(s, Inches(0.9), Inches(1.6), Inches(6.2), Inches(5.3), fill=WHITE,
    line=RGBColor(0xC9, 0xD6, 0xE3))
text(s, Inches(1.1), Inches(1.75), Inches(5.9), Inches(5.0), arch, size=11.5,
     color=NAVY, font="Consolas")
bullets(s, Inches(7.5), Inches(1.75), Inches(5.0), Inches(5.0), [
    "Presentation (app/): multipage Streamlit UI, components, styles",
    "Business (src/): validation, CRUD, cleaning, analytics, budgets, "
    "insights, reports — no UI code",
    "Storage (data/database/): SQLite file with CHECK constraints, indexes "
    "and foreign keys",
    "Every query parameterised and scoped by user_id",
    "Write operations bump a cache version so the UI always reflects the DB",
], size=13)
footer(s, n)

# ============================================================ 9. DATASET
n += 1
s = add_slide()
header(s, "Dataset Explanation", "100% synthetic · reproducible (seed 42) · clearly labelled")
bullets(s, Inches(0.9), Inches(1.65), Inches(6.3), Inches(4.7), [
    "Generated by scripts/generate_dataset.py with a fixed random seed — "
    "regenerating always produces identical data",
    "12 months (Jan–Dec 2025): salary with mid-year appraisal, freelance "
    "income, interest, festival bonus",
    "13 expense categories with seasonal variation: festive shopping "
    "spikes (Oct/Nov), summer electricity bills, December food & travel",
    "Indian payment behaviour: UPI-heavy (352 txns), cards, cash, rent via "
    "bank transfer",
    "Deliberate dirty rows: missing values, invalid dates, negative/zero "
    "amounts, unknown categories, duplicates, typos",
    "Pipeline result: 668 raw rows → 655 valid, 13 rejected with reasons",
    "Never presented as real financial data — labelled synthetic everywhere",
], size=13.5)
image_fit(s, SCREENSHOTS / "04_transaction_history.png",
          Inches(7.5), Inches(1.65), Inches(5.3), Inches(3.2))
text(s, Inches(7.5), Inches(4.9), Inches(5.3), Inches(0.3),
     "655 transactions stored per user in SQLite",
     size=10, color=MUTED, align=PP_ALIGN.CENTER)
box(s, Inches(7.5), Inches(5.3), Inches(5.3), Inches(1.35), fill=LIGHT,
    line=RGBColor(0xC9, 0xD6, 0xE3))
text(s, Inches(7.7), Inches(5.42), Inches(5.0), Inches(1.2),
     ["Fields: transaction_id · date · description · category · amount · "
      "transaction_type · payment_method · notes",
      "Amounts stored POSITIVE; type gives financial meaning"],
     size=11, color=NAVY)
footer(s, n)

# ============================================================ 10. CLEANING
n += 1
s = add_slide()
header(s, "Data Cleaning & Preprocessing", "Invalid data is reported — never silently accepted")
bullets(s, Inches(0.9), Inches(1.65), Inches(6.2), Inches(4.7), [
    "Missing-value detection with per-column summary",
    "Date parsing: ISO → day-first → month-first attempts; invalid dates "
    "rejected with the row number and reason",
    "Amount validation: strings like \"₹1,250.50\" recovered; zero/negative "
    "rejected",
    "Category & payment canonicalization via alias maps (\"gpay\" → UPI, "
    "\"dining out\" → Food)",
    "Type standardization (\"debit\"/\"dr\" → Expense) + type/category "
    "consistency checks",
    "Duplicate detection within files and against the database",
    "Data-quality report: original/valid/invalid/duplicate counts + every "
    "rejection reason",
], size=13.5)
image_fit(s, SCREENSHOTS / "13_csv_import_preview.png",
          Inches(7.4), Inches(1.65), Inches(5.4), Inches(2.9))
box(s, Inches(7.4), Inches(4.75), Inches(5.4), Inches(1.9), fill=LIGHT,
    line=RGBColor(0xC9, 0xD6, 0xE3))
text(s, Inches(7.6), Inches(4.9), Inches(5.1), Inches(1.6),
     ["Demo run (200-row import):",
      "Original 200 · Valid 196 · Duplicate 1 · Rejected 3",
      "Example reason: \"row 4: amount must be greater than zero (received -50.0)\""],
     size=12, color=NAVY)
footer(s, n)

# ============================================================ 11. EDA CHARTS
n += 1
s = add_slide()
header(s, "Exploratory Data Analysis", "Real charts generated from the stored dataset")
image_fit(s, GRAPHS / "01_category_wise_expenses_bar.png",
          Inches(0.7), Inches(1.6), Inches(6.1), Inches(2.6))
image_fit(s, GRAPHS / "02_expense_distribution_pie.png",
          Inches(6.95), Inches(1.6), Inches(2.7), Inches(2.6))
image_fit(s, GRAPHS / "06_transactions_by_weekday.png",
          Inches(9.8), Inches(1.6), Inches(3.0), Inches(2.6))
image_fit(s, GRAPHS / "10_weekday_expense_boxplot.png",
          Inches(0.7), Inches(4.35), Inches(6.1), Inches(2.4))
image_fit(s, GRAPHS / "08_top_spending_categories.png",
          Inches(6.95), Inches(4.35), Inches(5.9), Inches(2.4))
footer(s, n)

# ============================================================ 12. MONTHLY TRENDS
n += 1
s = add_slide()
header(s, "Monthly Trends & Financial Calculations", "Seasonality is visible — and every number is formula-backed")
image_fit(s, GRAPHS / "03_monthly_income_vs_expense_line.png",
          Inches(0.7), Inches(1.6), Inches(6.6), Inches(3.0))
image_fit(s, GRAPHS / "09_income_vs_expense_comparison.png",
          Inches(0.7), Inches(4.7), Inches(6.6), Inches(2.2))
box(s, Inches(7.55), Inches(1.6), Inches(5.2), Inches(2.6), fill=LIGHT,
    line=RGBColor(0xC9, 0xD6, 0xE3))
text(s, Inches(7.75), Inches(1.75), Inches(4.8), Inches(2.4),
     ["Formulas implemented",
      "Total Income = Σ Income amounts",
      "Total Expenses = Σ Expense amounts",
      "Net Cash Flow = Income − Expenses  (period flow, NOT a balance)",
      "Savings Rate = Net ÷ Income × 100  (n/a when income = 0)",
      "MoM Change = (current − previous) ÷ previous × 100"],
     size=12.5, color=NAVY)
box(s, Inches(7.55), Inches(4.4), Inches(5.2), Inches(2.5), fill=WHITE,
    line=RGBColor(0xC9, 0xD6, 0xE3))
text(s, Inches(7.75), Inches(4.55), Inches(4.8), Inches(2.2),
     ["Findings from the demo year (simple language)",
      "• Expenses jump in Oct–Dec: festive shopping, food, travel",
      "• Savings rate dips in Nov (74,298 income vs 73,812 expenses)",
      "• Dec is the highest spending month: ₹79,488",
      "• UPI is the most-used payment method (352 of 655)"],
     size=12.5, color=INK)
footer(s, n)

# ============================================================ 13. DASHBOARD
n += 1
s = add_slide()
header(s, "The Application — Overview Dashboard", "Page 1 of 10 · everything computed from stored data")
image_fit(s, SCREENSHOTS / "01_main_overview_dashboard.png",
          Inches(1.4), Inches(1.5), Inches(10.5), Inches(5.3))
footer(s, n)

# ============================================================ 14. TRANSACTIONS
n += 1
s = add_slide()
header(s, "Transaction Management", "Add · History · Edit · Delete with validation and confirmation")
image_fit(s, SCREENSHOTS / "05_add_transaction.png",
          Inches(0.7), Inches(1.55), Inches(6.2), Inches(2.7))
image_fit(s, SCREENSHOTS / "04_transaction_history.png",
          Inches(7.05), Inches(1.55), Inches(5.8), Inches(2.7))
image_fit(s, SCREENSHOTS / "06_edit_transaction.png",
          Inches(0.7), Inches(4.4), Inches(6.2), Inches(2.4))
image_fit(s, SCREENSHOTS / "18_delete_transaction.png",
          Inches(7.05), Inches(4.4), Inches(5.8), Inches(2.4))
footer(s, n)

# ============================================================ 15. ANALYTICS PAGES
n += 1
s = add_slide()
header(s, "Income & Expense Analytics", "Pages 3–4 · distributions, trends and comparisons")
image_fit(s, SCREENSHOTS / "02_income_analytics.png",
          Inches(0.7), Inches(1.55), Inches(6.2), Inches(2.7))
image_fit(s, SCREENSHOTS / "03_expense_analytics.png",
          Inches(7.05), Inches(1.55), Inches(5.8), Inches(2.7))
image_fit(s, SCREENSHOTS / "11_spending_patterns.png",
          Inches(1.6), Inches(4.4), Inches(10.2), Inches(2.5))
footer(s, n)

# ============================================================ 16. BUDGETS
n += 1
s = add_slide()
header(s, "Budget Management", "Page 5 · configurable thresholds, honest statuses")
bullets(s, Inches(0.9), Inches(1.7), Inches(4.9), Inches(4.8), [
    "Overall ('All Categories') + per-category monthly budgets",
    "Statuses: On Track / Approaching / Nearly Exhausted / Exceeded / No Data",
    "Alert thresholds configurable per user (default 75% & 95%), stored in "
    "the settings table",
    "Spent always computed from stored transactions — income never counts "
    "as spending",
    "No transactions for the month → status 'No Data', never a fabricated "
    "warning",
    "Demo: December overall 122.3% used → Exceeded; Food at 75% → "
    "Approaching",
], size=13.5)
image_fit(s, SCREENSHOTS / "10_budget_management.png",
          Inches(6.1), Inches(1.6), Inches(6.7), Inches(3.6))
image_fit(s, SCREENSHOTS / "17_budget_vs_actual_charts.png",
          Inches(6.1), Inches(5.25), Inches(6.7), Inches(1.7))
footer(s, n)

# ============================================================ 17. INSIGHTS
n += 1
s = add_slide()
header(s, "Financial Insights Engine", "Page 7 · transparent, rule-based, never fraudulent claims")
bullets(s, Inches(0.9), Inches(1.7), Inches(5.0), Inches(4.8), [
    "11 rule-based insights, each showing its calculation basis",
    "Examples: biggest expense category, comparable-period spending change, "
    "fastest-growing category, recurring payments, unusual transactions",
    "Unusual = amount > category mean + 2σ (min 3 records) — flagged for "
    "USER REVIEW only, never called fraud",
    "Recurring = same description+category in ≥3 months with stable amounts "
    "(±20%) — labelled 'likely'",
    "No insight is emitted from empty data — informative message instead",
    "Recommendations end with an explicit not-financial-advice disclaimer",
], size=13.5)
image_fit(s, SCREENSHOTS / "12_financial_insights.png",
          Inches(6.2), Inches(1.6), Inches(6.6), Inches(3.6))
image_fit(s, SCREENSHOTS / "11_spending_patterns.png",
          Inches(6.2), Inches(5.3), Inches(6.6), Inches(1.7))
footer(s, n)

# ============================================================ 18. RESULTS
n += 1
s = add_slide()
header(s, "Actual Project Results", "From the executed application and test suite — no invented numbers")
kpis = [
    ("Transactions stored", "655", "24 income · 631 expense", BLUE),
    ("Total income", "₹9,23,377", "12 months of synthetic data", GREEN),
    ("Total expenses", "₹7,25,169", "seasonal spikes in Oct–Dec", RED),
    ("Savings rate", "21.5%", "net ₹1,98,208 for the year", RGBColor(0x7C, 0x3A, 0xED)),
]
for i, (label, value, sub, color) in enumerate(kpis):
    kpi_card(s, Inches(0.9 + i * 3.12), Inches(1.65), Inches(2.95),
             Inches(1.6), label, value, sub, color)
rows = [
    ("Biggest expense category", "Rent — ₹1,81,006 (25.0%)"),
    ("Highest spending month", "Dec 2025 — ₹79,488"),
    ("Most-used payment method", "UPI — 352 of 655 transactions"),
    ("Recurring payments detected", "3 subscriptions (Netflix, Spotify, cloud storage)"),
    ("Data-quality pipeline", "668 raw → 655 valid · 13 rejected with reasons"),
    ("Automated tests", "115 passed (0 failed, 0 skipped)"),
    ("Screenshots / EDA charts", "19 genuine captures / 10 charts"),
]
y = Inches(3.55)
for label, value in rows:
    box(s, Inches(0.9), y, Inches(11.55), Inches(0.46), fill=LIGHT,
        line=RGBColor(0xD7, 0xE3, 0xF0))
    text(s, Inches(1.1), y + Inches(0.05), Inches(4.6), Inches(0.4),
         label, size=12.5, bold=True, color=NAVY)
    text(s, Inches(5.8), y + Inches(0.05), Inches(6.5), Inches(0.4),
         value, size=12.5, color=INK)
    y = Inches(y.inches + 0.52)
footer(s, n)

# ============================================================ 19. TESTING
n += 1
s = add_slide()
header(s, "Testing & Quality Assurance", "Pytest suite + end-to-end workflow through the real app")
bullets(s, Inches(0.9), Inches(1.7), Inches(6.2), Inches(4.8), [
    "115 automated tests across 7 files — all passing",
    "Coverage: DB init & constraints · CRUD · validation · CSV/Excel import "
    "· exports · income/expense/net/savings math · monthly & category "
    "summaries · budget alerts · insights · persistence · user isolation",
    "Honesty-path tests: zero-income savings rate, no-previous-month "
    "comparison, 'No Data' budget status, no fraud language in insights",
    "End-to-end run via Playwright: guest login → add → edit → delete → "
    "import → budget → insights → PDF report",
    "Real bugs found and fixed by the suite (casing broke 'UPI', duplicate "
    "string comparison, missing settings column, …)",
], size=13.5)
box(s, Inches(7.4), Inches(1.7), Inches(5.4), Inches(1.9), fill=NAVY)
text(s, Inches(7.7), Inches(1.95), Inches(4.9), Inches(1.4),
     ["pytest -q", "115 passed in ~4s", "0 failed · 0 skipped"],
     size=16, color=WHITE, font="Consolas")
image_fit(s, SCREENSHOTS / "14_reports_page.png",
          Inches(7.4), Inches(3.85), Inches(5.4), Inches(2.7))
footer(s, n)

# ============================================================ 20. LIMITATIONS
n += 1
s = add_slide()
header(s, "Limitations & Future Improvements", "Documented honestly — no overclaiming")
box(s, Inches(0.9), Inches(1.65), Inches(5.9), Inches(4.9), fill=WHITE,
    line=RGBColor(0xC9, 0xD6, 0xE3))
text(s, Inches(1.15), Inches(1.8), Inches(5.4), Inches(0.5),
     "⚠️ Limitations", size=17, bold=True, color=RED)
bullets(s, Inches(1.15), Inches(2.4), Inches(5.4), Inches(4.0), [
    "Local, single-device app (SQLite); no cloud sync or deployment",
    "Net cash flow is a period calculation — not an account balance",
    "Local auth only: no email verification or Google OAuth (documented as "
    "future work, not fake buttons)",
    "Insights are rule-based heuristics, not ML forecasts",
    "Recurring detection is a transparent pattern rule",
    "No bank connections of any kind",
], size=12.5, gap=4)
box(s, Inches(7.05), Inches(1.65), Inches(5.4), Inches(4.9), fill=WHITE,
    line=RGBColor(0xC9, 0xD6, 0xE3))
text(s, Inches(7.3), Inches(1.8), Inches(4.9), Inches(0.5),
     "🔭 Future improvements", size=17, bold=True, color=GREEN)
bullets(s, Inches(7.3), Inches(2.4), Inches(4.9), Inches(4.0), [
    "Mobile-friendly UI pass",
    "Budget forecasting and savings goals",
    "Recurring-transaction reminders",
    "ML-based category suggestions",
    "Financial trend forecasting",
    "Authorised bank-data integration (with explicit user consent)",
    "Power BI integration and business expense reporting",
], size=12.5, gap=4)
footer(s, n)

# ============================================================ 21. CONCLUSION
n += 1
s = add_slide()
solid_bg(s, NAVY)
box(s, Inches(0), Inches(0), SLIDE_W, Inches(0.18), BLUE)
text(s, Inches(1), Inches(1.3), Inches(11.3), Inches(0.9),
     "Conclusion", size=40, bold=True, color=WHITE)
bullets(s, Inches(1), Inches(2.4), Inches(11.0), Inches(3.2), [
    "A complete, working Expense Tracker App — from data entry and cleaning "
    "to analytics, budgets, insights and PDF reports",
    "Demonstrates the full Data Science lifecycle as a product, not a "
    "prototype: validation, storage, processing, visualization, testing",
    "Built for verifiable proof: 115 passing tests, 19 genuine screenshots, "
    "reproducible synthetic dataset, honest empty states",
    "Ready for local demonstration, GitHub publishing, viva and placement "
    "interviews",
], size=17, color=RGBColor(0xDB, 0xEA, 0xFE), gap=14)
text(s, Inches(1), Inches(5.9), Inches(11.3), Inches(0.6),
     AUTHOR_CREDIT, size=20, bold=True, color=WHITE)
text(s, Inches(1), Inches(6.5), Inches(11.3), Inches(0.4),
     "Thank you · Questions welcome", size=14,
     color=RGBColor(0x93, 0xC5, 0xFD))

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
prs.save(OUTPUT)
print(f"Presentation saved: {OUTPUT}")
print(f"Slides: {len(prs.slides.__iter__.__self__._sldIdLst)}")
