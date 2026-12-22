"""
SQLite connection management and schema initialisation.

The database stores three kinds of records:
- users           : local accounts (PBKDF2 password hashes, never plaintext)
- transactions    : every income/expense record, isolated per user
- budgets         : monthly budgets, optionally per category
- settings        : per-user application settings (budget thresholds, ...)

All queries across the project use parameterised SQL (no string
interpolation) to prevent SQL injection.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path

from src.config import DB_DIR, DB_PATH

SCHEMA = """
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
    transaction_type TEXT    NOT NULL CHECK (transaction_type IN ('Income', 'Expense')),
    payment_method   TEXT    NOT NULL,
    notes            TEXT    DEFAULT '',
    created_at       TEXT    NOT NULL,
    updated_at       TEXT    NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_tx_user_date
    ON transactions (user_id, date);
CREATE INDEX IF NOT EXISTS idx_tx_user_type
    ON transactions (user_id, transaction_type);
CREATE INDEX IF NOT EXISTS idx_tx_user_category
    ON transactions (user_id, category);
CREATE INDEX IF NOT EXISTS idx_tx_user_month
    ON transactions (user_id, substr(date, 1, 7));

CREATE TABLE IF NOT EXISTS budgets (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL,
    month      TEXT    NOT NULL,          -- 'YYYY-MM'
    category   TEXT    NOT NULL,          -- 'All Categories' or an expense category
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
"""


def resolve_db_path(db_path: str | Path | None = None) -> Path:
    """Return the database path to use (default from config)."""
    if db_path is None:
        path = DB_PATH
    else:
        path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def get_connection(db_path: str | Path | None = None) -> sqlite3.Connection:
    """Open a SQLite connection with sensible defaults.

    - Row factory so queries behave like dictionaries.
    - Foreign keys enforced.
    """
    conn = sqlite3.connect(str(resolve_db_path(db_path)))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def db_connection(db_path: str | Path | None = None):
    """Context manager: opens a connection, commits on success."""
    conn = get_connection(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: str | Path | None = None) -> None:
    """Create all tables and indexes if they do not already exist.

    Safe to call repeatedly: uses IF NOT EXISTS everywhere.
    """
    with db_connection(db_path) as conn:
        conn.executescript(SCHEMA)


def reset_db(db_path: str | Path | None = None) -> None:
    """Delete the database file entirely (used by tests / regeneration)."""
    path = resolve_db_path(db_path)
    if path.exists():
        path.unlink()
