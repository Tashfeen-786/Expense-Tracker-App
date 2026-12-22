"""
Local user accounts: sign-up, sign-in and guest access.

Security notes (implemented here, documented in DATABASE_DOCUMENTATION.md):
- Passwords are NEVER stored in plaintext. Each user gets a random 16-byte
  salt and a PBKDF2-HMAC-SHA256 hash (120,000 iterations).
- The hash comparison uses hmac.compare_digest to avoid timing attacks.
- Guest accounts are flagged with is_guest=1 and carry no password secret.
- This is a local educational application; it does not perform email
  verification or OAuth. Those are documented as optional future work.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
import sqlite3
from datetime import datetime

from src.database.connection import db_connection

PBKDF2_ITERATIONS = 120_000

# Username of the built-in guest/demo account
GUEST_USERNAME = "guest_demo"


def hash_password(password: str, salt_hex: str) -> str:
    """Return the PBKDF2-HMAC-SHA256 hash (hex) of a password."""
    salt = bytes.fromhex(salt_hex)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS
    )
    return digest.hex()


def _make_credentials(password: str) -> tuple[str, str]:
    """Generate (salt_hex, password_hash_hex) for a new password."""
    salt_hex = secrets.token_hex(16)
    return salt_hex, hash_password(password, salt_hex)


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def create_user(
    username: str,
    display_name: str,
    password: str,
    db_path=None,
    is_guest: bool = False,
) -> int:
    """Create a new user account and return its id.

    Raises ValueError when the username is taken or inputs are invalid.
    """
    username = username.strip()
    display_name = display_name.strip()
    if not username:
        raise ValueError("Username cannot be empty.")
    if not display_name:
        raise ValueError("Display name cannot be empty.")
    if not is_guest and len(password) < 6:
        raise ValueError("Password must be at least 6 characters long.")

    salt_hex, password_hash = (
        ("", "") if is_guest else _make_credentials(password)
    )
    try:
        with db_connection(db_path) as conn:
            cursor = conn.execute(
                """INSERT INTO users
                       (username, display_name, password_hash, salt,
                        is_guest, created_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (username, display_name, password_hash, salt_hex,
                 1 if is_guest else 0, _now()),
            )
            return int(cursor.lastrowid)
    except sqlite3.IntegrityError as exc:
        raise ValueError(f"Username '{username}' is already taken.") from exc


def authenticate(username: str, password: str, db_path=None):
    """Verify credentials. Returns the user row (dict) or None."""
    username = (username or "").strip()
    with db_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()
    if row is None or row["is_guest"]:
        # Do not reveal whether the username exists.
        return None
    expected = row["password_hash"]
    actual = hash_password(password, row["salt"])
    if hmac.compare_digest(expected, actual):
        return dict(row)
    return None


def get_user_by_username(username: str, db_path=None):
    """Fetch a user by username, or None when absent."""
    with db_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE username = ?", ((username or "").strip(),)
        ).fetchone()
    return dict(row) if row else None


def get_or_create_guest(db_path=None) -> dict:
    """Return the shared guest/demo account, creating it on first use."""
    user = get_user_by_username(GUEST_USERNAME, db_path)
    if user is None:
        create_user(
            username=GUEST_USERNAME,
            display_name="Mohammad Tashfeen",
            password="",
            db_path=db_path,
            is_guest=True,
        )
        user = get_user_by_username(GUEST_USERNAME, db_path)
    return user


def count_users(db_path=None) -> int:
    with db_connection(db_path) as conn:
        row = conn.execute("SELECT COUNT(*) AS n FROM users").fetchone()
    return int(row["n"])
