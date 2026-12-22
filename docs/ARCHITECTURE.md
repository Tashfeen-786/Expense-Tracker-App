# Architecture — Expense Tracker App

**Developed by Mohammad Tashfeen**

---

## 1. System architecture diagram

```
                        ┌──────────────────────────────┐
                        │        USER (browser)        │
                        └──────────────┬───────────────┘
                                       │ Streamlit protocol
                        ┌──────────────▼───────────────┐
                        │   STREAMLIT APP (app/)       │
                        │  main.py - auth gate,        │
                        │  sidebar period filter,      │
                        │  st.navigation pages         │
                        │                              │
                        │  pages/  10 feature pages    │
                        │  components/  KPI, charts    │
                        │  state.py  cached data       │
                        └──────────────┬───────────────┘
                                       │ function calls
                        ┌──────────────▼───────────────┐
                        │   BUSINESS LAYER (src/)      │
                        │  transactions/  CRUD+import  │
                        │  preprocessing/ clean+featur │
                        │  analytics/     metrics      │
                        │  budgets/       budgets      │
                        │  insights/      rule engine  │
                        │  reports/       generators   │
                        └──────────────┬───────────────┘
                                       │ parameterised SQL
                        ┌──────────────▼───────────────┐
                        │   SQLITE (data/database/     │
                        │            expense_tracker.db)│
                        │  users | transactions |      │
                        │  budgets | settings          │
                        └──────────────────────────────┘
```

## 2. Module responsibilities

### Presentation layer (`app/`)

| Module | Responsibility |
|---|---|
| `main.py` | Initialises DB, page config, auth gate, sidebar (user identity, period filter, sample-data loader, sign-out), `st.navigation` routing |
| `auth.py` | Sign-in / sign-up / guest demo. Calls `user_repository`; never stores or displays passwords |
| `state.py` | Session state (user, period, data_version), cached loading + feature enrichment of the user's transactions, sample-data seeding |
| `pages/overview.py` | KPI cards, budget strip, income-vs-expense chart, category donut, recent transactions, top insights |
| `pages/transactions.py` | Add / History / Edit / Delete tabs with validation and filtered export |
| `pages/income_analytics.py` | Income KPIs, monthly trend, sources donut, MoM comparison, income history |
| `pages/expense_analytics.py` | Expense KPIs, category charts, MoM table, category detail, heatmap |
| `pages/budgets.py` | Month picker, budget list with statuses/progress, create/update/delete, threshold sliders |
| `pages/spending_patterns.py` | Weekday/weekend, payment methods, frequency, day-of-month, recurring detection |
| `pages/insights.py` | Savings summary, all insight cards, unusual-transaction review table, recommendations |
| `pages/import_export.py` | Upload, mapping UI, preview, quality report, commit, exports |
| `pages/reports.py` | Report tables + downloads; generates Excel workbook and PDF on demand |
| `pages/project_info.py` | Purpose, workflow, stack, dataset, limitations, usage instructions |
| `components/ui.py` | CSS injection, KPI cards, note boxes, status chips, insight cards, footer |
| `components/charts.py` | Plotly builders with shared palette, ₹ hover formatting, zero-based axes |

### Business layer (`src/`)

| Module | Responsibility |
|---|---|
| `config.py` | Paths, categories, payment methods, aliases, thresholds, currency formatters, seed |
| `utils.py` | `parse_date` (ISO → day-first → month-first), `parse_amount` (rejects ≤ 0), text cleaning, month helpers, `safe_divide` |
| `database/connection.py` | Schema DDL, safe init, connections with row factory + FK enforcement, context manager with commit/rollback |
| `database/user_repository.py` | Create user, authenticate (PBKDF2 + `hmac.compare_digest`), guest account |
| `transactions/manager.py` | Validate + CRUD, filter queries, duplicate detection against DB |
| `transactions/importer.py` | File reading (seek(0) for re-reads), alias column mapping, preview → quality report → commit |
| `transactions/exporter.py` | CSV/Excel export to `outputs/exports/` and to bytes for downloads |
| `preprocessing/cleaning.py` | Canonicalization maps (categories, payments, types), row-by-row validation, duplicate-in-file detection, quality report |
| `preprocessing/features.py` | year/month/month_name/year_month/weekday/day_of_month, income/expense flags, signed_amount, monthly aggregates |
| `analytics/financial_metrics.py` | Totals, savings rate (None-safe), monthly/yearly summaries, MoM, averages |
| `analytics/category_analysis.py` | Category summaries with shares, monthly pivot, top categories |
| `analytics/monthly_analysis.py` | Trends, highest month, fair comparable-period comparison |
| `analytics/patterns.py` | Weekday/weekend, payment methods, frequency, recurring heuristic, unusual-expense flagging |
| `budgets/budget_manager.py` | Budget CRUD, threshold settings, status computation (On Track / Approaching / Nearly Exhausted / Exceeded / No Data) |
| `insights/engine.py` | 11 rule-based insights with basis strings, growing-category detection, recommendations with disclaimer |
| `reports/report_generator.py` | Report DataFrames, TXT summary, Excel workbook, multi-section PDF |

## 3. How a transaction moves through the system

1. **User input** — the Add form submits date, description, amount, category,
   type, payment method, notes (or a file arrives via the importer).
2. **Validation** — `validate_transaction()` parses the date (ISO, then
   day-first, then month-first), parses the amount (rejecting ≤ 0 and
   non-numeric), normalizes category/payment spelling through alias maps, and
   enforces type/category consistency. Failures raise `ValidationError` with a
   human-readable message shown in the UI.
3. **Storage** — a parameterised `INSERT` writes the row with `created_at` /
   `updated_at` stamps. CHECK constraints are the final guard (amount > 0,
   valid types).
4. **Cache refresh** — the page bumps `data_version`; the cached loader
   re-queries SQLite and re-runs `add_time_features()`.
5. **Analytics** — pages call analytics functions against the enriched
   DataFrame: totals, category summaries, monthly summaries, patterns, budget
   statuses, insights.
6. **Visualization** — Plotly figures render with ₹ hover text; tables render
   with `format_currency` (Indian grouping).
7. **Reporting** — the Reports page (or `scripts/generate_reports.py`) builds
   CSV/Excel/TXT/PDF outputs from the same stored rows.

## 4. Technology-stack decision record

| Criterion | Option A (Beginner) | **Option B (Intermediate — selected)** | Option C (Advanced) |
|---|---|---|---|
| Tools | CSV + Jupyter + Matplotlib | SQLite + Streamlit + Plotly + full pipeline | FastAPI + PostgreSQL + extras |
| Difficulty | Low | Medium | High |
| Features | Static analysis only | Working app: CRUD, import/export, budgets, insights, PDF | Same + API + server DB |
| Development complexity | Hours | Days (this build) | Weeks + ops overhead |
| Hardware requirements | Minimal | Minimal (no GPU, local SQLite) | Server/hosting recommended |
| Portfolio value | Notebook-level proof | Runnable product with tests + screenshots | Strong but overkill for scope |
| Maintenance | Low | Low–medium | High |
| Expected outcome | Charts in a notebook | Verifiable end-to-end product | Enterprise-style system |

Option B was selected because it demonstrates the complete data-science +
application lifecycle while remaining honest about scope: no paid APIs, no cloud
subscriptions, no GPU, everything runs locally.
