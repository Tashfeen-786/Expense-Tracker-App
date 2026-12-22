# Data Dictionary — Expense Tracker App

**Developed by Mohammad Tashfeen**

Reference for every field in the database tables, the CSV/Excel files and the
engineered features.

---

## 1. SQLite tables

### `users`

| Column | Type | Constraints | Meaning |
|---|---|---|---|
| id | INTEGER | PK AUTOINCREMENT | User identifier |
| username | TEXT | UNIQUE COLLATE NOCASE, NOT NULL | Sign-in name |
| display_name | TEXT | NOT NULL | Name shown in the UI (guest = "Mohammad Tashfeen") |
| password_hash | TEXT | NOT NULL | PBKDF2-HMAC-SHA256 hex digest (64 chars) — never plaintext |
| salt | TEXT | NOT NULL | Random 16-byte hex salt per user |
| is_guest | INTEGER | NOT NULL DEFAULT 0 | 1 for the shared demo account |
| created_at | TEXT | NOT NULL | ISO timestamp |

### `transactions`

| Column | Type | Constraints | Meaning |
|---|---|---|---|
| id | INTEGER | PK AUTOINCREMENT | Surrogate key (exposed to UI as `transaction_id`) |
| user_id | INTEGER | FK → users.id, ON DELETE CASCADE, NOT NULL | Owner; every query filters on it |
| date | TEXT | NOT NULL | ISO date `YYYY-MM-DD` (parsed from user input) |
| description | TEXT | NOT NULL | Trimmed, whitespace-collapsed text |
| category | TEXT | NOT NULL | Canonical category (validated) |
| amount | REAL | CHECK (amount > 0), NOT NULL | **Always positive** — see transaction_type |
| transaction_type | TEXT | CHECK IN ('Income','Expense'), NOT NULL | Financial direction |
| payment_method | TEXT | NOT NULL | Canonical payment method (validated) |
| notes | TEXT | DEFAULT '' | Optional free text |
| created_at / updated_at | TEXT | NOT NULL | ISO timestamps for auditing |

Indexes: `(user_id, date)`, `(user_id, transaction_type)`, `(user_id, category)`,
`(user_id, substr(date,1,7))` — the last supports fast per-month aggregation.

### `budgets`

| Column | Type | Constraints | Meaning |
|---|---|---|---|
| id | INTEGER | PK AUTOINCREMENT | Budget id |
| user_id | INTEGER | FK → users.id, CASCADE, NOT NULL | Owner |
| month | TEXT | NOT NULL | `YYYY-MM` |
| category | TEXT | NOT NULL | 'All Categories' or an expense category |
| amount | REAL | CHECK (amount > 0), NOT NULL | Monthly budget amount |
| created_at / updated_at | TEXT | NOT NULL | Timestamps |

Uniqueness: `(user_id, month, category)` — re-saving updates instead of duplicating.

### `settings`

| Column | Type | Constraints | Meaning |
|---|---|---|---|
| user_id + key | (INTEGER, TEXT) | PK | Per-user setting (e.g. `budget_threshold_approaching`) |
| value | TEXT | | Stored as string, parsed on read |
| updated_at | TEXT | | Timestamp |

---

## 2. Canonical categories and methods

- **Income categories:** Salary, Freelance, Business, Investments, Other Income
- **Expense categories:** Food, Transport, Rent, Bills, Shopping, Healthcare,
  Education, Entertainment, Travel, Groceries, Subscriptions, Personal Care, Other
- **Payment methods:** Cash, UPI, Debit Card, Credit Card, Bank Transfer, Other

Alias maps (in `preprocessing/cleaning.py`) normalize common spellings:
"food"/"dining out" → Food; "gpay"/"phonepe" → UPI; "neft"/"imps" → Bank
Transfer; "debit"/"dr" → Expense; etc. Unmappable values are **rejected with a
reason**, never guessed.

---

## 3. Dataset files

### `data/raw/sample_transactions_raw.csv` (668 rows — synthetic, seed 42)

| Column | Type | Meaning |
|---|---|---|
| transaction_id | TEXT | TXN00001… (regenerated per run) |
| date | TEXT | `YYYY-MM-DD`; contains invalid dates in dirty rows |
| description | TEXT | Human-readable description |
| category | TEXT | Contains unknown values in dirty rows |
| amount | FLOAT/TEXT | Contains NaN, ≤ 0, and "₹1,234.00"-style strings in dirty rows |
| transaction_type | TEXT | Contains 'Expnse' typo in a dirty row |
| payment_method | TEXT | Contains 'gpay' variant in a dirty row |
| notes | TEXT | Occasional notes |

### `data/processed/sample_transactions_clean.csv` (655 rows — pipeline output)

All canonical columns above **plus engineered features**:

| Feature | Type | Meaning |
|---|---|---|
| year | int | Calendar year |
| month | int | 1–12 |
| month_name | str | Jan…Dec |
| year_month | str | `YYYY-MM` — the join key for monthly analytics and budgets |
| weekday | str | Monday…Sunday |
| day_of_month | int | 1–31 |
| is_income / is_expense | int | 0/1 flags |
| signed_amount | float | +amount for income, −amount for expense (net-flow charts) |

### `data/sample/`

- `sample_transactions_import.csv` / `.xlsx` — 200-row import-ready files
- `import_template.csv` — 3-row template users can download from the app

### Accepted import columns (aliases auto-mapped)

| Canonical | Recognised aliases (examples) |
|---|---|
| date | date, txn date, transaction date, payment date, day |
| description | description, details, particulars, narration, memo, item |
| category | category, expense category, group, head |
| amount | amount, value, amt, price, total, amount (inr) |
| transaction_type | type, txn type, debit/credit, dr/cr, direction |
| payment_method | payment method, mode, payment mode, paid via |
| notes | notes, note, comments, extra |

---

## 4. Derived report columns

| Field | Formula | Where |
|---|---|---|
| income / expense (per month) | Σ amount filtered by type | monthly_summary |
| net_cash_flow | income − expense | monthly_summary |
| savings_rate | net_cash_flow ÷ income × 100 (None when income = 0) | monthly_summary |
| income_change_pct / expense_change_pct | MoM % change of totals | month_over_month_change |
| share_pct | category total ÷ type total × 100 | category_summary |
| percent_used | spent ÷ budget × 100 (None with no data) | budget_status |
| status | No Data / On Track / Approaching / Nearly Exhausted / Exceeded | budget_status |
| months_seen / median_amount | recurring heuristic outputs | detect_recurring_payments |
| category_avg | category mean for unusual-transaction context | unusual_expenses |
