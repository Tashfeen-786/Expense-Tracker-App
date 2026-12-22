# Interview Preparation — Expense Tracker App

**Developed by Mohammad Tashfeen**

Everything below describes what was **actually built and verified** — use these
answers confidently because they match the repository.

---

## Part 1 — The 60-second explanation (HR / non-technical)

> "I built a complete expense-tracker web application using Data Science. You
> record income and expenses, and it automatically organizes everything into
> categories, shows interactive dashboards, tracks monthly budgets with alerts,
> and generates insights like your biggest spending categories or likely
> recurring payments. Everything is stored in a real SQLite database, all
> calculations are done with Pandas, and it produces downloadable PDF and Excel
> reports. I used synthetic data to demonstrate it, wrote 115 automated tests,
> and automated real screenshots of the running app for my portfolio."

## Part 2 — Technical explanation (2 minutes)

> "It's a three-layer Python application. The presentation layer is a multipage
> Streamlit app with custom CSS and Plotly charts. The business layer has a
> transaction manager with strict validation, a cleaning pipeline that rejects
> invalid rows with documented reasons, feature engineering that derives month,
> weekday and income/expense flags, analytics modules for totals, monthly
> trends, category and payment-pattern analysis, a budget manager with
> configurable alert thresholds, and a rule-based insights engine where every
> insight prints its calculation basis. The storage layer is SQLite with CHECK
> constraints, indexes and per-user isolation, accessed only through
> parameterised queries. Amounts are stored positive and transaction_type
> decides their financial meaning; savings rate returns n/a instead of crashing
> on zero income; month-over-month comparisons only use comparable periods. I
> verified it with 115 Pytest tests and generated the README screenshots
> automatically with Playwright against the running app."

## Part 3 — 20 interview questions with answers

**1. Explain your Expense Tracker App project.**
A data-driven personal-finance web app that records and categorizes income and
expenses in SQLite, validates every input, computes financial analytics with
Pandas (totals, net cash flow, savings rate, monthly trends, category and
payment patterns), manages monthly budgets with configurable alerts, generates
transparent rule-based insights and exports CSV/Excel/PDF reports. Built with
Streamlit for the UI, Plotly for interactive charts and Pytest for 115 automated
tests.

**2. What problem does it solve?**
Manual tracking is unorganized and slow: people can't see category breakdowns,
monthly changes or budget overruns without doing maths. The app stores every
transaction once and answers those questions automatically — including flagging
likely recurring payments and unusual transactions for review.

**3. What data did you use?**
A fully synthetic, reproducible dataset generated with NumPy's seeded RNG
(fixed seed 42): one full year, 668 raw rows covering income (salary with
appraisal, freelance, interest), expenses across 13 categories with seasonal
variation, plus deliberately dirty rows (invalid dates, negative/zero amounts,
unknown categories, duplicates) to demonstrate the cleaning pipeline. It's
labelled as synthetic everywhere — never presented as real bank data.

**4. Walk me through your data-cleaning pipeline.**
Rows go through date parsing (ISO → day-first → month-first attempts), amount
parsing (commas and ₹ stripped; ≤ 0 rejected), type standardization
("debit"/"dr" → Expense), category and payment-method canonicalization via alias
maps, and type/category consistency checks. Invalid rows are rejected with the
exact reason, duplicates within a file are detected, and a quality report
records original/valid/invalid counts, missing values and standardization
counts. The same pipeline powers the CSV/Excel importer.

**5. Why SQLite instead of CSV files or PostgreSQL?**
CSV can't enforce constraints or per-user isolation and requires full reloads.
PostgreSQL needs a server — unnecessary for a local portfolio app. SQLite gives
real SQL: CHECK constraints (amount > 0, valid types), indexes for the common
user+date/month queries, transactions with commit/rollback, and zero
configuration since it ships with Python.

**6. How do you prevent SQL injection?**
Every query uses parameterised placeholders (`?`) with values bound by sqlite3 —
no string formatting of user input anywhere. Filters are built as fixed SQL
fragments with separate parameter lists.

**7. How are passwords handled?**
PBKDF2-HMAC-SHA256 with 120,000 iterations and a per-user random 16-byte salt,
compared using hmac.compare_digest for timing safety. Plaintext is never stored
or logged, and failed sign-ins return one generic message. Email verification
and OAuth are documented as future work rather than faked.

**8. How is data isolated between users?**
Every read/write includes `WHERE user_id = ?` from the session user; tests
verify user B cannot fetch, update or delete user A's rows, and FKs cascade
deletes. The guest demo is a separate flagged account.

**9. What is your sign convention for amounts?**
Stored amounts are always positive; transaction_type ('Income'/'Expense') gives
the value its meaning. Analytics sum income and expenses separately from that
column, and a derived signed_amount exists only for net-flow charts. This
avoids sign bugs and keeps imports simple.

**10. What is net cash flow — is it a balance?**
Net cash flow = total income − total expenses **for the selected period**. It is
not an account balance because no opening balance is tracked; the UI states
this next to the figure. Savings rate = net ÷ income × 100, and returns
"n/a" (None) when income is zero instead of a fake value.

**11. How do monthly comparisons stay fair?**
The insights engine compares the latest month with the previous month; if the
latest month looks partial (last transaction > 2 days before month end) it
compares only the same day-range of the previous month, and returns no
comparison at all when previous-month data doesn't exist — never a misleading
percentage.

**12. How does budget tracking work?**
Budgets are stored per (user, month, category) with a UNIQUE constraint —
re-saving upserts. For each budget the app computes spent (expenses of that
scope that month — income never counts), remaining, percent_used, and a status:
On Track / Approaching / Nearly Exhausted / Exceeded, against user-configurable
thresholds (default 75%/95%). With no transactions the status is honestly "No
Data" — no fabricated warnings.

**13. How does the insights engine work?**
Rule-based, deterministic functions over the current selection — biggest
category, highest month, comparable-period change, fastest-growing category
(first vs second half of the period), budget warnings, most-used payment
method, largest transaction, unusual expenses (> 2σ above the category average,
only when the category has ≥ 3 records) and recurring payments (same
description+category in ≥ 3 months with stable amounts). Every card shows its
calculation basis. The engine never calls anything fraud and emits nothing from
empty data.

**14. What visualizations did you create and why?**
Interactive: grouped income/expense bars with a net-cash-flow line, category
donut, horizontal category bars, weekday bars with weekend highlighting,
payment-method dual-axis chart, category×month heatmap, budget-vs-actual bars.
Static (Matplotlib/Seaborn) versions exist for reports. Bar axes start at zero,
₹ formatting is consistent, and empty data shows an explanatory message rather
than a blank chart.

**15. How does the CSV/Excel import work?**
The file is read (with a seek(0) so it can be re-read), columns are
auto-mapped via alias tables ("Narration" → description, "Mode" → payment
method) with a manual override UI, rows are validated by the cleaning pipeline,
and the user sees a preview plus a data-quality report before anything is
committed. Existing-database duplicates are detected and skipped, and only
valid rows are inserted.

**16. What bugs did the tests catch?**
Real examples: a missing import in the cleaning module; .title() casing that
broke "UPI"; amount strings ("1250.50" vs "1250.5") breaking duplicate
comparison; a missing settings column for threshold upserts; ambiguous
comparable-period logic for multi-month selections; and empty-DataFrame budget
status crashing on a missing year_month column. All were fixed and re-tested.

**17. How did you verify the UI?**
Beyond unit tests, I automated Playwright against the running app: signed in as
guest, navigated every page, uploaded a real CSV for the import preview, clicked
the PDF-generation button, and captured 19 screenshots — all inspected for
readability, ₹ formatting and correct labels. A full-page-reload lesson was
learned the hard way (it creates a new session), so navigation uses sidebar
links.

**18. What was the hardest technical challenge?**
Making comparisons honest: partial months, zero income, empty categories and
duplicate detection all have "insufficient data" paths that must return None or
n/a rather than a plausible-looking wrong number. Designing those paths and
testing them (e.g. test_zero_income_savings_rate_is_none,
test_no_comparison_without_previous_data, test_no_data_no_fake_warning) took
the most thought.

**19. How would you scale or improve it?**
Near-term: ML category suggestions, budget forecasting, savings goals,
recurring reminders. If it became multi-user/cloud: move to PostgreSQL +
FastAPI for a real API, add OAuth/email verification, object storage for
exports, and observability. Bank integration would only ever be via an
authorised aggregator API with user consent — the app currently makes no bank
connections at all.

**20. How do you explain it to a non-technical person?**
"It's like a smart diary for your money: you note what you earn and spend, it
keeps everything safe in a local database, does all the maths, draws clear
charts, warns you when you're crossing your budget, and gives you tidy PDF
reports."

## Part 4 — Viva / demonstration script (5 minutes)

1. **Login screen** (00 screenshot) — sign-up/sign-in/guest options; mention
   PBKDF2 hashing and data isolation.
2. **Overview Dashboard** — KPIs computed live (₹9.2L income, 21.5% savings
   rate), December budget "Exceeded" chip, income-vs-expense chart.
3. **Transactions** — add an income, show it in history, edit it, delete it
   with confirmation; search/filter demo.
4. **Import & Export** — upload the sample CSV, show the data-quality report
   with rejection reasons, then cancel (nothing committed).
5. **Budget Management** — show Food at 75% → "Approaching", Entertainment
   exceeded; adjust a threshold slider and re-save.
6. **Financial Insights** — read 2–3 cards and their "How it is calculated"
   lines; unusual-transaction table emphasised as review-only.
7. **Reports** — download the PDF live; open it showing KPI + category tables.
8. **Close with tests** — run `pytest -q` (115 passed) and show
   `images/screenshots/`.

## Part 5 — Resume / LinkedIn lines

See `docs/portfolio/` for ready-to-use resume bullets, a LinkedIn showcase
post, an Instagram caption, the GitHub publishing guide and commit plan.
