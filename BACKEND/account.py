"""
account.py — Account read-only service.

Pure data-lookup functions; no Flask imports, no session access, no writes.
Each function accepts a customer_id and returns plain Python data.
"""

from db import query


def get_balance(customer_id: int) -> float:
    """
    Return the current balance for the given customer.

    Returns:
        float — The account balance, or 0.0 if the customer is not found.
    """
    row = query(
        "SELECT balance FROM customers WHERE id = ?",
        (customer_id,),
        one=True,
    )
    return float(row["balance"]) if row else 0.0


def get_customer_info(customer_id: int) -> dict | None:
    """
    Return non-sensitive profile data for the given customer.

    Returns:
        dict with keys: full_name, account_no — or None if not found.
    """
    row = query(
        "SELECT full_name, account_no FROM customers WHERE id = ?",
        (customer_id,),
        one=True,
    )
    if row is None:
        return None
    return {"full_name": row["full_name"], "account_no": row["account_no"]}
