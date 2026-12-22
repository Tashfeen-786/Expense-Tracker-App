# Testing Report — Expense Tracker App

**Developed by Mohammad Tashfeen**

This report documents the **actual** test execution performed on the shipped
code. All numbers below come from real runs, not estimates.

---

## 1. Automated test suite (Pytest)

Command executed:

```bash
python -m pytest tests/ -v
```

**Latest result (verbatim):**

```
============================= test session starts ==============================
platform linux -- Python 3.13.18, pytest-9.0.3
collected 115 items

tests/test_analytics.py::TestFinancialTotals::test_income_and_expense_totals PASSED
...
tests/test_transactions.py::TestCRUD::test_duplicate_detection_in_database PASSED

============================= 115 passed in 4.17s ==============================
```

### Coverage by requirement

| # | Required test area | Test file / examples | Result |
|---|---|---|---|
| 1 | Database initialization | `test_database.py::TestDatabaseInitialization` — tables created, idempotent re-init, CHECK constraints reject negative amounts & invalid types | ✅ 4/4 |
| 2 | Transaction creation | `test_transactions.py::TestCRUD::test_create_and_read` | ✅ |
| 3 | Transaction editing | `TestCRUD::test_edit_transaction`, `test_edit_invalid_value_rejected` | ✅ |
| 4 | Transaction deletion | `TestCRUD::test_delete_transaction` (incl. double-delete → False) | ✅ |
| 5 | Duplicate handling | `TestCRUD::test_duplicate_detection_in_database`, `TestCleaning::test_duplicate_rows_in_file_detected` | ✅ |
| 6 | Data validation | `test_transactions.py::TestValidation` — zero/negative/non-numeric amounts, invalid dates (incl. day-first acceptance), bad types/categories/payment methods, empty descriptions | ✅ 10/10 |
| 7 | CSV import | `test_import_export.py::TestCSVImport` — quality report counts, per-row rejection reasons, valid-only commit, DB-duplicate skipping, unsupported extension, full sample-dataset import | ✅ 6/6 |
| 8 | Excel import | `TestExcelImport::test_excel_roundtrip_import` (xlsx in-memory round trip) | ✅ |
| 9 | CSV export | `TestExport` — file export, CSV bytes download, Excel bytes download | ✅ 3/3 |
| 10 | Income calculations | `test_analytics.py::TestFinancialTotals` — exact totals (₹1,91,000 fixture) | ✅ |
| 11 | Expense calculations | `test_net_cash_flow_math` (expected_expense = 66049) | ✅ |
| 12 | Net cash flow | `test_net_cash_flow_math`, `test_empty_dataframe_safe` | ✅ |
| 13 | Savings rate | `test_savings_rate` + `test_zero_income_savings_rate_is_none` (no division-by-zero) | ✅ |
| 14 | Monthly summaries | `TestMonthlySummary` — per-month values, MoM change columns, yearly summary, averages | ✅ 7/7 |
| 15 | Category summaries | `TestCategorySummary` — sorted totals, ~100% shares, income categories, pivot, empty safety | ✅ 5/5 |
| 16 | Budget calculations | `test_budgets.py::TestBudgetCRUD` — set/get, upsert, delete, All Categories, invalid inputs, persistence across connections | ✅ 8/8 |
| 17 | Budget alerts | `TestBudgetStatus` — spent/remaining math, On Track / Approaching (75%) / Nearly Exhausted (~96.8%) / Exceeded (200%), **No Data honesty**, configurable thresholds (50/60), threshold validation, income ignored | ✅ 10/10 |
| 18 | Insight generation | `test_insights.py::TestInsightGeneration` — insights from real data, every insight has a basis, negative-cashflow detection, empty-data safety, budget warnings, **no fraud/unauthorised language** | ✅ 6/6 |
| 19 | Database persistence | `TestPersistence` — transactions survive reconnection; updates persist across fresh manager instances | ✅ |
| 20 | User isolation | `test_user_isolation_between_accounts` — user B cannot fetch/update/delete user A's transactions | ✅ |

Additional non-required suites also pass: cleaning-pipeline behaviour (7 tests),
feature engineering (2), recurring/unusual detection (3), pattern analytics (5),
savings/recommendation disclaimers (2), report generation incl. real PDF header
check (3). **Total: 115 tests, 115 passed, 0 failed, 0 skipped.**

Fixes made during test-driven development (bugs the suite caught and verified):

1. `clean_text` missing import in the cleaning module — found on first run.
2. `.title()` casing broke "UPI" → standardizers now normalise payment/category
   spellings (also improves UX: "gpay" is accepted and mapped).
3. Duplicate detection compared "1250.5" vs "1250.50" strings → amounts are now
   rounded/normalised before comparison.
4. Settings table lacked `updated_at` column used by the threshold upsert.
5. Comparable-period comparison now compares the latest month vs its previous
   month with same-day-range fairness for partial months (was ambiguous for
   multi-month selections).
6. Empty-DataFrame budget status crashed on missing `year_month` → now derives it
   from dates and keeps proper columns.

---

## 2. End-to-end workflow test (through the running application)

Executed via Playwright against `streamlit run app/main.py` (the same run that
produced `images/screenshots/`):

| Step | Action | Observed result |
|---|---|---|
| 1 | Application startup | Server on 0.0.0.0:8501, HTTP 200, login screen rendered |
| 2 | Guest sign-in | Session established; 655 synthetic transactions seeded; toast shown |
| 3 | Review dashboard | KPI cards computed (₹9,23,377 / ₹7,25,169 / ₹1,98,208 / 21.5%) |
| 4 | Add Income (Transactions → Add) | Form validates and saves; toast "Transaction saved"; history updates |
| 5 | Add Expense | Saved with validation; appears in history |
| 6 | Edit transaction | Prefilled form; changes persisted (verified by re-read) |
| 7 | Analyze data | Overview / Income / Expense / Patterns pages reflect the change after cache bump |
| 8 | Set budget | Budget saved via upsert; status computed from stored transactions |
| 9 | Generate insights | Cards recomputed including budget warnings (Dec: Exceeded 122.3%) |
| 10 | Export report | CSV/Excel downloads work; PDF generated (real `%PDF-` header, multi-section) |

Dashboard-after-change verification: the `data_version` cache bump makes every
page re-query SQLite on the next rerun — verified by observing the added
transaction in the history table and the updated totals on the Overview page.

## 3. Screenshot verification checklist

All 19 captures in `images/screenshots/` were inspected after generation:

- ✅ Readable text and ₹ currency formatting (headless Chromium with DejaVu fonts)
- ✅ Correct chart labels and legends; no overlapping Plotly titles (titles are
  provided by styled section headers instead)
- ✅ No broken layout, missing elements, or visible stack traces
- ✅ Real sample data everywhere (655-row synthetic dataset), no fake states
- ✅ Distinct content per page (hash-checked, no duplicated captures)

## 4. Known issues / notes

- Automated tests run on CPython 3.13 in the build environment; the documented
  target is Python 3.12 on Windows — the code path is identical.
- Playwright-based screenshots require the app to be running; the script fails
  loudly (never fabricates) if a page does not load.
- Two early screenshot rounds were discarded because a full-page reload created a
  new Streamlit session (losing the login); the script now navigates via sidebar
  links, and that lesson is documented in the script's comments.
