"""
PAGE 8 - Data Import & Export.

CSV/Excel import with column mapping, preview, validation and duplicate
detection; export of the filtered transactions; template download.
Imported rows are validated - invalid rows are never silently accepted.
"""

import io

import pandas as pd
import streamlit as st

from src.config import (
    COLUMN_ALIASES,
    PROCESSED_DATA_DIR,
    SAMPLE_DATA_DIR,
)
from src.transactions.exporter import (
    transactions_as_csv_bytes,
    transactions_as_excel_bytes,
)
from src.transactions.importer import (
    build_import_template_csv,
    commit_import,
    map_columns,
    preview_import,
    read_tabular_file,
)

from app.components.ui import kpi_card, kpi_row, note, page_header, section_header
from app.state import bump_data_version, get_period_df


def _quality_report_html(report: dict) -> None:
    """Render the data-quality report with per-row rejection reasons."""
    kpi_row([
        kpi_card("Original rows", str(report["original_rows"]),
                 tone="net", icon="📄"),
        kpi_card("Valid rows", str(report["valid_rows"]), tone="income",
                 icon="✅"),
        kpi_card("Duplicates in file", str(report["duplicate_rows_in_file"]),
                 tone="warning", icon="👯"),
        kpi_card("Rejected rows", str(report["invalid_rows"]),
                 tone="expense", icon="🚫"),
    ])
    rejected = report["rejected"]
    if rejected:
        st.markdown("**Why rows were rejected:**")
        table = pd.DataFrame(rejected)
        table.columns = ["File row #", "Reason"]
        st.dataframe(table, width='stretch', hide_index=True,
                     height=min(320, 42 + 35 * len(rejected)))
    else:
        st.success("Every row passed validation - nothing was rejected.")

    missing = {k: v for k, v in report["missing_values"].items() if v}
    if missing:
        st.caption("Missing values in the raw file: "
                   + ", ".join(f"{k} ({v})" for k, v in missing.items()))


def run() -> None:
    page_header("📂 Data Import & Export",
                "Bring in transactions from CSV/Excel files (with full "
                "validation) and export your data any time.")

    # =========================================================================
    # IMPORT
    # =========================================================================
    section_header("📥 Import transactions (CSV / Excel)")
    st.caption(
        "Accepted columns are mapped automatically (aliases like 'Txn Date', "
        "'Narration', 'Mode' are recognised). You can adjust the mapping "
        "below before importing."
    )

    col_up, col_tpl = st.columns([2.4, 1])
    with col_up:
        upload = st.file_uploader(
            "Upload a .csv or .xlsx file", type=["csv", "xlsx", "xls"],
            key="import_upload",
        )
    with col_tpl:
        st.markdown("")
        st.download_button(
            "⬇️ Download CSV template",
            data=build_import_template_csv(),
            file_name="import_template.csv", mime="text/csv",
            width='stretch',
        )
        sample_file = SAMPLE_DATA_DIR / "sample_transactions_import.csv"
        if sample_file.exists():
            st.download_button(
                "⬇️ Download sample file (200 rows)",
                data=sample_file.read_bytes(),
                file_name="sample_transactions_import.csv", mime="text/csv",
                width='stretch',
            )

    if upload is None:
        note("Upload a file to begin. Nothing is imported until you review "
             "the preview and press **Import valid rows**.", "info")
        return

    try:
        raw_df = read_tabular_file(upload, upload.name)
    except Exception as exc:  # readable error, no crash
        st.error(f"⚠️ {exc}")
        return

    # --- Column mapping (auto + manual override) ------------------------------
    auto_mapping = {}
    lower_cols = {c.strip().lower(): c for c in raw_df.columns}
    for canonical, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in lower_cols:
                auto_mapping[canonical] = lower_cols[alias]
                break

    mapping = dict(auto_mapping)
    with st.expander("🔧 Column mapping (auto-detected)", expanded=False):
        st.caption("Map each required field to a column from your file.")
        mapping = {}
        cols = list(raw_df.columns) + ["— not present —"]
        for canonical in ["date", "description", "category", "amount",
                          "transaction_type", "payment_method", "notes"]:
            default = auto_mapping.get(canonical, "— not present —")
            picked = st.selectbox(
                f"{canonical}", cols,
                index=cols.index(default) if default in cols else len(cols) - 1,
                key=f"map_{canonical}",
            )
            mapping[canonical] = (
                None if picked == "— not present —" else picked
            )

    # --- Preview --------------------------------------------------------------
    result = preview_import(upload, upload.name, user_mapping=mapping)

    st.markdown("**Preview (first rows of your file):**")
    st.dataframe(result.raw_df, width='stretch', hide_index=True)

    if result.errors:
        for err in result.errors:
            st.error(f"⚠️ {err}")
        return

    section_header("🧪 Data-quality report")
    _quality_report_html(result.quality_report)

    if not result.clean_df.empty:
        st.markdown("**Validated rows ready to import:**")
        preview_clean = result.clean_df.copy()
        preview_clean["date"] = pd.to_datetime(
            preview_clean["date"]).dt.strftime("%d %b %Y")
        st.dataframe(preview_clean.head(25), width='stretch',
                     hide_index=True)

        if st.button(f"📥 Import {len(result.clean_df)} valid rows",
                     type="primary"):
            committed = commit_import(result, st.session_state["user"]["id"])
            bump_data_version()
            if committed.imported_count:
                st.success(
                    f"Imported {committed.imported_count} transactions. "
                    + (f"Skipped {committed.skipped_duplicates} duplicates "
                       "already in the database."
                       if committed.skipped_duplicates else "")
                )
            else:
                st.warning(
                    "Nothing imported - all rows were duplicates of "
                    "existing transactions."
                )
    else:
        st.error("No valid rows to import - please check the rejected-row "
                 "report above.")

    # =========================================================================
    # EXPORT
    # =========================================================================
    section_header("📤 Export transactions")
    df = get_period_df()
    if df.empty:
        st.info("No transactions in the selected period to export.")
        return
    st.caption(f"Exports the {len(df)} transactions of the current sidebar "
               "period (with all columns).")
    c1, c2 = st.columns(2)
    c1.download_button(
        "⬇️ Export period transactions (CSV)",
        data=transactions_as_csv_bytes(df),
        file_name="transactions_period.csv", mime="text/csv",
        width='stretch',
    )
    c2.download_button(
        "⬇️ Export period transactions (Excel)",
        data=transactions_as_excel_bytes(df),
        file_name="transactions_period.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        width='stretch',
    )
