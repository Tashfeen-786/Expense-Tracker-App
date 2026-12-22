"""
Tests 1, 19, 20: database initialisation, persistence and user isolation.
"""

import sqlite3

import pytest

from src.database.connection import db_connection, init_db, reset_db
from src.database.user_repository import (
    authenticate,
    create_user,
    get_or_create_guest,
    get_user_by_username,
)


class TestDatabaseInitialization:
    def test_init_creates_tables(self, temp_db):
        with db_connection(temp_db) as conn:
            tables = {
                row["name"] for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
        assert {"users", "transactions", "budgets", "settings"} <= tables

    def test_init_is_idempotent(self, temp_db):
        init_db(temp_db)
        init_db(temp_db)  # must not raise or duplicate anything
        with db_connection(temp_db) as conn:
            count = conn.execute(
                "SELECT COUNT(*) AS n FROM sqlite_master WHERE type='table'"
                " AND name='transactions'"
            ).fetchone()
        assert count["n"] == 1

    def test_constraints_reject_negative_amount(self, temp_db):
        with db_connection(temp_db) as conn:
            conn.execute(
                """INSERT INTO users (username, display_name, password_hash,
                                      salt, is_guest, created_at)
                   VALUES ('u1', 'U One', 'h', 's', 0, '2025-01-01')"""
            )
        with pytest.raises(sqlite3.IntegrityError):
            with db_connection(temp_db) as conn:
                conn.execute(
                    """INSERT INTO transactions
                       (user_id, date, description, category, amount,
                        transaction_type, payment_method, notes,
                        created_at, updated_at)
                       VALUES (1, '2025-01-01', 'x', 'Food', -5,
                               'Expense', 'Cash', '', '2025-01-01', '2025-01-01')"""
                )

    def test_constraints_reject_invalid_type(self, temp_db):
        with pytest.raises(sqlite3.IntegrityError):
            with db_connection(temp_db) as conn:
                conn.execute(
                    """INSERT INTO transactions
                       (user_id, date, description, category, amount,
                        transaction_type, payment_method, notes,
                        created_at, updated_at)
                       VALUES (1, '2025-01-01', 'x', 'Food', 10,
                               'Transfer', 'Cash', '', '2025-01-01', '2025-01-01')"""
                )


class TestAuthentication:
    def test_passwords_are_hashed_never_plaintext(self, temp_db):
        create_user("alice", "Alice", "mypassword", temp_db)
        with db_connection(temp_db) as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE username='alice'"
            ).fetchone()
        assert row["password_hash"] != "mypassword"
        assert row["salt"] not in ("", None)
        assert len(row["password_hash"]) == 64  # sha256 hex digest

    def test_authentication_success_and_failure(self, temp_db):
        create_user("bob", "Bob", "hunter22", temp_db)
        assert authenticate("bob", "hunter22", temp_db) is not None
        assert authenticate("bob", "wrongpass", temp_db) is None
        assert authenticate("nobody", "hunter22", temp_db) is None

    def test_duplicate_username_rejected(self, temp_db):
        create_user("carol", "Carol", "abc123", temp_db)
        with pytest.raises(ValueError):
            create_user("carol", "Carol 2", "xyz123", temp_db)

    def test_short_password_rejected(self, temp_db):
        with pytest.raises(ValueError):
            create_user("dave", "Dave", "abc", temp_db)

    def test_guest_account_created_once(self, temp_db):
        guest1 = get_or_create_guest(temp_db)
        guest2 = get_or_create_guest(temp_db)
        assert guest1["id"] == guest2["id"]
        assert guest1["is_guest"] == 1
        assert guest1["display_name"] == "Mohammad Tashfeen"

    def test_reset_db_removes_file(self, tmp_path):
        db = tmp_path / "x.db"
        init_db(db)
        reset_db(db)
        assert not db.exists()


class TestPersistence:
    def test_transactions_survive_reconnection(self, user_id, manager, temp_db):
        tx_id = manager.add_transaction(
            user_id, date="2025-04-02", description="Persistence check",
            amount=123.45, category="Food", transaction_type="Expense",
            payment_method="UPI",
        )
        # A brand-new manager instance (fresh connection) must see it
        fresh = type(manager)(temp_db)
        row = fresh.get_transaction(user_id, tx_id)
        assert row is not None
        assert row["amount"] == 123.45
        assert row["description"] == "Persistence check"

    def test_update_persists(self, user_id, manager, temp_db):
        tx_id = manager.add_transaction(
            user_id, date="2025-04-02", description="Old description",
            amount=100, category="Food", transaction_type="Expense",
            payment_method="Cash",
        )
        manager.update_transaction(user_id, tx_id, amount=250,
                                   description="Updated description")
        fresh = type(manager)(temp_db)
        row = fresh.get_transaction(user_id, tx_id)
        assert row["amount"] == 250
        assert row["description"] == "Updated description"

    def test_user_isolation_between_accounts(self, temp_db):
        """Transactions of one user are never visible to another."""
        u1 = create_user("user1", "User One", "pass123", temp_db)
        u2 = create_user("user2", "User Two", "pass123", temp_db)
        from src.transactions.manager import TransactionManager

        manager = TransactionManager(temp_db)
        manager.add_transaction(
            u1, date="2025-05-01", description="Private for user1",
            amount=500, category="Shopping", transaction_type="Expense",
            payment_method="UPI",
        )
        df_u2 = manager.get_transactions_df(u2)
        df_u1 = manager.get_transactions_df(u1)
        assert len(df_u1) == 1
        assert len(df_u2) == 0

        # user2 cannot fetch or delete user1's transaction by id
        tx_id_u1 = int(df_u1.iloc[0]["transaction_id"])
        assert manager.get_transaction(u2, tx_id_u1) is None
        assert manager.delete_transaction(u2, tx_id_u1) is False
        with pytest.raises(Exception):
            manager.update_transaction(u2, tx_id_u1, description="hacked")
