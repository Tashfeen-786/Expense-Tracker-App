"""
Central configuration for the Expense Tracker App.

This module defines:
- All project paths (data, outputs, images, database)
- Business constants (categories, payment methods, transaction types)
- Budget alert thresholds (defaults, user-configurable at runtime)
- Currency formatting helpers (Indian Rupee, Indian digit grouping)
- Synthetic dataset parameters (fixed random seed for reproducibility)
"""

from pathlib import Path

# ---------------------------------------------------------------------------
# PROJECT PATHS
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
SAMPLE_DATA_DIR = DATA_DIR / "sample"
DB_DIR = DATA_DIR / "database"
DB_PATH = DB_DIR / "expense_tracker.db"

OUTPUT_DIR = PROJECT_ROOT / "outputs"
REPORT_DIR = OUTPUT_DIR / "reports"
CHART_OUTPUT_DIR = OUTPUT_DIR / "charts"
EXPORT_DIR = OUTPUT_DIR / "exports"

IMAGES_DIR = PROJECT_ROOT / "images"
SCREENSHOT_DIR = IMAGES_DIR / "screenshots"
GRAPH_DIR = IMAGES_DIR / "graphs"

APP_STYLES = PROJECT_ROOT / "app" / "styles" / "custom.css"

# ---------------------------------------------------------------------------
# CURRENCY
# ---------------------------------------------------------------------------
CURRENCY_SYMBOL = "\u20b9"  # ₹ (Indian Rupee)


def format_currency(value, decimals: int = 0, symbol: str = CURRENCY_SYMBOL) -> str:
    """Format a number using Indian digit grouping (e.g. ₹12,50,000).

    Indian grouping places the last three digits in one group and every
    group before that contains two digits. Handles None / NaN safely.
    """
    import math

    if value is None:
        return "\u2014"  # em dash for missing values
    try:
        num = float(value)
    except (TypeError, ValueError):
        return "\u2014"
    if math.isnan(num):
        return "\u2014"
    negative = num < 0
    num = abs(round(num, decimals))
    text = f"{num:.{decimals}f}"
    if "." in text:
        integer_part, fraction = text.split(".")
    else:
        integer_part, fraction = text, ""
    if len(integer_part) > 3:
        head, tail = integer_part[:-3], integer_part[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        integer_part = ",".join(groups + [tail])
    sign = "-" if negative else ""
    result = f"{sign}{symbol}{integer_part}"
    if fraction:
        result += f".{fraction}"
    return result


def format_compact_currency(value) -> str:
    """Compact Indian currency for chart axis labels (₹55K, ₹1.2L, ₹2.3Cr)."""
    import math

    if value is None or (isinstance(value, float) and math.isnan(value)):
        return ""
    num = float(value)
    negative = num < 0
    num = abs(num)
    if num >= 1_00_00_000:
        text = f"{num / 1_00_00_000:.1f}Cr"
    elif num >= 1_00_000:
        text = f"{num / 1_00_000:.1f}L"
    elif num >= 1_000:
        text = f"{num / 1_000:.0f}K"
    else:
        text = f"{num:.0f}"
    return f"{'-' if negative else ''}{CURRENCY_SYMBOL}{text}"


# ---------------------------------------------------------------------------
# BUSINESS CONSTANTS
# ---------------------------------------------------------------------------
TRANSACTION_TYPES = ["Income", "Expense"]

EXPENSE_CATEGORIES = [
    "Food",
    "Transport",
    "Rent",
    "Bills",
    "Shopping",
    "Healthcare",
    "Education",
    "Entertainment",
    "Travel",
    "Groceries",
    "Subscriptions",
    "Personal Care",
    "Other",
]

INCOME_CATEGORIES = [
    "Salary",
    "Freelance",
    "Business",
    "Investments",
    "Other Income",
]

ALL_CATEGORIES = INCOME_CATEGORIES + EXPENSE_CATEGORIES

PAYMENT_METHODS = [
    "Cash",
    "UPI",
    "Debit Card",
    "Credit Card",
    "Bank Transfer",
    "Other",
]

BUDGET_ALL_CATEGORY = "All Categories"

# ---------------------------------------------------------------------------
# BUDGET ALERT THRESHOLDS (percent of budget consumed)
# These are defaults; each user can change them in the Budget page.
# ---------------------------------------------------------------------------
DEFAULT_APPROACHING_THRESHOLD = 75.0
DEFAULT_WARNING_THRESHOLD = 95.0
DEFAULT_EXCEEDED_THRESHOLD = 100.0

BUDGET_THRESHOLD_KEYS = {
    "approaching": "budget_threshold_approaching",
    "warning": "budget_threshold_warning",
}

# ---------------------------------------------------------------------------
# SYNTHETIC DATASET PARAMETERS
# The dataset is fully synthetic and reproducible: it is generated with a
# fixed random seed so every regeneration produces identical data.
# ---------------------------------------------------------------------------
RANDOM_SEED = 42
SAMPLE_DATA_START = "2025-01-01"
SAMPLE_DATA_END = "2025-12-31"

# Canonical database columns for a transaction record
TRANSACTION_COLUMNS = [
    "transaction_id",
    "date",
    "description",
    "category",
    "amount",
    "transaction_type",
    "payment_method",
    "notes",
]

# Alias mapping used by the importer to map arbitrary user file columns
# to canonical database columns (case-insensitive, many common spellings).
COLUMN_ALIASES = {
    "date": [
        "date", "txn date", "transaction date", "transaction_date",
        "txn_date", "payment date", "posted date", "day",
    ],
    "description": [
        "description", "details", "particulars", "narration", "memo",
        "remark", "remarks", "item", "transaction description",
    ],
    "category": ["category", "expense category", "type of expense", "group", "head"],
    "amount": ["amount", "value", "amount (inr)", "amt", "price", "total", "sum"],
    "transaction_type": [
        "transaction type", "transaction_type", "type", "txn type",
        "debit/credit", "debit or credit", "direction", "dr/cr",
    ],
    "payment_method": [
        "payment method", "payment_method", "payment", "mode",
        "payment mode", "paid via", "paid through", "method",
    ],
    "notes": ["notes", "note", "comments", "comment", "extra", "remarks2"],
}

# Software credit shown in the app footer and reports
AUTHOR_CREDIT = "Developed by Mohammad Tashfeen"
