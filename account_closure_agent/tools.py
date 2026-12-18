"""Function tools for the account closure agent.

- type hints on every parameter (ADK turns them into the tool's JSON schema)
- a docstring the model reads to decide when and how to call the tool
- a descriptive dict as the return value, never a bare string
"""

import re
import sqlite3
import uuid
from pathlib import Path

DB_PATH = Path(__file__).parent / "account_ops.db"

# Business rule: which fields each request category must contain.
MANDATORY_FIELDS = {"account_closure": ["customer_id"]}

# Business rule: only sold-to accounts may be closed through this flow.
ALLOWED_ROLES = ["sold_to"]

# Customer IDs in the CRM are always 10 digits.
ID_LENGTH = 10

HTTP_STATUS = {"VALIDATION_SUCCESS": 200, "VALIDATION_FAIL": 400, "HUMAN_REVIEW": 202}


def _connect() -> sqlite3.Connection:
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"{DB_PATH} not found. Run: python account_closure_agent/setup_database.py"
        )
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def normalize_customer_id(raw_id: str) -> dict:
    """Cleans a customer ID taken from an email into the CRM's standard 10-digit format.

    Call this FIRST on any customer ID, before validate_request. Never clean an
    ID yourself. Always use the normalized_id this tool returns.

    Args:
        raw_id: The ID exactly as the requester wrote it, e.g. "0001000000001",
            "1000-000-001" or "acct #1000000001".

    Returns:
        {"status": "success", "normalized_id": "1000000001", "changed": True/False}
        or {"status": "validation_fail", "reason": ...} if it can't be a valid ID.
    """
    digits = re.sub(r"\D", "", raw_id or "")  # keep only the digits
    if not digits:
        return {
            "status": "validation_fail",
            "raw_id": raw_id,
            "reason": f"No customer ID could be found in '{raw_id}'.",
        }
    stripped = digits.lstrip("0") or "0"
    if len(stripped) > ID_LENGTH:
        return {
            "status": "validation_fail",
            "raw_id": raw_id,
            "reason": f"'{raw_id}' is longer than a {ID_LENGTH}-digit customer ID.",
        }
    normalized = stripped.zfill(ID_LENGTH)  # pad back to 10 digits
    return {
        "status": "success",
        "raw_id": raw_id,
        "normalized_id": normalized,
        "changed": normalized != raw_id,
    }


def validate_request(category: str, customer_id: str = "") -> dict:
    """Checks that a request has every mandatory field for its category.

    Call this after normalize_customer_id, before any account lookup.

    Args:
        category: The request category, e.g. "account_closure".
        customer_id: The normalized customer ID. Pass "" if none was found.

    Returns:
        {"status": "success", ...} when all mandatory fields are present, or
        {"status": "validation_fail", "missing_fields": [...], "reason": ...}.
    """
    required = MANDATORY_FIELDS.get(category)
    if required is None:
        return {
            "status": "validation_fail",
            "missing_fields": [],
            "reason": f"Unsupported category '{category}'. Supported: {list(MANDATORY_FIELDS)}.",
        }
    provided = {"customer_id": customer_id.strip()}
    missing = [field for field in required if not provided.get(field)]
    if missing:
        return {
            "status": "validation_fail",
            "missing_fields": missing,
            "reason": f"Mandatory field(s) missing: {', '.join(missing)}.",
        }
    return {"status": "success", "category": category, "customer_id": provided["customer_id"]}


def check_account_exists(customer_id: str) -> dict:
    """Looks up a customer account in the CRM system and checks whether it is active.

    Call this after validate_request succeeds. It does NOT check the account's role;
    use authorize_customer for that.

    Args:
        customer_id: The normalized customer ID.

    Returns:
        {"status": "success", "is_active": True, "account_role": ...} when the account
        exists and is active, otherwise {"status": "validation_fail", "reason": ...}.
    """
    with _connect() as conn:
        row = conn.execute(
            "SELECT account_role, status FROM crm_accounts WHERE customer_id = ? LIMIT 1",
            (customer_id,),
        ).fetchone()

    if row is None:
        return {
            "status": "validation_fail",
            "customer_id": customer_id,
            "reason": f"customer id {customer_id} is not present in the CRM system",
        }
    if row["status"] != "active":
        return {
            "status": "validation_fail",
            "customer_id": customer_id,
            "is_active": False,
            "reason": f"customer {customer_id} is already closed",
        }
    return {
        "status": "success",
        "customer_id": customer_id,
        "is_active": True,
        "account_role": row["account_role"],
    }


def authorize_customer(customer_id: str) -> dict:
    """Checks that the account has a role that is allowed to be closed (sold-to).

    Call this only after check_account_exists succeeds. It reads the role from the
    database itself, so pass only the customer_id.

    Args:
        customer_id: The normalized customer ID.

    Returns:
        {"status": "success", "authorized": True, ...} or
        {"status": "validation_fail", "authorized": False, "reason": ...}.
    """
    with _connect() as conn:
        row = conn.execute(
            "SELECT account_role FROM crm_accounts WHERE customer_id = ?",
            (customer_id,),
        ).fetchone()

    role = row["account_role"] if row else None
    if role in ALLOWED_ROLES:
        return {
            "status": "success",
            "authorized": True,
            "account_role": role,
            "reason": f"The customer id {customer_id} has the necessary role "
            "to proceed with closure.",
        }
    return {
        "status": "validation_fail",
        "authorized": False,
        "account_role": role,
        "reason": f"customer {customer_id} does not have a valid role "
        f"(role {role!r}, allowed {ALLOWED_ROLES})",
    }


def record_decision(customer_id: str, outcome: str, reason: str) -> dict:
    """Records the final decision for a closure request. Always call this last, exactly once,
    including when an earlier step failed.

    Args:
        customer_id: The normalized customer ID ("" if none was found).
        outcome: One of "VALIDATION_SUCCESS", "VALIDATION_FAIL" or "HUMAN_REVIEW".
        reason: One clear sentence explaining the outcome, based on the tool results.

    Returns:
        The recorded decision, with a generated reference_id and HTTP status.
    """
    if outcome not in HTTP_STATUS:
        return {
            "status": "error",
            "reason": f"Invalid outcome '{outcome}'. Use one of {list(HTTP_STATUS)}.",
        }
    reference_id = f"REF-{uuid.uuid4().hex[:8].upper()}"  # generated by code, not the LLM
    with _connect() as conn:
        conn.execute(
            "INSERT INTO closure_decisions (reference_id, customer_id, outcome, http_status, reason) "
            "VALUES (?, ?, ?, ?, ?)",
            (reference_id, customer_id, outcome, HTTP_STATUS[outcome], reason),
        )
    return {
        "status": "recorded",
        "reference_id": reference_id,
        "customer_id": customer_id,
        "outcome": outcome,
        "http_status": HTTP_STATUS[outcome],
        "reason": reason,
    }