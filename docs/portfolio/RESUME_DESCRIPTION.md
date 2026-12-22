# Portfolio Materials — Expense Tracker App

**Developed by Mohammad Tashfeen**

Ready-to-use content for resumes, LinkedIn, Instagram and GitHub. Every claim
matches what the repository actually contains and verifies.

---

## 1. Resume — project description

**Expense Tracker App using Data Science** — Python, Pandas, NumPy, SQLite,
Streamlit, Plotly, Matplotlib, Seaborn, ReportLab, Pytest
*Personal portfolio project · Developed by Mohammad Tashfeen*

- Built a complete personal-finance web application (10-page Streamlit UI) that
  records, validates and analyzes income and expenses with persistent SQLite
  storage, per-user data isolation and PBKDF2-hashed local authentication.
- Implemented a data-cleaning pipeline that validates every imported row
  (dates, amounts, categories, duplicates) and rejects invalid data with
  documented reasons; produced a 668→655-row data-quality report on a seeded
  synthetic dataset.
- Engineered financial analytics: net cash flow, savings rate (zero-income
  safe), month-over-month trends with fair comparable-period comparisons,
  category shares, weekday/payment-pattern analysis, recurring-payment
  detection and >2σ unusual-transaction flagging.
- Delivered monthly budgets with configurable alert thresholds (75%/95%),
  rule-based insights engine where every insight displays its calculation
  basis, and CSV/Excel/PDF report exports.
- Verified quality with 115 automated Pytest tests (0 failures) covering CRUD,
  validation, import/export, calculations, budget alerts and user isolation;
  generated 19 genuine Playwright screenshots and 10 EDA charts from the
  running app.

**Short 2-line version for a resume skills section:**

> Expense Tracker App (Python · SQLite · Streamlit · Plotly · Pandas · Pytest):
> full CRUD finance web app with validated CSV/Excel import, budget alerts,
> rule-based insights and PDF reporting; 115 passing tests + automated
> screenshots.

## 2. LinkedIn showcase post

> 💰 New portfolio project: Expense Tracker App using Data Science
>
> I built a complete, working expense-management web application — not a
> notebook, a real product:
>
> ✅ Add, edit, delete and search income/expense transactions
> ✅ CSV & Excel import with automatic column mapping and a data-quality
>    report (invalid rows are rejected with reasons — never silently "fixed")
> ✅ Interactive Plotly dashboards: income vs expenses, category breakdowns,
>    monthly trends, weekday and payment patterns
> ✅ Monthly budgets with configurable alert thresholds
> ✅ A rule-based insights engine that shows HOW every insight was calculated
> ✅ CSV / Excel / PDF report exports
> ✅ SQLite storage with per-user isolation and PBKDF2-hashed passwords
> ✅ 115 automated tests — all passing
>
> The demo runs on a clearly-labelled synthetic dataset (fixed seed, fully
> reproducible) covering a full year with seasonal spending spikes — so the
> dashboards have something real to show without touching anyone's actual
> financial data.
>
> Tech stack: Python · Pandas · NumPy · SQLite · Streamlit · Plotly ·
> Matplotlib · Seaborn · Openpyxl · ReportLab · Pytest · Playwright
>
> What I learned: the hardest part wasn't the charts — it was making every
> calculation honest (zero-income months, partial-month comparisons, "No Data"
> budget states) so the app never shows a plausible-looking wrong number.
>
> Repository: [your GitHub link] — screenshots generated automatically from
> the running app with Playwright.
>
> #dataScience #python #fintech #pandas #streamlit #portfolio

## 3. Instagram caption

> 💸 I built my own expense tracker from scratch! 📊
>
> Full working app — record income & expenses, interactive dashboards,
> monthly budgets with alerts, and an insights engine that literally shows
> you how every number was calculated 🧠✨
>
> Built with Python, Pandas & Streamlit · 115 automated tests ✅
> Demo runs on a synthetic year of data (clearly labelled — no real bank data!)
>
> Swipe for screenshots → (dashboard, budgets, import validation, PDF reports)
>
> #python #datascience #streamlit #fintech #coding #buildinpublic
> #expenseTracker #pandas #portfolioProject

## 4. HR interview explanation (30 seconds)

> "It's a complete expense-tracking web app I built end-to-end: data entry and
> CSV import with validation, a real database, dashboards, budgets with
> alerts, and downloadable PDF reports. I treated it like a product — wrote
> 115 automated tests, generated real screenshots automatically, and kept
> everything honest by labelling the demo data as synthetic. It taught me the
> full lifecycle: data cleaning, analytics, application development and
> testing."

## 5. Technical interview explanation (45 seconds)

> "Three-layer architecture: Streamlit presentation, a business layer with
> validated CRUD, a cleaning pipeline, analytics modules, a budget manager and
> a rule-based insights engine, all over SQLite accessed exclusively with
> parameterised, user-scoped queries. Amounts are stored positive with
> transaction_type carrying the financial meaning; savings rate handles zero
> income; comparisons only use comparable periods. Quality was enforced with
> 115 Pytest tests and Playwright-verified screenshots of the running app."
