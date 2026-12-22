# Database Documentation — Expense Tracker App

**Developed by Mohammad Tashfeen**

---

## 1. Overview

The application uses **SQLite** (file: `data/database/expense_tracker.db`) as the
single source of truth. SQLite was chosen because it is zero-configuration,
transactional, supports real constraints, and ships with Python — matching the
Option B stack decision (no server DB required).

The database is created by `src/database/connection.py::init_db()` which runs
`CREATE TABLE IF NOT EXISTS` for every table — safe to call on every app start.
It is called automatically from `app/main.py`.

## 2. Schema

```sql
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    display_name  TEXT    NOT NULL,
    password_hash TEXT    NOT NULL,
    salt          TEXT    NOT NULL,
    is_guest      INTEGER NOT NULL DEFAULT 0,
    created_at    TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS transactions (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id          INTEGER NOT NULL,
    date             TEXT    NOT NULL,
    description      TEXT    NOT NULL,
    category         TEXT    NOT NULL,
    amount           REAL    NOT NULL CHECK (amount > 0),
    transaction_type TEXT    NOT NULL CHECK (transaction_type IN ('Income','Expense')),
    payment_method   TEXT    NOT NULL,
    notes            TEXT    DEFAULT '',
    created_at       TEXT    NOT NULL,
    updated_at       TEXT    NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_tx_user_date ON transactions (user_id, date);
CREATE INDEX IF NOT EXISTS idx_tx_user_type ON transactions (user_id, transaction_type);
CREATE INDEX IF NOT EXISTS idx_tx_user_category ON transactions (user_id, category);
CREATE INDEX IF NOT EXISTS idx_tx_user_month ON transactions (user_id, substr(date,1,7));

CREATE TABLE IF NOT EXISTS budgets (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL,
    month      TEXT    NOT NULL,
    category   TEXT    NOT NULL,
    amount     REAL    NOT NULL CHECK (amount > 0),
    created_at TEXT    NOT NULL,
    updated_at TEXT    NOT NULL,
    UNIQUE (user_id, month, category),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS settings (
    user_id    INTEGER NOT NULL,
    key        TEXT    NOT NULL,
    value      TEXT,
    updated_at TEXT,
    PRIMARY KEY (user_id, key),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);
```

## 3. Access rules implemented in code

1. **Parameterised queries only** — every statement uses `?` placeholders
   (`sqlite3` binds values safely). No string interpolation of user input exists
   anywhere in the codebase, preventing SQL injection.
2. **Per-user isolation** — every read/write includes `WHERE user_id = ?` with the
   session user's id. Tests verify that user B cannot fetch, update or delete
   user A's transactions (see `tests/test_database.py::TestPersistence`).
3. **Connections** — `get_connection()` enables `PRAGMA foreign_keys = ON` and a
   row factory; `db_connection()` is a context manager that commits on success,
   rolls back on exception, and always closes.
4. **Constraints as the last guard** — even if application validation were
   bypassed, the database itself rejects negative/zero amounts and invalid types
   (tested in `tests/test_database.py::TestDatabaseInitialization`).

## 4. Database transactions & integrity

- Multi-step operations (e.g. importer commit loops) run inside the context
  manager so a failure mid-way rolls the batch back rather than storing partial,
  unvalidated data.
- Budget upserts rely on the UNIQUE constraint and are wrapped in the same
  commit/rollback pattern.
- `init_db()` is idempotent — verified by test `test_init_is_idempotent`.

## 5. Authentication & security model

| Aspect | Implementation |
|---|---|
| Password storage | PBKDF2-HMAC-SHA256, 120,000 iterations, per-user random 16-byte salt. Hash compared with `hmac.compare_digest` (timing-safe). Plaintext is never stored or logged. |
| Failed sign-in | Generic "Incorrect username or password" message — does not reveal whether the username exists. |
| Guest account | Single shared local demo account (`guest_demo`, display name "Mohammad Tashfeen", `is_guest = 1`, no password). Documented as shared per machine. |
| Email verification / Google OAuth | **Not implemented** — deliberately documented as optional future enhancements instead of fake buttons (per project honesty rules). |
| Data isolation | Enforced in SQL by `user_id` scoping + FK cascade deletes. |
| Upload safety | File type whitelist (.csv/.txt/.xlsx/.xls/.xlsm), read with pandas only, size capped by Streamlit config (50 MB), rows validated before any insert. |
| Export paths | Writes go to the app's own `outputs/exports/` directory using timestamped filenames; browser downloads stream bytes, never paths. |
| No banking data | The app never connects to banks, never asks for card numbers, CVVs, PINs, OTPs or banking passwords, and makes no bank-grade security claims. |

## 6. Lifecycle notes

- **Initialization** — `init_db()` on app start (and in tests with a temp path).
- **Seeding** — the guest account auto-imports the synthetic dataset on first use
  (`app/state.py::seed_sample_data`), also adding five December budgets.
- **Reset** — `reset_db()` deletes the file (used by tests). Users can clear their
  own transactions via the transaction manager (`delete_all_transactions`).
- **Git hygiene** — `data/database/*.db` is gitignored: no user data ever enters
  the repository. The repository contains only the synthetic CSVs.

## 7. Example queries used by the app

```sql
-- Filtered transaction listing (params bound via ?)
SELECT id AS transaction_id, date, description, category, amount,
       transaction_type, payment_method, notes, created_at, updated_at
FROM transactions
WHERE user_id = ?
  AND date >= ? AND date <= ?
  AND transaction_type = ?
ORDER BY date DESC, id DESC;

-- Budgets of one month
SELECT id, month, category, amount
FROM budgets
WHERE user_id = ? AND month = ?
ORDER BY category;

-- Upsert a per-user setting (threshold)
INSERT INTO settings (user_id, key, value, updated_at)
VALUES (?, ?, ?, ?)
ON CONFLICT(user_id, key)
DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at;
```
