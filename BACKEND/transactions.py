"""
transactions.py — Transaction service.

Handles deposit, withdrawal, and history retrieval.

Both deposit() and withdraw() perform two database writes atomically:
  1. UPDATE the customer's balance.
  2. INSERT a record into the transactions table.
If either write fails, the whole operation is rolled back.
"""

from db import get_db, query

MAX_AMOUNT = 1_000_000.00  # Business ceiling per transaction


def _validate_amount(raw_amount) -> tuple[float | None, str | None]:
    """
    Parse and validate a transaction amount.

    Returns (amount_float, None) on success or (None, error_message) on failure.
    """
    if raw_amount is None or str(raw_amount).strip() == "":
        return None, "Amount is required."

    try:
        amount = round(float(raw_amount), 2)
    except (ValueError, TypeError):
        return None, "Amount must be a valid number."

    if amount <= 0:
        return None, "Amount must be greater than zero."

    if amount > MAX_AMOUNT:
        return None, f"Amount cannot exceed £{MAX_AMOUNT:,.2f}."

    return amount, None


def deposit(customer_id: int, raw_amount) -> dict:
    """
    Deposit funds into the customer's account.

    Returns:
        dict with success (bool), message (str).
    """
    amount, error = _validate_amount(raw_amount)
    if error:
        return {"success": False, "message": error}

    db = get_db()
    try:
        db.execute("BEGIN")
        db.execute(
            "UPDATE customers SET balance = balance + ? WHERE id = ?",
            (amount, customer_id),
        )
        db.execute(
            """INSERT INTO transactions (customer_id, type, amount)
               VALUES (?, 'deposit', ?)""",
            (customer_id, amount),
        )
        db.commit()
    except Exception:
        db.rollback()
        return {"success": False, "message": "Deposit failed due to a server error."}

    return {"success": True, "message": f"£{amount:,.2f} deposited successfully."}


def withdraw(customer_id: int, raw_amount) -> dict:
    """
    Withdraw funds from the customer's account.

    Returns:
        dict with success (bool), message (str).
    """
    amount, error = _validate_amount(raw_amount)
    if error:
        return {"success": False, "message": error}

    db = get_db()
    try:
        # Read the current balance inside the same connection before any write.
        row = db.execute(
            "SELECT balance FROM customers WHERE id = ?", (customer_id,)
        ).fetchone()
        if row is None:
            return {"success": False, "message": "Account not found."}

        current_balance = float(row["balance"])
        if amount > current_balance:
            return {"success": False, "message": "Insufficient funds."}

        db.execute("BEGIN")
        db.execute(
            "UPDATE customers SET balance = balance - ? WHERE id = ?",
            (amount, customer_id),
        )
        db.execute(
            """INSERT INTO transactions (customer_id, type, amount)
               VALUES (?, 'withdrawal', ?)""",
            (customer_id, amount),
        )
        db.commit()
    except Exception:
        db.rollback()
        return {"success": False, "message": "Withdrawal failed due to a server error."}

    return {"success": True, "message": f"£{amount:,.2f} withdrawn successfully."}


def get_history(customer_id: int, limit: int = 10) -> list:
    """
    Return the last `limit` transactions for the customer, newest first.

    Returns:
        List of dicts with keys: id, type, amount, created_at.
    """
    rows = query(
        """SELECT id, type, amount, created_at
           FROM transactions
           WHERE customer_id = ?
           ORDER BY id DESC
           LIMIT ?""",
        (customer_id, limit),
    )
    return [dict(r) for r in rows]
