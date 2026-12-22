"""
Export transactions and summaries to CSV / Excel files or bytes.

Exports are written under outputs/exports/ by default; the Streamlit app
also serves the same bytes as browser downloads.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pandas as pd

from src.config import EXPORT_DIR
from src.transactions.importer import csv_bytes, excel_bytes


def _timestamp() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def export_transactions_csv(df: pd.DataFrame, path=None) -> Path:
    """Write transactions to CSV; returns the file path."""
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    if path is None:
        path = EXPORT_DIR / f"transactions_export_{_timestamp()}.csv"
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    return path


def export_transactions_excel(df: pd.DataFrame, path=None,
                              sheet_name: str = "Transactions") -> Path:
    """Write transactions to Excel; returns the file path."""
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    if path is None:
        path = EXPORT_DIR / f"transactions_export_{_timestamp()}.xlsx"
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name=sheet_name)
    return path


def transactions_as_csv_bytes(df: pd.DataFrame) -> bytes:
    """CSV bytes of a transactions DataFrame (browser download)."""
    return csv_bytes(df)


def transactions_as_excel_bytes(df: pd.DataFrame) -> bytes:
    """Excel bytes of a transactions DataFrame (browser download)."""
    return excel_bytes(df)
