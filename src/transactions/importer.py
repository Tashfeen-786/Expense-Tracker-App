"""
CSV / Excel import pipeline with validation, preview and reporting.

The importer never silently accepts bad data:
1. The file is read and its columns are mapped to canonical columns
   (auto-detected with COLUMN_ALIASES, adjustable via the UI).
2. Rows are cleaned/validated (see preprocessing.cleaning).
3. A data-quality report shows original/valid/invalid/duplicate counts
   and the exact reason each row was rejected.
4. Only valid rows are inserted; database duplicates are detected first
   and reported.
"""

from __future__ import annotations

import io
from pathlib import Path

import pandas as pd

from src.config import COLUMN_ALIASES
from src.preprocessing.cleaning import clean_transactions
from src.transactions.manager import TransactionManager
from src.utils import ValidationError


class ImportResult:
    """Container for one import attempt (preview -> validate -> commit)."""

    def __init__(self):
        self.filename: str = ""
        self.raw_df: pd.DataFrame = pd.DataFrame()
        self.mapped_df: pd.DataFrame = pd.DataFrame()
        self.clean_df: pd.DataFrame = pd.DataFrame()
        self.quality_report: dict = {}
        self.imported_count: int = 0
        self.skipped_duplicates: int = 0
        self.errors: list[str] = []

    @property
    def success(self) -> bool:
        return not self.errors and self.imported_count > 0


def read_tabular_file(file_like, filename: str = "") -> pd.DataFrame:
    """Read a CSV or Excel file into a DataFrame.

    Accepts a filesystem path, a file-like object (e.g. Streamlit
    UploadedFile) or raw bytes. The stream position is reset before
    reading so the same file object can be read multiple times in one
    run. Raises ValidationError for unsupported extensions or unreadable
    files.
    """
    name = filename or getattr(file_like, "name", "") or "upload"
    suffix = Path(name).suffix.lower()

    try:
        if hasattr(file_like, "seek"):
            try:
                file_like.seek(0)
            except Exception:
                pass  # some streams cannot seek; pandas may still read them
        if suffix in (".csv", ".txt"):
            return pd.read_csv(file_like)
        if suffix in (".xlsx", ".xls", ".xlsm"):
            return pd.read_excel(file_like)
        raise ValidationError(
            f"Unsupported file type '{suffix}'. Please upload a .csv or .xlsx file."
        )
    except ValidationError:
        raise
    except Exception as exc:
        raise ValidationError(
            f"Could not read the file. Please check the format. ({exc})"
        ) from exc


def map_columns(df: pd.DataFrame,
                user_mapping: dict[str, str] | None = None) -> pd.DataFrame:
    """Map DataFrame columns to canonical transaction columns.

    user_mapping maps canonical column -> original column name. Columns
    not provided are auto-detected with alias matching; unmatched canonical
    columns are filled with NaN (and rows get rejected with clear reasons
    during cleaning, rather than crashing).
    """
    mapping: dict[str, str] = {}
    original_cols_lower = {c.strip().lower(): c for c in df.columns}

    if user_mapping:
        for canonical, original in user_mapping.items():
            if original and original in df.columns:
                mapping[canonical] = original

    # Auto-detect anything still missing using known aliases
    for canonical, aliases in COLUMN_ALIASES.items():
        if canonical in mapping:
            continue
        for alias in aliases:
            if alias in original_cols_lower:
                mapping[canonical] = original_cols_lower[alias]
                break

    out = pd.DataFrame(index=df.index)
    for canonical in ["date", "description", "category", "amount",
                      "transaction_type", "payment_method", "notes"]:
        out[canonical] = df[mapping[canonical]] if canonical in mapping else pd.NA
    return out


def preview_import(file_like, filename: str = "",
                   user_mapping: dict | None = None,
                   rows: int = 8) -> ImportResult:
    """Read + map + clean a file WITHOUT inserting anything.

    Returns an ImportResult with the preview DataFrame, cleaned rows and
    the full quality report. Call commit_import() to actually insert.
    """
    result = ImportResult()
    result.filename = filename
    try:
        raw = read_tabular_file(file_like, filename)
    except ValidationError as exc:
        result.errors.append(str(exc))
        return result

    if raw.empty:
        result.errors.append("The file contains no data rows.")
        return result

    result.raw_df = raw.head(rows)
    mapped = map_columns(raw, user_mapping)
    result.mapped_df = mapped.head(rows)

    clean_df, report = clean_transactions(mapped)
    result.clean_df = clean_df
    result.quality_report = report
    return result


def commit_import(result: ImportResult, user_id: int,
                  db_path=None) -> ImportResult:
    """Insert the valid rows from a previewed ImportResult.

    Duplicates that already exist in the database are skipped and counted,
    never inserted twice.
    """
    if result.errors:
        return result

    manager = TransactionManager(db_path)
    clean = result.clean_df.copy()

    if clean.empty:
        result.imported_count = 0
        return result

    # Detect duplicates already present in the database
    dup_mask = manager.find_existing_duplicates(user_id, clean)
    result.skipped_duplicates = int(dup_mask.sum())
    fresh = clean[~dup_mask]

    inserted = 0
    for _, row in fresh.iterrows():
        try:
            manager.add_transaction(
                user_id,
                date=row["date"],
                description=row["description"],
                amount=row["amount"],
                category=row["category"],
                transaction_type=row["transaction_type"],
                payment_method=row["payment_method"],
                notes=row.get("notes", ""),
            )
            inserted += 1
        except ValidationError as exc:
            # A row can still fail final DB validation; report it honestly.
            result.quality_report["rejected"].append(
                {"row_number": "-", "reason": str(exc)}
            )
            result.errors.append(f"One row was rejected during insert: {exc}")

    result.imported_count = inserted
    return result


def import_file(file_like, filename: str, user_id: int,
                user_mapping: dict | None = None,
                db_path=None) -> ImportResult:
    """One-shot import (preview + commit). Used by scripts and tests."""
    result = preview_import(file_like, filename, user_mapping)
    if not result.errors:
        commit_import(result, user_id, db_path)
    return result


def load_sample_dataframe(path) -> pd.DataFrame:
    """Load the packaged sample dataset (cleaned CSV) as a DataFrame."""
    return pd.read_csv(path)


def import_dataframe(df: pd.DataFrame, user_id: int, db_path=None) -> ImportResult:
    """Import an in-memory DataFrame (e.g. the generated sample dataset).

    The DataFrame must already use canonical column names. Rows are still
    cleaned and validated - nothing is inserted blindly.
    """
    result = ImportResult()
    result.filename = "sample_dataset"
    clean_df, report = clean_transactions(df)
    result.clean_df = clean_df
    result.quality_report = report
    commit_import(result, user_id, db_path)
    return result


def build_import_template_csv() -> str:
    """Return a small CSV template string for users to download."""
    template = (
        "Date,Description,Category,Amount,Transaction Type,Payment Method,Notes\n"
        "2025-01-01,Magazine subscription,Subscriptions,499,Expense,Credit Card,Monthly\n"
        "2025-01-05,Grocery shopping,Groceries,1250.50,Expense,UPI,\n"
        "2025-01-31,Monthly salary,Salary,55000,Income,Bank Transfer,\n"
    )
    return template


def excel_bytes(df: pd.DataFrame, sheet_name: str = "Transactions") -> bytes:
    """Serialise a DataFrame to Excel bytes (for in-app downloads)."""
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name=sheet_name)
    return buffer.getvalue()


def csv_bytes(df: pd.DataFrame) -> bytes:
    """Serialise a DataFrame to CSV bytes (for in-app downloads)."""
    return df.to_csv(index=False).encode("utf-8")
