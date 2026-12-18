import sqlite3

from datetime import datetime, timezone
from pathlib import Path


# Create the database alongside this script.
# All IDs, names and values are made up (no real customer data).
DB_PATH = Path(__file__).resolve().parent / "account_ops.db"


def setup_database():
    # Prevent accidental overwriting of existing data.
    if DB_PATH.exists():
        raise SystemExit(
            f"Database already exists: {DB_PATH}\n"
            "No changes were made. Delete account_ops.db to start fresh."
        )

    now = datetime.now(timezone.utc).isoformat()

    connection = sqlite3.connect(DB_PATH)

    try:
        with connection:
            connection.execute("PRAGMA foreign_keys = ON")

            # ----------------------------------
            # 1. Create the three tables
            # ----------------------------------

            connection.executescript("""
                -- Who the customer is (used later for "company name instead of ID").
                CREATE TABLE customers (
                    customer_id TEXT PRIMARY KEY
                        CHECK (length(customer_id) = 10),
                    customer_name TEXT NOT NULL,
                    country TEXT NOT NULL
                        CHECK (country IN ('US', 'CA'))
                );

                -- Customer accounts in the CRM system.
                CREATE TABLE crm_accounts (
                    customer_id TEXT PRIMARY KEY
                        REFERENCES customers(customer_id),

                    -- What the account is used for.
                    account_role TEXT NOT NULL
                        CHECK (account_role IN ('sold_to', 'ship_to', 'bill_to')),

                    status TEXT NOT NULL
                        CHECK (status IN ('active', 'closed')),

                    updated_at TEXT NOT NULL
                );

                -- Every decision the agent makes, with a generated reference.
                CREATE TABLE closure_decisions (
                    reference_id TEXT PRIMARY KEY,
                    customer_id TEXT,

                    outcome TEXT NOT NULL
                        CHECK (
                            outcome IN (
                                'VALIDATION_SUCCESS',
                                'VALIDATION_FAIL',
                                'HUMAN_REVIEW'
                            )
                        ),

                    http_status INTEGER NOT NULL
                        CHECK (http_status IN (200, 400, 202)),

                    reason TEXT NOT NULL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                );
            """)

            # ----------------------------------
            # 2. Insert 5 customers
            # ----------------------------------

            customers = [
                ("1000000001", "Acme Foods", "US"),
                ("1000000002", "Acme Foods", "US"),  # same name, 2nd account
                ("1000000003", "Blue River Hotels", "US"),
                ("1000000004", "Northwind Dairy", "CA"),
                ("1000000005", "Sunrise Clinic", "US"),
            ]

            connection.executemany(
                """
                INSERT INTO customers (customer_id, customer_name, country)
                VALUES (?, ?, ?)
                """,
                customers,
            )

            # ----------------------------------
            # 3. Insert 5 CRM accounts
            # One row per scenario. 1000000009 is deliberately
            # NOT inserted, so it tests "account not found".
            # ----------------------------------

            crm_accounts = [
                # Active sold-to: VALIDATION_SUCCESS (200).
                ("1000000001", "sold_to", "active", now),

                # Active but ship-to: invalid role (400).
                ("1000000002", "ship_to", "active", now),

                # Sold-to, already closed (400).
                ("1000000003", "sold_to", "closed", now),

                # Second active sold-to: for the "several IDs in one email" challenge.
                ("1000000004", "sold_to", "active", now),

                # Active but bill-to: invalid role (400).
                ("1000000005", "bill_to", "active", now),
            ]

            connection.executemany(
                """
                INSERT INTO crm_accounts (customer_id, account_role, status, updated_at)
                VALUES (?, ?, ?, ?)
                """,
                crm_accounts,
            )

        print(f"Database created: {DB_PATH}")

        for table in ("customers", "crm_accounts", "closure_decisions"):
            count = connection.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]
            print(f"{table}: {count}")

    finally:
        connection.close()


if __name__ == "__main__":
    setup_database()