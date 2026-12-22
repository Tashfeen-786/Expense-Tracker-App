# Analytics Methodology — Expense Tracker App

**Developed by Mohammad Tashfeen**

Every calculation below is implemented in `src/analytics/`, `src/budgets/` and
`src/insights/`, is covered by automated tests, and is shown to the user with its
basis in the Insights page. Nothing on the dashboard is hardcoded.

---

## 1. Sign convention

Entered amounts are stored **positive** (`amount REAL CHECK (amount > 0)`); the
`transaction_type` column gives the value its financial meaning. Analytics never
sign-flip stored values; where a signed value is needed (net-flow charts),
`signed_amount = +amount (Income) | −amount (Expense)` is derived in feature
engineering. Income and expense aggregations are computed **separately** from the
same column.

## 2. Core financial metrics (`analytics/financial_metrics.py`)

| Metric | Formula | Edge handling |
|---|---|---|
| Total Income | Σ amount WHERE type='Income' | 0.0 when none |
| Total Expenses | Σ amount WHERE type='Expense' | 0.0 when none |
| Net Cash Flow | Total Income − Total Expenses | 0.0 when no rows |
| Savings Rate | (Net ÷ Income) × 100 | **None when income = 0** — the UI shows "n/a"; no division by zero, no fake 0% |
| Average transaction | mean(amount) | None when empty |
| Largest expense | row with max(amount) among expenses | None when no expenses |

**Balance note (displayed in the app):** net cash flow is a *period* calculation —
it compares inflows and outflows of the selected window. It is **not an account
balance** because no opening balance is tracked.

## 3. Monthly and yearly summaries

- `monthly_summary(df)`: one row per `year_month` with income, expense,
  net_cash_flow, savings_rate, transaction_count.
- `month_over_month_change(summary)`: `pct_change() × 100` on income/expense
  columns; the first month has no predecessor → NaN (shown as "—" rather than a
  misleading 0%).
- `yearly_summary(df)`: same logic grouped by year.

Worked example (from the shipped dataset): February income 60000, expenses
46099 → net 13901 → savings rate 23.2%.

## 4. Category analytics (`analytics/category_analysis.py`)

`category_summary(df, type)` returns per category: total, count, avg, min, max and
`share_pct = category_total ÷ grand_total × 100` (0 when the grand total is 0 —
avoids division by zero). Income and expense categories are computed from their
respective type filters only. `largest_expense_category()` ranks by total.

## 5. Fair period comparisons (`analytics/monthly_analysis.py`)

`comparable_period_spend(df)` compares the **latest month with its previous
month**:

- If the latest month looks **partial** (last transaction > 2 days before month
  end), the comparison uses only the **same day-range of the previous month**, so
  a 10-day window is never compared against a 31-day total.
- If the latest month is complete, both full months are compared.
- When no previous-month data exists the function returns **None** — the UI shows
  no comparison rather than inventing one. The `comparable` string in the result
  states exactly which windows were compared, and the insight card repeats it.

## 6. Pattern analytics (`analytics/patterns.py`)

| Analysis | Method |
|---|---|
| Weekday pattern | Expenses grouped by weekday (Monday-first), totals + counts |
| Weekend share | (Sat+Sun expense) ÷ total expense × 100 |
| Payment methods | Count + expense total per method; most-used by count with share % |
| Frequency | Transactions + average amount per month |
| Day-of-month profile | Expense totals by calendar day (1–31) |

### Recurring-payment detection (heuristic, transparent)

A (lowercased description, category) group is **likely recurring** when:
1. it appears in ≥ 3 **distinct** months, and
2. its amounts are stable: median absolute deviation ÷ median ≤ 0.20.

The result table shows months seen, median amount and total paid, with the rule
printed under it. It is labelled "likely", never guaranteed.

### Unusual-expense flagging (for review, never fraud labels)

An expense is flagged when `amount > category_mean + 2 × category_std` and the
category has ≥ 3 records (so the statistics are meaningful). The table lists the
transaction beside its category average. The UI states explicitly that these are
**for the user's own review** — the app does not call any transaction fraud or
unauthorised.

## 7. Budget analytics (`budgets/budget_manager.py`)

For each budget of the selected month:

```
spent        = Σ expenses of that scope in that month      (income never counts)
remaining    = budget_amount − spent
percent_used = spent ÷ budget_amount × 100
```

Statuses against configurable thresholds (defaults 75% / 95%, stored per user in
`settings`):

| Condition | Status |
|---|---|
| No expense transactions for the month | **No Data** (no fabricated warnings) |
| percent_used < approaching threshold | On Track |
| approaching ≤ percent_used < warning | Approaching |
| warning ≤ percent_used < 100 | Nearly Exhausted |
| percent_used ≥ 100 | Exceeded |

The overall 'All Categories' budget uses every expense of the month; category
budgets use only their own category. A category budget can exceed while the
overall stays on track — the app shows each honestly.

## 8. Insight engine (`insights/engine.py`)

Eleven rule-based insights, each computed from the current selection and emitted
with `icon, title, detail, basis, tone`. Rules include: cash-flow position,
savings rate, biggest category, highest month, comparable-period change,
fastest-growing category (first-half vs second-half mean monthly spend, > 15%
rise, min ₹500 total), budget warnings, most-used payment method, average monthly
expense, largest single transaction, unusual transactions, recurring payments.

The engine **never**:
- calls a spending increase fraud,
- labels a transaction unauthorised,
- invents conclusions from empty data (it returns an informative "no
  transactions" insight instead).

## 9. Recommendation engine

`budget_recommendations()` derives suggestions from the user's own numbers (top-3
category concentration, over-budget categories with the exact overshoot,
recurring-payment annualisation, average-expense-anchored budget suggestion) and
always appends the disclaimer that these are informational, **not professional
financial advice**.

## 10. Chart honesty rules

- Bar axes start at zero; no truncated scales.
- Currency formatted with Indian grouping everywhere (₹9,23,377).
- Monthly axes are ordered chronologically, not alphabetically.
- Pie/donut charts group categories beyond the top 8 into "Other (combined)" so
  shares remain readable; percentages come from actual sums.
- A second y-axis is used only where units differ (transaction counts vs ₹).
- Empty data renders an explanatory empty-state message, never a blank chart.
