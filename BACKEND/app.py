"""
app.py — Flask application entry point.

Responsibilities:
  - Create and configure the Flask app instance.
  - Register the database teardown hook.
  - Define all URL routes and wire them to service modules.
  - Register custom 404 / 500 error handlers.
  - Initialise the database on first run.
"""

import logging
import os

from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

import account
import auth
import transactions
from db import close_db, init_db

# ---------------------------------------------------------------------------
# Application factory
# ---------------------------------------------------------------------------

BASE_DIR = os.path.dirname(__file__)

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "..", "FRONTEND", "templates"),
    static_folder=os.path.join(BASE_DIR, "..", "FRONTEND", "static"),
)

# Secret key is required for signed session cookies.
# In production this MUST come from an environment variable.
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")

# Register database teardown so the connection is closed after every request.
app.teardown_appcontext(close_db)

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


@app.route("/")
def index():
    """Redirect root to login (or dashboard if already logged in)."""
    if session.get("customer_id"):
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


# ── Authentication ──────────────────────────────────────────────────────────

@app.route("/login", methods=["GET", "POST"])
def login():
    """
    GET  — Show the login form (redirect to dashboard if already logged in).
    POST — Validate credentials; on success start a session and redirect to
           dashboard; on failure flash an error and re-show the login form.
    """
    if request.method == "GET":
        if session.get("customer_id"):
            return redirect(url_for("dashboard"))
        return render_template("login.html")

    # POST path
    username = request.form.get("username", "")
    password = request.form.get("password", "")

    result = auth.login_user(username, password)
    if not result["success"]:
        flash(result["error"], "danger")
        return render_template("login.html")

    auth.create_session(result["customer_id"], result["customer_name"])
    return redirect(url_for("dashboard"))


@app.route("/logout")
def logout():
    """Clear the session and send the user back to the login page."""
    auth.logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))


# ── Dashboard ────────────────────────────────────────────────────────────────

@app.route("/dashboard")
@auth.login_required
def dashboard():
    """
    Protected — require a valid session.
    Fetch account info, balance, and transaction history; render the dashboard.
    """
    customer_id = session["customer_id"]

    customer_info = account.get_customer_info(customer_id)
    balance       = account.get_balance(customer_id)
    history       = transactions.get_history(customer_id, limit=10)

    return render_template(
        "dashboard.html",
        customer_name=session.get("customer_name", ""),
        account_no=customer_info["account_no"] if customer_info else "N/A",
        balance=balance,
        transactions=history,
    )


# ── Transactions ─────────────────────────────────────────────────────────────

@app.route("/deposit", methods=["POST"])
@auth.login_required
def deposit():
    """
    Protected POST — process a deposit.
    Validates and delegates to the transaction service, then redirects (PRG).
    """
    customer_id = session["customer_id"]
    raw_amount  = request.form.get("amount", "").strip()

    result = transactions.deposit(customer_id, raw_amount)
    flash(result["message"], "success" if result["success"] else "danger")
    return redirect(url_for("dashboard"))


@app.route("/withdraw", methods=["POST"])
@auth.login_required
def withdraw():
    """
    Protected POST — process a withdrawal.
    Validates and delegates to the transaction service, then redirects (PRG).
    """
    customer_id = session["customer_id"]
    raw_amount  = request.form.get("amount", "").strip()

    # --- Route-level validation checks ---
    if not raw_amount:
        flash("Amount is required", "danger")
        return redirect(url_for("dashboard"))

    try:
        amount_value = float(raw_amount)
    except ValueError:
        amount_value = None

    if amount_value is None or amount_value <= 0:
        flash("Amount must be greater than zero", "danger")
        return redirect(url_for("dashboard"))

    current_balance = account.get_balance(customer_id)
    if amount_value > current_balance:
        flash("Insufficient funds", "danger")
        return redirect(url_for("dashboard"))

    result = transactions.withdraw(customer_id, raw_amount)
    flash(result["message"], "success" if result["success"] else "danger")
    return redirect(url_for("dashboard"))


# ---------------------------------------------------------------------------
# Error handlers
# ---------------------------------------------------------------------------

@app.errorhandler(404)
def not_found(error):
    return render_template("error.html", code=404, message="Page not found."), 404


@app.errorhandler(500)
def server_error(error):
    logger.exception("Internal server error: %s", error)
    return render_template("error.html", code=500, message="Something went wrong. Please try again."), 500


# ---------------------------------------------------------------------------
# Startup — initialise database tables and seed data
# ---------------------------------------------------------------------------

with app.app_context():
    init_db()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    app.run(debug=True)
