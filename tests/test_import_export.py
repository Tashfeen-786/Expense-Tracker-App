"""
Tests 7-9: CSV import, Excel import and CSV export.
"""

import io

import pandas as pd

from src.transactions.exporter import (
    export_transactions_csv,
    transactions_as_csv_bytes,
    transactions_as_excel_bytes,
)
from src.transactions.importer import (
    commit_import,
    import_dataframe,
    map_columns,
    preview_import,
)


class TestColumnMapping:
    def test_alias_mapping(self, dirty_dataframe):
        mapped = map_columns(dirty_dataframe)
        assert list(mapped.columns) == [
            "date", "description", "category", "amount",
            "transaction_type", "payment_method", "notes",
        ]

    def test_user_mapping_overrides(self, dirty_dataframe):
        mapped = map_columns(
            dirty_dataframe,
            {"description": "Category", "category": "Description"},
        )
        assert mapped["description"].iloc[0] == "Groceries"
        assert mapped["category"].iloc[0] == "Grocery shopping"


class TestCSVImport:
    def test_preview_reports_quality(self, dirty_dataframe):
        buffer = io.StringIO(dirty_dataframe.to_csv(index=False))
        result = preview_import(buffer, "test.csv")
        assert result.errors == []
        report = result.quality_report
        assert report["original_rows"] == 8
        # Rows: 2 valid + 1 recoverable-with-standardisation... compute below
        assert report["valid_rows"] >= 2
        assert report["invalid_rows"] + report["duplicate_rows_in_file"] \
            == report["original_rows"] - report["valid_rows"]

    def test_invalid_rows_are_rejected_with_reasons(self, dirty_dataframe):
        buffer = io.StringIO(dirty_dataframe.to_csv(index=False))
        result = preview_import(buffer, "test.csv")
        reasons = " ".join(r["reason"] for r in result.quality_report["rejected"])
        assert "invalid date" in reasons
        assert "amount must be greater than zero" in reasons
        assert "unknown category" in reasons

    def test_commit_import_inserts_valid_rows_only(self, temp_db, user_id, dirty_dataframe):
        buffer = io.StringIO(dirty_dataframe.to_csv(index=False))
        result = preview_import(buffer, "test.csv")
        commit_import(result, user_id, temp_db)
        assert result.imported_count == result.quality_report["valid_rows"]
        assert result.imported_count > 0
        # The negative-amount and invalid-date rows must not be present
        from src.transactions.manager import TransactionManager

        df = TransactionManager(temp_db).get_transactions_df(user_id)
        assert (df["amount"] > 0).all()

    def test_database_duplicates_skipped(self, temp_db, user_id, dirty_dataframe):
        buffer = io.StringIO(dirty_dataframe.to_csv(index=False))
        result = preview_import(buffer, "test.csv")
        commit_import(result, user_id, temp_db)
        first_count = result.imported_count

        # Import the exact same file again: everything is a DB duplicate
        buffer2 = io.StringIO(dirty_dataframe.to_csv(index=False))
        result2 = preview_import(buffer2, "test.csv")
        commit_import(result2, user_id, temp_db)
        assert result2.imported_count == 0
        assert result2.skipped_duplicates == first_count

    def test_unsupported_extension_rejected(self, user_id):
        result = preview_import(io.StringIO("x"), "data.json")
        assert result.errors
        assert "Unsupported file type" in result.errors[0]

    def test_sample_dataset_import_via_dataframe(self, temp_db, user_id):
        sample = pd.read_csv(
            __import__("pathlib").Path(
                __import__("src.config", fromlist=["PROCESSED_DATA_DIR"])
                .PROCESSED_DATA_DIR / "sample_transactions_clean.csv"
            )
        )
        result = import_dataframe(sample, user_id, temp_db)
        assert result.imported_count == len(sample)
        assert result.quality_report["valid_rows"] == len(sample)


class TestExcelImport:
    def test_excel_roundtrip_import(self, temp_db, user_id, dirty_dataframe):
        buffer = io.BytesIO()
        dirty_dataframe.to_excel(buffer, index=False, sheet_name="Sheet1")
        buffer.seek(0)
        result = preview_import(buffer, "transactions.xlsx")
        assert result.errors == []
        assert result.quality_report["original_rows"] == 8
        commit_import(result, user_id, temp_db)
        assert result.imported_count == result.quality_report["valid_rows"]


class TestExport:
    def test_csv_export_file(self, seeded_user, manager, tmp_path):
        df = manager.get_transactions_df(seeded_user)
        path = export_transactions_csv(df, tmp_path / "export.csv")
        loaded = pd.read_csv(path)
        assert len(loaded) == len(df)

    def test_csv_bytes_download(self, seeded_user, manager):
        df = manager.get_transactions_df(seeded_user)
        data = transactions_as_csv_bytes(df)
        loaded = pd.read_csv(io.BytesIO(data))
        assert len(loaded) == len(df)

    def test_excel_bytes_download(self, seeded_user, manager):
        df = manager.get_transactions_df(seeded_user)
        data = transactions_as_excel_bytes(df)
        loaded = pd.read_excel(io.BytesIO(data))
        assert len(loaded) == len(df)
