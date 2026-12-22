# Demonstration Script — Expense Tracker App

**Developed by Mohammad Tashfeen**

A complete walkthrough for a demo/viva/class presentation (~7 minutes). Every
step references a real feature verified in this repository. Screenshots with the
same numbers are in `images/screenshots/` as backup if live demo fails.

---

## Pre-demo checklist (5 minutes before)

- [ ] App running: `py -3.12 -m streamlit run app\main.py` → http://localhost:8501
- [ ] Sample dataset present (`data/raw/sample_transactions_raw.csv`) so guest
      seeding works
- [ ] Browser zoom ~100%; sidebar expanded
- [ ] Terminal ready in another window to run `pytest -q` at the end

## Minute 0–1 — Entry experience (screenshot 00)

1. Show the login screen: Sign in / Sign up / **Continue as Guest (demo)**.
2. Say: "Local accounts with PBKDF2-hashed passwords — plaintext is never
   stored. The guest demo is labelled and loads a synthetic dataset."
3. Click **Continue as Guest (demo)**. Toast confirms 655 synthetic
   transactions loaded.

## Minute 1–2 — Overview Dashboard (screenshot 01)

- Point at KPI cards: **Total Income ₹9,23,377 · Expenses ₹7,25,169 · Net Cash
  Flow ₹1,98,208 · Savings Rate 21.5%** — "computed live from SQLite, nothing
  hardcoded."
- Read the budget line: December overall budget **Exceeded (122.3%)** — "the
  app says No Data when there's nothing to warn about, and Exceeded only when
  the maths says so."
- Show the income-vs-expense chart and category donut briefly.

## Minute 2–3 — Transaction management (screenshots 04–06, 18)

1. Open **Transactions → Add**. Add an income: `Salary, ₹5000, Cash today`.
2. Switch to **History** — the new row appears; show filters quickly (search
   "salary", type=Income).
3. **Edit** tab: pick the new transaction, change amount to ₹5500, save, show
   the toast.
4. **Delete** tab: select it, show the confirmation checkbox guard, delete.
   "Every change persists in SQLite immediately — refresh-safe."

## Minute 3–4 — Import & validation (screenshot 13)

1. Open **Import & Export**, upload `data/sample/sample_transactions_import.csv`
   (200 rows incl. the generated dirty rows).
2. Show the preview, then the **data-quality report**: original 200, valid 196,
   1 duplicate, 3 rejected — expand "Why rows were rejected" (invalid date,
   amount ≤ 0, unknown category).
3. Say: "Nothing is imported until I press the button — and only valid rows
   ever reach the database. Duplicates of existing transactions are skipped."
4. Press the import button to show the success summary, then point at the
   transactions count in the sidebar increasing.

## Minute 4–5 — Budgets & patterns (screenshots 10, 11)

1. **Budget Management**: Food at "Approaching", Entertainment "Exceeded" —
   show the progress bars and the threshold sliders (75/95 configurable,
   stored per user).
2. **Spending Patterns**: weekday bars with weekend highlighting, payment
   methods, and the recurring-payments table — "same description+category in
   ≥3 months with stable amounts; it says *likely*, never *guaranteed*."

## Minute 5–6 — Insights & reports (screenshots 12, 14)

1. **Financial Insights**: read 2 cards aloud including the "How it is
   calculated" line (e.g. savings rate formula, comparable-period spending).
2. Show the unusual-transactions table: "flagged for YOUR review — the app
   never calls anything fraud."
3. **Reports**: click **Generate PDF report**, download and open it — KPI
   table, category table, monthly summary, insights; footer shows the author
   credit.

## Minute 6–7 — Proof of quality

1. Terminal: `py -3.12 -m pytest tests/ -q` → **115 passed**.
2. Show `images/screenshots/` (19 files) — "all captured automatically with
   Playwright from the running app."
3. Close: "Synthetic data, honest empty states, tested calculations — this is
   the full Data Science lifecycle as a working product."

## Q&A quick answers

- **Is the data real?** No — synthetic with seed 42, labelled everywhere.
- **Can I connect my bank?** No, by design; documented as future work via an
  authorised aggregator only.
- **Is the net cash flow my balance?** No — period inflow minus outflow; no
  opening balance tracked (stated in the UI).
- **What if income is zero?** Savings rate shows "n/a" — tested behaviour.
