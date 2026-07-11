"""
auth.py — Authentication service.

Handles credential verification, session creation/destruction, and the
login_required decorator used to protect every route that needs a session.
"""

from functools import wraps

from flask import redirect, session, url_for
from werkzeug.security import check_password_hash

from db import query


def login_user(username: str, password: str) -> dict:
    """
    Validate credentials against the database.

    Returns a dict with:
        success (bool)   — True if credentials are valid.
        customer_id (int | None)
        customer_name (str | None)
        error (str | None) — Human-readable error message on failure.

    Security: always returns the same generic error regardless of whether
    the username or the password was wrong (prevents username enumeration).
    """
    # --- Input length guard ---
    if not username or len(username) > 50:
        return {"success": False, "error": "Invalid username or password."}
    if not password or len(password) > 128:
        return {"success": False, "error": "Invalid username or password."}

    username = username.strip()

    row = query(
        "SELECT id, password_hash, full_name FROM customers WHERE username = ?",
        (username,),
        one=True,
    )

    # Deliberate: same message whether username missing or password wrong.
    if row is None or not check_password_hash(row["password_hash"], password):
        return {"success": False, "error": "Invalid username or password."}

    return {
        "success": True,
        "customer_id": row["id"],
        "customer_name": row["full_name"],
        "error": None,
    }


def create_session(customer_id: int, customer_name: str) -> None:
    """Write customer identity into the Flask session cookie."""
    session.clear()                          # invalidate any previous session
    session["customer_id"]   = customer_id
    session["customer_name"] = customer_name


def logout_user() -> None:
    """Destroy the current session."""
    session.clear()


def login_required(f):
    """
    Decorator that protects a route from unauthenticated access.

    Usage:
        @app.route('/dashboard')
        @login_required
        def dashboard():
            ...
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get("customer_id") is None:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated
