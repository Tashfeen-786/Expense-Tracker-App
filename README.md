# 💰 Expense Tracker App using Data Science

A complete, working personal-finance web application that records, organizes and
analyzes income and expenses — with a polished Streamlit dashboard, SQLite
storage, budget management, a transparent insights engine, CSV/Excel import with
full data validation, CSV/Excel/PDF reports, 115 automated tests and genuine
screenshots.

> **Developed by Mohammad Tashfeen**
> Educational Data Science project · All sample data is synthetic and clearly labelled.

---

## 📌 Overview

Manual expense tracking is painful: receipts and bank statements pile up, spending
categories stay unclear, monthly summaries are time-consuming, and overspending is
noticed too late. This project turns raw transactions into clear dashboards,
budget alerts and data-driven insights.

**What the app actually does (all implemented and verified):**

| Area | Capability |
|---|---|
| 🧾 Transactions | Add, edit, delete with validation; searchable/filterable history (date, month, category, type, payment method, amount range, text search) |
| 📥 Import | CSV & Excel upload with auto column mapping, preview, per-row validation, data-quality report, duplicate detection, import confirmation |
| 📤 Export | Filtered CSV/Excel downloads, monthly/category/income/budget reports, transaction summary, multi-section PDF |
| 📊 Analytics | Income, expense, net cash flow, savings rate, category & monthly summaries, MoM comparisons, weekday/payment patterns, recurring detection |
| 🎯 Budgets | Monthly overall + per-category budgets, utilisation bars, configurable approaching/nearly-exhausted alerts, "No Data" honesty state |
| 🔍 Insights | Rule-based findings computed from real data, each showing its calculation basis; unusual transactions flagged for user review (never called fraud) |
| 👤 Accounts | Local sign-up/sign-in with PBKDF2-hashed passwords, per-user data isolation, guest demo (Mohammad Tashfeen) preloaded with a synthetic year of data |

---

## 🖼️ Screenshots (generated automatically from the running app)

All screenshots in [`images/screenshots/`](images/screenshots) were captured by
`scripts/take_screenshots.py` driving the **real running application** with
Playwright — no mockups.

| | |
|---|---|
| ![Overview Dashboard](images/screenshots/01_main_overview_dashboard.png) | ![Budget Management](images/screenshots/10_budget_management.png) |
| *Overview Dashboard — KPI cards, budget status, charts* | *Budget Management — statuses, utilisation, thresholds* |
| ![Financial Insights](images/screenshots/12_financial_insights.png) | ![CSV Import](images/screenshots/13_csv_import_preview.png) |
| *Financial Insights — every card shows its calculation basis* | *CSV Import — preview, mapping and data-quality report* |

More: login screen, income/expense analytics, transaction history, add/edit/delete
forms, spending patterns, reports, project info — see
[`images/screenshots/`](images/screenshots) (19 files) and the static EDA charts in
[`images/graphs/`](images/graphs) (10 files).

---

## 🧠 Problem statement

1. Expenses are scattered across receipts, UPI logs and statements.
2. Spending categories and trends are hard to see without analysis.
3. Monthly summaries and income-vs-expense comparisons need manual maths.
4. Budgets (when they exist) are not tracked against actual spending.
5. Recurring payments and unusual charges go unnoticed.

**Solution:** a local, data-driven expense tracker that stores every transaction in
SQLite, validates all input, computes analytics with Pandas/NumPy and presents
interactive Plotly dashboards, budgets and rule-based insights.

---

## 🛠️ Technology stack (Option B — Intermediate, selected after comparing A/B/C)

| Layer | Technology | Why |
|---|---|---|
| Language | Python 3.12 | Cross-platform, huge data ecosystem |
| Data processing | Pandas, NumPy | Grouping, aggregation, feature engineering |
| Storage | SQLite | Zero-config file database, real SQL constraints, per-user isolation |
| Web app | Streamlit | Fast, Python-only UI with multipage navigation |
| Interactive charts | Plotly | Hoverable ₹-formatted charts for the dashboard |
| Static charts | Matplotlib, Seaborn | Publication-style EDA images for reports |
| Excel | Openpyxl | .xlsx import/export |
| PDF | ReportLab | Multi-section financial PDF report |
| Testing | Pytest | 115 automated tests across the whole pipeline |

*(Option A — CSV/Jupyter only — was rejected as too limited for a working product;
Option C — FastAPI/PostgreSQL — was rejected as unnecessary complexity for a local
portfolio project. Full comparison in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).)*

---

## 🏗️ Architecture

```
USER INPUT / IMPORT
        |
        v
TRANSACTION MANAGEMENT (add / edit / delete / search)
        |
        v
DATA VALIDATION (dates, amounts, categories, types, payment methods)
        |
        v
SQLITE DATABASE (users / transactions / budgets / settings)
        |
        v
PANDAS DATA PROCESSING (feature engineering: month, weekday, flags)
        |
        v
DATA CLEANING AND QUALITY REPORTING
        |
        v
FINANCIAL ANALYTICS (totals, categories, monthly trends, patterns)
        |
        v
VISUALIZATION AND REPORTS (Plotly charts, CSV/Excel/PDF reports)
        |
        v
FINANCIAL INSIGHTS (transparent rule-based engine)
        |
        v
USER DASHBOARD AND EXPORTS
```

Detailed module responsibilities and data-flow explanation:
[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

---

## 🗃️ Dataset explanation & generation methodology

- **The bundled dataset is 100% synthetic** — generated by
  [`scripts/generate_dataset.py`](scripts/generate_dataset.py) with a fixed seed
  (`RANDOM_SEED = 42`), so it is fully reproducible. It never represents real bank
  data and is labelled as sample data everywhere it appears.
- Covers **12 months (Jan–Dec 2025)** with realistic behaviour: monthly salary with
  a mid-year appraisal, occasional freelance income, seasonal spikes (festive
  shopping in Oct/Nov, higher summer electricity bills, December food/travel), and
  Indian payment habits (UPI-heavy, cards, cash, rent via bank transfer).
- A controlled set of **dirty rows** is included on purpose (missing values,
  invalid dates, negative/zero amounts, unknown categories, duplicates, type typos,
  recoverable spellings) so the cleaning pipeline demonstrates genuine work:
  `668 raw rows → 655 valid rows`, 13 rejected with reasons.
- Files: `data/raw/sample_transactions_raw.csv` (original, with dirty rows),
  `data/processed/sample_transactions_clean.csv` (pipeline output with engineered
  features), `data/sample/` (import-ready CSV/Excel + template).
- Field reference: [`docs/DATA_DICTIONARY.md`](docs/DATA_DICTIONARY.md).

---

## 🧮 Financial calculations (implemented exactly)

```
Total Income    = Σ amount where transaction_type = 'Income'
Total Expenses  = Σ amount where transaction_type = 'Expense'
Net Cash Flow   = Total Income − Total Expenses        # period flow, NOT a bank balance
Savings Rate    = Net Cash Flow ÷ Total Income × 100   # only when income > 0
Percent Used    = spent ÷ budget × 100                 # per budget, per month
MoM Change      = (current month − previous month) ÷ previous month × 100
```

Amounts are stored **positive**; `transaction_type` carries the financial meaning.
Zero-income months return `n/a` savings rate instead of crashing or showing a fake
value. Comparisons only use comparable periods. Methodology:
[`docs/ANALYTICS_METHODOLOGY.md`](docs/ANALYTICS_METHODOLOGY.md).

---

## ⚙️ Installation & running

Prerequisites: **Python 3.12** (Windows `py -3.12` verified; macOS/Linux
`python3`), no GPU, no paid services.

```powershell
# Windows PowerShell
py -3.12 --version
py -3.12 -m pip install -r requirements.txt
py -3.12 scripts\generate_dataset.py        # create the synthetic dataset
py -3.12 -m streamlit run app\main.py       # start the app -> http://localhost:8501
```

```bash
# macOS / Linux
python3 --version
python3 -m pip install -r requirements.txt
python3 scripts/generate_dataset.py
python3 -m streamlit run app/main.py
```

First time in the app: **Continue as Guest (demo)** loads a synthetic year of data
so every feature can be explored instantly — or create your own account and add
transactions yourself. Optional virtual environment:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Full guide with troubleshooting: [`docs/INSTALLATION_GUIDE.md`](docs/INSTALLATION_GUIDE.md).
One-click Windows launcher: [`run_project.bat`](run_project.bat).

---

## 🧪 Testing

115 automated Pytest tests cover database initialisation, CRUD, validation,
CSV/Excel import, exports, financial calculations, monthly/category summaries,
budget logic and alerts, insight generation, persistence and user isolation.

```powershell
py -3.12 -m pytest tests/ -v
```

Latest run: **115 passed** in ~4s — details and evidence:
[`docs/TESTING_REPORT.md`](docs/TESTING_REPORT.md).

---

## 📂 Folder structure

```
Expense-Tracker-App/
├── app/                    # Streamlit application (presentation layer)
│   ├── main.py             #   entry point: auth gate, sidebar, navigation
│   ├── auth.py             #   sign in / sign up / guest demo
│   ├── state.py            #   shared session state + cached data loading
│   ├── pages/              #   10 feature pages (overview, transactions, ...)
│   ├── components/         #   KPI cards, charts, UI helpers
│   ├── styles/             #   custom.css
│   └── assets/
├── src/                    # Business logic (no UI code)
│   ├── config.py           #   paths, categories, currency, seed
│   ├── utils.py            #   validation helpers
│   ├── database/           #   SQLite schema, connections, user repository
│   ├── transactions/       #   CRUD manager, importer, exporter
│   ├── preprocessing/      #   cleaning pipeline + feature engineering
│   ├── analytics/          #   financial metrics, categories, trends, patterns
│   ├── budgets/            #   budget manager + alert statuses
│   ├── insights/           #   rule-based insight engine
│   └── reports/            #   report tables + CSV/Excel/TXT/PDF generation
├── data/
│   ├── raw/                # sample_transactions_raw.csv (with dirty rows)
│   ├── processed/          # sample_transactions_clean.csv (pipeline output)
│   ├── sample/             # import-ready CSV/Excel + template
│   └── database/           # expense_tracker.db (created at runtime, gitignored)
├── notebooks/              # executed EDA walkthrough notebook
├── outputs/                # generated reports/charts/exports
├── images/
│   ├── screenshots/        # 19 genuine Playwright captures
│   └── graphs/             # 10 static EDA charts
├── docs/                   # technical documentation + portfolio materials
├── tests/                  # 115 Pytest tests
├── scripts/                # dataset generation, charts, reports, screenshots
├── requirements.txt
├── run_project.bat         # Windows launcher
├── run_tests.bat
├── generate_reports.bat
├── .gitignore
└── LICENSE                 # custom All Rights Reserved (Mohammad Tashfeen)
```

---

## 📄 Documentation

| Document | Contents |
|---|---|
| [PROJECT_OVERVIEW.md](docs/PROJECT_OVERVIEW.md) | Objective, industry relevance, simple + technical explanations |
| [ARCHITECTURE.md](docs/ARCHITECTURE.md) | Module map, data flow, tech-stack comparison |
| [DATA_DICTIONARY.md](docs/DATA_DICTIONARY.md) | Every field of every table/file |
| [DATABASE_DOCUMENTATION.md](docs/DATABASE_DOCUMENTATION.md) | Schema, constraints, queries, security model |
| [ANALYTICS_METHODOLOGY.md](docs/ANALYTICS_METHODOLOGY.md) | Exact formulas + worked examples |
| [INSTALLATION_GUIDE.md](docs/INSTALLATION_GUIDE.md) | Step-by-step Windows/macOS/Linux setup |
| [TESTING_REPORT.md](docs/TESTING_REPORT.md) | Real test execution results + E2E workflow |
| [TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) | Common errors and fixes |
| [INTERVIEW_PREPARATION.md](docs/INTERVIEW_PREPARATION.md) | 20 Q&A, viva script, HR/technical explanations |
| [docs/portfolio/](docs/portfolio/) | Resume text, LinkedIn post, Instagram caption, GitHub publishing guide, demo script |

---

## 📊 Actual results (from the shipped synthetic dataset, verified)

| Metric | Value |
|---|---|
| Transactions stored | 655 (24 income, 631 expense) |
| Total income | ₹9,23,377 |
| Total expenses | ₹7,25,169 |
| Net cash flow | ₹1,98,208 |
| Savings rate | 21.5% |
| Biggest expense category | Rent (₹1,81,006 · 25.0%) |
| Highest spending month | Dec 2025 (₹79,488) |
| Most-used payment method | UPI (352 of 655 transactions) |
| Likely recurring payments detected | 3 (Netflix/Spotify/cloud subscriptions) |
| Data-quality pipeline | 668 raw → 655 valid, 13 rejected with reasons |
| Automated tests | 115 passed |
| Screenshots / EDA charts | 19 / 10 generated from the real app |

---

## ⚠️ Limitations (documented honestly)

- Local, single-device app (SQLite file) — no cloud sync or deployment.
- Net cash flow is a **period calculation, not an account balance** (no opening
  balance tracked); the UI states this wherever the figure appears.
- Local authentication only: PBKDF2 password hashing, no email verification or
  Google OAuth (documented as optional future work, not fake buttons). The guest
  demo account is shared by anyone using this machine.
- Insights are **rule-based heuristics, not ML forecasts**, and are not
  professional financial advice.
- Recurring detection is a transparent pattern rule (≥3 months, stable amounts).
- No bank connections of any kind — and none are implied.

## 🔭 Future improvements

Mobile-friendly UI pass · budget forecasting · recurring transaction reminders ·
ML-based category suggestions · savings goals · authorised bank-data integration
(Setting up with user consent) · Power BI integration · separate business-expense
reporting.

---

## 👤 Author

**Mohammad Tashfeen** — Developer

- Repository: `Expense-Tracker-App-using-Data-Science`
- License: custom All Rights Reserved — see [LICENSE](LICENSE)
- The credit "Developed by Mohammad Tashfeen" appears in the app footer, every
  generated report and this documentation.

---
Developed by Mohammad Tashfeen · Expense Tracker App using Data Science · All
amounts in ₹ (INR) · Sample data is synthetic and clearly labelled.
