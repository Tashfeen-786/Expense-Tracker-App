# Project Overview — Expense Tracker App using Data Science

**Developed by Mohammad Tashfeen**

---

## 1. Objective

Build a data-driven application that lets individuals and small businesses
**record, organize, monitor and analyze financial transactions**, and turn them
into dashboards, budgets, insights and reports — implemented as a complete,
working product (not a notebook or a static dashboard).

The 11 concrete capabilities, all implemented and verified:

1. Record income
2. Record expenses
3. Categorize transactions (5 income + 13 expense categories)
4. View transaction history with search and filters
5. Analyze spending patterns (weekday, weekend, payment method, day-of-month)
6. Compare income and expenses (totals and monthly trends)
7. Monitor monthly financial trends (with month-over-month changes)
8. Identify major spending categories (ranked, with shares)
9. Set and monitor budgets (overall + per category, configurable alerts)
10. Generate useful financial insights (rule-based, with calculation basis)
11. Export financial reports (CSV, Excel, TXT, PDF)

## 2. Problems it solves

| Problem | How the app solves it |
|---|---|
| Poor expense tracking | One-click add form; every transaction stored immediately in SQLite |
| Unorganized records | Typed, validated, per-user database rows with timestamps |
| Unclear spending categories | Auto-standardized categories + ranked category charts |
| No monthly summaries | Monthly summary table + charts computed on demand |
| Hard income-vs-expense comparison | Dedicated KPIs, grouped bars and net-cash-flow line |
| Unnoticed spending increases | MoM change table and comparable-period spending insight |
| No budget visibility | Budget page with utilisation bars and threshold alerts |
| Time-consuming manual calculations | Everything computed automatically from stored data |

## 3. Simple explanation (non-technical)

Think of the app as a smart digital diary for money. You tell it what you earned
or spent, when, on what and how you paid. The app keeps everything safely in a
local database, does all the maths for you — how much you earned, spent and kept
— draws clear charts, warns you when you cross your budgets, points out likely
recurring payments and lets you download neat reports.

## 4. Technical explanation

A three-layer Python application:

- **Presentation layer** (`app/`): a multipage Streamlit application with custom
  CSS, KPI cards and interactive Plotly charts. Pages read a shared, cached,
  feature-enriched DataFrame from `app/state.py`; write operations bump a data
  version so caches refresh immediately.
- **Business layer** (`src/`): transaction CRUD with validation
  (`transactions/manager.py`), a cleaning pipeline that rejects invalid rows with
  reasons (`preprocessing/cleaning.py`), feature engineering
  (`preprocessing/features.py`), analytics modules (`analytics/`), budget
  management with configurable thresholds (`budgets/budget_manager.py`), a
  rule-based insights engine (`insights/engine.py`) and report generators
  (`reports/report_generator.py`).
- **Storage layer** (`src/database/`): SQLite with four tables (users,
  transactions, budgets, settings), CHECK constraints, indexes, foreign keys and
  parameterised queries only. Passwords are PBKDF2-HMAC-SHA256 hashed with random
  salts; every query is scoped by `user_id` so data stays isolated.

Sign convention: amounts are stored positive; `transaction_type` ('Income' /
'Expense') gives the value its financial meaning. Net cash flow is a **period
calculation**, not an account balance — no opening balance is tracked, and the UI
says so wherever the figure is shown.

## 5. Workflow

```
data input → validation → storage → analysis → visualization → insights → decision-making
```

A transaction added at 10:00 is validated instantly, stored in SQLite, appears in
the dashboard charts on the next rerun (cache bump), feeds budget statuses, and
is included in every report until edited or deleted.

## 6. Industry relevance

Expense-tracking capabilities similar to the ones in this project power products
across the financial industry. Public examples of platforms that use comparable
data-driven systems include **Google Pay, CRED, Mint, Razorpay, Paytm,
Splitwise and PhonePe** (named in the source PDF). This project is an
independent educational work and is **not affiliated with, endorsed by, or
connected to** any of these companies.

How analysts use transaction data in these domains (and what this project
demonstrates on synthetic data):

- **Spending totals and category breakdowns** — `expense_category_summary()`
- **Monthly changes** — `monthly_summary()` + `month_over_month_change()`
- **Payment-method patterns** — `payment_method_summary()`
- **Income vs expense comparisons** — `financial_totals()`, `monthly_summary()`
- **Decision-support reports** — `report_generator.py` (CSV/Excel/PDF pack)

Typical use cases by sector:

| Sector | Application |
|---|---|
| Personal-finance apps | Budgeting, categorization, savings insights |
| Banking | Transaction summaries and spend analysis for account holders |
| FinTech platforms | Categorised feeds, recurring-payment detection |
| Business expense management | Employee reimbursements, monthly cost reports |
| Accounting services | Visual client expense summaries |
| E-commerce | Operational expense and category analysis |

No market statistics, adoption numbers or savings claims are invented in this
documentation — every quantitative figure here comes from the project's own
verified execution on clearly labelled synthetic data.
