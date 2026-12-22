"""
Shared utilities and exceptions used across the Expense Tracker App.
"""

from __future__ import annotations

from datetime import datetime, date

import pandas as pd


class ValidationError(ValueError):
    """Raised when user-supplied transaction data fails validation."""


def today() -> date:
    """Return today's date (local machine)."""
    return date.today()


def parse_date(value) -> pd.Timestamp:
    """Parse a date-like value into a pandas Timestamp.

    Tries ISO format first (most common from exports), then day-first
    (common in Indian files), then month-first. Raises ValidationError
    when nothing works, so invalid dates are never silently accepted.
    """
    if isinstance(value, (datetime, pd.Timestamp)):
        return pd.Timestamp(value).normalize()
    if isinstance(value, date):
        return pd.Timestamp(value)
    if value is None or (isinstance(value, float) and pd.isna(value)):
        raise ValidationError("Date is missing.")
    return parse_date_flexible(str(value).strip())


def parse_date_flexible(text: str) -> pd.Timestamp:
    """Parse a date string trying ISO, day-first and month-first formats."""
    import warnings

    attempts = (
        {"format": "%Y-%m-%d"},
        {"format": "%d/%m/%Y"},
        {"dayfirst": True},
        {"dayfirst": False},
    )
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for kwargs in attempts:
            try:
                parsed = pd.to_datetime(text, errors="raise", **kwargs)
            except Exception:
                continue
            if not pd.isna(parsed):
                return pd.Timestamp(parsed).normalize()
    raise ValidationError(f"Invalid date value: {text!r}")


def parse_amount(value) -> float:
    """Parse an amount into a positive float.

    Accepts strings like "1,250.50" or "₹250". Rejects zero, negative and
    non-numeric values with a ValidationError (never silently converted).
    """
    if value is None or (isinstance(value, float) and pd.isna(value)):
        raise ValidationError("Amount is missing.")
    if isinstance(value, str):
        cleaned = (
            value.replace(",", "")
            .replace("\u20b9", "")
            .replace("Rs", "")
            .replace("rs.", "")
            .strip()
        )
        if cleaned == "":
            raise ValidationError("Amount is missing.")
        try:
            value = float(cleaned)
        except ValueError as exc:
            raise ValidationError(f"Amount is not a number: {value!r}") from exc
    try:
        amount = float(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"Amount is not a number: {value!r}") from exc
    if pd.isna(amount):
        raise ValidationError("Amount is missing.")
    if amount <= 0:
        raise ValidationError(
            f"Amount must be greater than zero (received {amount})."
        )
    return round(amount, 2)


def clean_text(value, max_length: int = 200) -> str:
    """Trim and collapse whitespace in free-text fields."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    text = " ".join(str(value).split())
    return text[:max_length]


def month_key(value) -> str:
    """Return the 'YYYY-MM' key for a date-like value."""
    ts = parse_date(value)
    return f"{ts.year:04d}-{ts.month:02d}"


def month_label(value: str) -> str:
    """Convert 'YYYY-MM' to a readable label like 'Jan 2025'."""
    try:
        ts = pd.Timestamp(f"{value}-01")
        return ts.strftime("%b %Y")
    except Exception:
        return str(value)


def previous_month_key(value: str) -> str:
    """Return the 'YYYY-MM' key of the month preceding the given month."""
    ts = pd.Timestamp(f"{value}-01") - pd.DateOffset(months=1)
    return f"{ts.year:04d}-{ts.month:02d}"


def safe_divide(numerator, denominator):
    """Divide safely, returning None when the denominator is zero/None."""
    try:
        if denominator in (0, None) or pd.isna(denominator):
            return None
        return float(numerator) / float(denominator)
    except (TypeError, ZeroDivisionError):
        return None
