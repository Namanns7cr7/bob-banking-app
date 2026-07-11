"""
tests/test_app.py — Unit and integration tests for the banking application.

Run with:  python -m pytest tests/ -v
           (from the BACKEND/ folder with the venv active)

Test strategy:
  - Unit tests use an in-memory SQLite database so they are fast and isolated.
  - Integration tests use Flask's test client to exercise the full HTTP cycle.
  - The production bank.db file is never touched by any test.
"""

import os
import sys
import unittest

# Ensure the BACKEND package root is on sys.path when running from BACKEND/
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from werkzeug.security import generate_password_hash

# We must configure the app for testing BEFORE importing modules that call
# get_db() at import time, so we patch the DB_PATH early.
import db as db_module

# Point every test at an in-memory database so nothing touches bank.db.
_ORIGINAL_DB_PATH = db_module.DB_PATH
db_module.DB_PATH = ":memory:"

import app as flask_app_module
from app import app


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _setup_test_db(client):
    """
    Create tables and insert one known customer inside the app context.
    Called inside a pushed app context (via the test client).
    """
    from flask import g
    conn = db_module.get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            username      TEXT    NOT NULL UNIQUE,
            password_hash TEXT    NOT NULL,
            full_name     TEXT    NOT NULL,
            account_no    TEXT    NOT NULL UNIQUE,
            balance       REAL    NOT NULL DEFAULT 0.0
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            type        TEXT    NOT NULL,
            amount      REAL    NOT NULL,
            created_at  TEXT    NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (customer_id) REFERENCES customers(id)
        )
    """)
    conn.execute(
        """INSERT OR IGNORE INTO customers
           (username, password_hash, full_name, account_no, balance)
           VALUES (?, ?, ?, ?, ?)""",
        ("testuser", generate_password_hash("testpass"), "Test User", "ACC-TEST", 500.00),
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Base test case — spins up a fresh in-memory DB for every test method
# ---------------------------------------------------------------------------

class BaseTestCase(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        app.config["WTF_CSRF_ENABLED"] = False
        # Use a fixed secret key so session cookies work in tests
        app.secret_key = "test-secret-key"
        self.client = app.test_client()
        self.ctx = app.app_context()
        self.ctx.push()
        _setup_test_db(self.client)

    def tearDown(self):
        # Drop everything so each test starts clean
        from flask import g
        conn = g.pop("db", None)
        if conn:
            conn.execute("DROP TABLE IF EXISTS transactions")
            conn.execute("DROP TABLE IF EXISTS customers")
            conn.close()
        self.ctx.pop()

    def _login(self, username="testuser", password="testpass"):
        return self.client.post(
            "/login",
            data={"username": username, "password": password},
            follow_redirects=False,
        )


# ===========================================================================
# Unit Tests — auth module
# ===========================================================================

class TestAuthLoginService(BaseTestCase):
    """auth.login_user() in isolation."""

    def test_login_correct_credentials_returns_success(self):
        result = flask_app_module.auth.login_user("testuser", "testpass")
        self.assertTrue(result["success"])
        self.assertIsNotNone(result["customer_id"])
        self.assertEqual(result["customer_name"], "Test User")

    def test_login_wrong_password_returns_failure(self):
        result = flask_app_module.auth.login_user("testuser", "wrongpass")
        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "Invalid username or password.")

    def test_login_unknown_username_returns_failure(self):
        result = flask_app_module.auth.login_user("nobody", "testpass")
        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "Invalid username or password.")

    def test_login_empty_username_returns_failure(self):
        result = flask_app_module.auth.login_user("", "testpass")
        self.assertFalse(result["success"])

    def test_login_empty_password_returns_failure(self):
        result = flask_app_module.auth.login_user("testuser", "")
        self.assertFalse(result["success"])

    def test_login_username_too_long_returns_failure(self):
        result = flask_app_module.auth.login_user("a" * 51, "testpass")
        self.assertFalse(result["success"])


# ===========================================================================
# Unit Tests — account module
# ===========================================================================

class TestAccountService(BaseTestCase):
    """account.get_balance() and account.get_customer_info() in isolation."""

    def _get_customer_id(self):
        row = db_module.query(
            "SELECT id FROM customers WHERE username = ?", ("testuser",), one=True
        )
        return row["id"]

    def test_get_balance_returns_correct_float(self):
        cid = self._get_customer_id()
        balance = flask_app_module.account.get_balance(cid)
        self.assertAlmostEqual(balance, 500.00, places=2)

    def test_get_balance_unknown_customer_returns_zero(self):
        balance = flask_app_module.account.get_balance(99999)
        self.assertEqual(balance, 0.0)

    def test_get_customer_info_returns_dict(self):
        cid = self._get_customer_id()
        info = flask_app_module.account.get_customer_info(cid)
        self.assertIsNotNone(info)
        self.assertEqual(info["full_name"], "Test User")
        self.assertEqual(info["account_no"], "ACC-TEST")

    def test_get_customer_info_unknown_returns_none(self):
        info = flask_app_module.account.get_customer_info(99999)
        self.assertIsNone(info)


# ===========================================================================
# Unit Tests — transaction module
# ===========================================================================

class TestTransactionService(BaseTestCase):
    """transactions.deposit() and transactions.withdraw() in isolation."""

    def _get_customer_id(self):
        row = db_module.query(
            "SELECT id FROM customers WHERE username = ?", ("testuser",), one=True
        )
        return row["id"]

    # ── Deposit ──────────────────────────────────────────────────────────────

    def test_deposit_valid_amount_returns_success(self):
        cid = self._get_customer_id()
        result = flask_app_module.transactions.deposit(cid, "100.00")
        self.assertTrue(result["success"])

    def test_deposit_updates_balance_in_db(self):
        cid = self._get_customer_id()
        flask_app_module.transactions.deposit(cid, "200.00")
        new_balance = flask_app_module.account.get_balance(cid)
        self.assertAlmostEqual(new_balance, 700.00, places=2)

    def test_deposit_zero_returns_error(self):
        cid = self._get_customer_id()
        result = flask_app_module.transactions.deposit(cid, "0")
        self.assertFalse(result["success"])

    def test_deposit_negative_returns_error(self):
        cid = self._get_customer_id()
        result = flask_app_module.transactions.deposit(cid, "-50")
        self.assertFalse(result["success"])

    def test_deposit_non_numeric_returns_error(self):
        cid = self._get_customer_id()
        result = flask_app_module.transactions.deposit(cid, "abc")
        self.assertFalse(result["success"])

    def test_deposit_empty_returns_error(self):
        cid = self._get_customer_id()
        result = flask_app_module.transactions.deposit(cid, "")
        self.assertFalse(result["success"])

    # ── Withdraw ─────────────────────────────────────────────────────────────

    def test_withdraw_valid_amount_returns_success(self):
        cid = self._get_customer_id()
        result = flask_app_module.transactions.withdraw(cid, "100.00")
        self.assertTrue(result["success"])

    def test_withdraw_updates_balance_in_db(self):
        cid = self._get_customer_id()
        flask_app_module.transactions.withdraw(cid, "150.00")
        new_balance = flask_app_module.account.get_balance(cid)
        self.assertAlmostEqual(new_balance, 350.00, places=2)

    def test_withdraw_exact_balance_succeeds(self):
        cid = self._get_customer_id()
        result = flask_app_module.transactions.withdraw(cid, "500.00")
        self.assertTrue(result["success"])

    def test_withdraw_exceeding_balance_returns_insufficient_funds(self):
        cid = self._get_customer_id()
        result = flask_app_module.transactions.withdraw(cid, "999.00")
        self.assertFalse(result["success"])
        self.assertIn("Insufficient", result["message"])

    def test_withdraw_zero_returns_error(self):
        cid = self._get_customer_id()
        result = flask_app_module.transactions.withdraw(cid, "0")
        self.assertFalse(result["success"])

    def test_withdraw_negative_returns_error(self):
        cid = self._get_customer_id()
        result = flask_app_module.transactions.withdraw(cid, "-10")
        self.assertFalse(result["success"])

    def test_withdraw_non_numeric_returns_error(self):
        cid = self._get_customer_id()
        result = flask_app_module.transactions.withdraw(cid, "xyz")
        self.assertFalse(result["success"])

    # ── Transaction history ──────────────────────────────────────────────────

    def test_get_history_returns_list(self):
        cid = self._get_customer_id()
        flask_app_module.transactions.deposit(cid, "50")
        history = flask_app_module.transactions.get_history(cid)
        self.assertIsInstance(history, list)
        self.assertGreaterEqual(len(history), 1)

    def test_get_history_empty_for_fresh_account(self):
        # Create a second customer with no transactions
        db = db_module.get_db()
        db.execute(
            """INSERT INTO customers (username, password_hash, full_name, account_no, balance)
               VALUES (?, ?, ?, ?, ?)""",
            ("fresh", generate_password_hash("x"), "Fresh User", "ACC-FRESH", 100.00),
        )
        db.commit()
        row = db_module.query(
            "SELECT id FROM customers WHERE username = ?", ("fresh",), one=True
        )
        history = flask_app_module.transactions.get_history(row["id"])
        self.assertEqual(history, [])


# ===========================================================================
# Integration Tests — Flask HTTP routes via test client
# ===========================================================================

class TestLoginRoute(BaseTestCase):
    """POST /login and GET /login via the test client."""

    def test_get_login_returns_200(self):
        resp = self.client.get("/login")
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Customer Login", resp.data)

    def test_post_login_valid_redirects_to_dashboard(self):
        resp = self._login()
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/dashboard", resp.headers["Location"])

    def test_post_login_invalid_stays_on_login(self):
        resp = self.client.post(
            "/login",
            data={"username": "testuser", "password": "wrong"},
            follow_redirects=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Invalid username or password", resp.data)

    def test_already_logged_in_get_login_redirects_to_dashboard(self):
        self._login()
        resp = self.client.get("/login", follow_redirects=False)
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/dashboard", resp.headers["Location"])


class TestDashboardRoute(BaseTestCase):
    """GET /dashboard."""

    def test_dashboard_unauthenticated_redirects_to_login(self):
        resp = self.client.get("/dashboard", follow_redirects=False)
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/login", resp.headers["Location"])

    def test_dashboard_authenticated_returns_200(self):
        self._login()
        resp = self.client.get("/dashboard", follow_redirects=True)
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Available Balance", resp.data)

    def test_dashboard_shows_customer_name(self):
        self._login()
        resp = self.client.get("/dashboard", follow_redirects=True)
        self.assertIn(b"Test User", resp.data)


class TestDepositRoute(BaseTestCase):
    """POST /deposit."""

    def test_deposit_unauthenticated_redirects_to_login(self):
        resp = self.client.post("/deposit", data={"amount": "100"}, follow_redirects=False)
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/login", resp.headers["Location"])

    def test_deposit_valid_amount_redirects_to_dashboard(self):
        self._login()
        resp = self.client.post("/deposit", data={"amount": "100"}, follow_redirects=False)
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/dashboard", resp.headers["Location"])

    def test_deposit_updates_balance(self):
        self._login()
        self.client.post("/deposit", data={"amount": "250"}, follow_redirects=True)
        row = db_module.query(
            "SELECT balance FROM customers WHERE username = ?", ("testuser",), one=True
        )
        self.assertAlmostEqual(row["balance"], 750.00, places=2)

    def test_deposit_invalid_amount_shows_error(self):
        self._login()
        resp = self.client.post("/deposit", data={"amount": "-10"}, follow_redirects=True)
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"greater than zero", resp.data)

    def test_deposit_non_numeric_shows_error(self):
        self._login()
        resp = self.client.post("/deposit", data={"amount": "abc"}, follow_redirects=True)
        self.assertIn(b"valid number", resp.data)


class TestWithdrawRoute(BaseTestCase):
    """POST /withdraw."""

    def test_withdraw_unauthenticated_redirects_to_login(self):
        resp = self.client.post("/withdraw", data={"amount": "50"}, follow_redirects=False)
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/login", resp.headers["Location"])

    def test_withdraw_valid_amount_redirects_to_dashboard(self):
        self._login()
        resp = self.client.post("/withdraw", data={"amount": "100"}, follow_redirects=False)
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/dashboard", resp.headers["Location"])

    def test_withdraw_updates_balance(self):
        self._login()
        self.client.post("/withdraw", data={"amount": "100"}, follow_redirects=True)
        row = db_module.query(
            "SELECT balance FROM customers WHERE username = ?", ("testuser",), one=True
        )
        self.assertAlmostEqual(row["balance"], 400.00, places=2)

    def test_withdraw_insufficient_funds_shows_error(self):
        self._login()
        resp = self.client.post("/withdraw", data={"amount": "9999"}, follow_redirects=True)
        self.assertIn(b"Insufficient funds", resp.data)

    def test_withdraw_zero_shows_error(self):
        self._login()
        resp = self.client.post("/withdraw", data={"amount": "0"}, follow_redirects=True)
        self.assertIn(b"greater than zero", resp.data)


class TestLogoutRoute(BaseTestCase):
    """GET /logout."""

    def test_logout_clears_session_and_redirects(self):
        self._login()
        resp = self.client.get("/logout", follow_redirects=False)
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/login", resp.headers["Location"])

    def test_after_logout_dashboard_is_inaccessible(self):
        self._login()
        self.client.get("/logout")
        resp = self.client.get("/dashboard", follow_redirects=False)
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/login", resp.headers["Location"])


class TestErrorHandlers(BaseTestCase):
    """Custom 404 error page."""

    def test_404_returns_custom_error_page(self):
        resp = self.client.get("/this-does-not-exist")
        self.assertEqual(resp.status_code, 404)
        self.assertIn(b"Page not found", resp.data)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    unittest.main()
