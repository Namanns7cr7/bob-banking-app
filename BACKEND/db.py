"""
db.py — Database connection layer.

Single source of truth for all SQLite access. Every module that needs the
database imports get_db() from here; no module opens its own connection.
"""

import os
import sqlite3

from flask import g
from werkzeug.security import generate_password_hash

# Absolute path to bank.db, located in the same folder as this file.
DB_PATH = os.path.join(os.path.dirname(__file__), "bank.db")


def get_db():
    """
    Return the SQLite connection for the current request context.
    Opens a new connection the first time it is called within a request
    and reuses it for subsequent calls in the same request.
    Rows are returned as sqlite3.Row objects (accessible by column name).
    """
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        # Enforce foreign-key constraints and enable WAL for safer writes.
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(error=None):
    """
    Close the database connection at the end of each request.
    Registered with Flask's teardown_appcontext hook in app.py.
    """
    db = g.pop("db", None)
    if db is not None:
        db.close()


def query(sql, params=(), one=False, commit=False):
    """
    Execute a parameterised SQL statement and return the results.

    Args:
        sql     — SQL string with '?' placeholders.
        params  — Tuple of values to bind to the placeholders.
        one     — If True, return a single Row (or None); otherwise return a list.
        commit  — If True, commit the transaction after execution (for INSERT/UPDATE).

    Returns:
        A single sqlite3.Row, a list of sqlite3.Row objects, or None.
    """
    db = get_db()
    cursor = db.execute(sql, params)
    if commit:
        db.commit()
    if one:
        return cursor.fetchone()
    return cursor.fetchall()


def init_db():
    """
    Create tables (if absent) and insert seed customers on first run.
    Called once inside app.app_context() when the application starts.
    """
    db = get_db()

    # --- Create Customers table ---
    db.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            username      TEXT    NOT NULL UNIQUE,
            password_hash TEXT    NOT NULL,
            full_name     TEXT    NOT NULL,
            account_no    TEXT    NOT NULL UNIQUE,
            balance       REAL    NOT NULL DEFAULT 0.0
        )
    """)

    # --- Create Transactions table ---
    db.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            type        TEXT    NOT NULL CHECK(type IN ('deposit','withdrawal')),
            amount      REAL    NOT NULL,
            created_at  TEXT    NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (customer_id) REFERENCES customers(id)
        )
    """)

    db.commit()

    # --- Seed two demo accounts (idempotent — skipped if username exists) ---
    seeds = [
        ("alice",   "password123", "Alice Johnson",  "ACC-0001", 1500.00),
        ("bob",     "password456", "Bob Smith",      "ACC-0002",  750.00),
    ]
    for username, password, full_name, account_no, balance in seeds:
        existing = db.execute(
            "SELECT id FROM customers WHERE username = ?", (username,)
        ).fetchone()
        if not existing:
            db.execute(
                """INSERT INTO customers (username, password_hash, full_name, account_no, balance)
                   VALUES (?, ?, ?, ?, ?)""",
                (username, generate_password_hash(password), full_name, account_no, balance),
            )
    db.commit()
