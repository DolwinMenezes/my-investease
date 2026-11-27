"""
Data-quality tests on the CLEAN database.

These are the checks a data team runs after every load. If any fail, the
dashboards and model can't be trusted until the problem is fixed.
"""

import pandas as pd
import pytest

VALID_STATES = {"NSW", "VIC", "QLD", "WA", "SA", "TAS", "ACT", "NT"}
VALID_PRODUCTS = {"ETF", "Shares", "Managed Funds", "Crypto"}
SNAPSHOT = "2026-06-30"


def query(conn, sql):
    return pd.read_sql_query(sql, conn)


# --- Primary keys: unique and never NULL ---
@pytest.mark.parametrize(
    "table,key",
    [("customers", "customer_id"), ("transactions", "txn_id"), ("app_sessions", "session_id"), ("support_tickets", "ticket_id")],
)
def test_primary_key_unique_and_not_null(conn, table, key):
    r = query(conn, f"SELECT COUNT(*) AS n, COUNT(DISTINCT {key}) AS n_distinct, SUM({key} IS NULL) AS nulls FROM {table}").iloc[0]
    assert r["nulls"] == 0
    assert r["n"] == r["n_distinct"], f"{table}.{key} has duplicates"


# --- Foreign keys: every row points to a real customer ---
@pytest.mark.parametrize("table", ["transactions", "app_sessions", "support_tickets"])
def test_no_orphan_rows(conn, table):
    orphans = query(conn, f"SELECT COUNT(*) AS n FROM {table} t LEFT JOIN customers c USING (customer_id) WHERE c.customer_id IS NULL")
    assert orphans.loc[0, "n"] == 0


# --- Allowed values ---
def test_states_are_valid(conn):
    assert set(query(conn, "SELECT DISTINCT state FROM customers")["state"]) <= VALID_STATES


def test_products_are_valid(conn):
    assert set(query(conn, "SELECT DISTINCT product FROM transactions")["product"]) <= VALID_PRODUCTS


def test_txn_type_and_status_are_valid(conn):
    df = query(conn, "SELECT DISTINCT txn_type, status FROM transactions")
    assert set(df["txn_type"]) <= {"BUY", "SELL", "DEPOSIT", "WITHDRAWAL"}
    assert set(df["status"]) <= {"SUCCESS", "FAILED"}


# --- Ranges ---
def test_ages_in_range(conn):
    assert query(conn, "SELECT COUNT(*) AS n FROM customers WHERE age < 18 OR age > 100 OR age IS NULL").loc[0, "n"] == 0


def test_amounts_positive(conn):
    assert query(conn, "SELECT COUNT(*) AS n FROM transactions WHERE amount_aud <= 0").loc[0, "n"] == 0


def test_fees_never_exceed_amount(conn):
    assert query(conn, "SELECT COUNT(*) AS n FROM transactions WHERE fee_aud < 0 OR fee_aud > amount_aud").loc[0, "n"] == 0


def test_failed_transactions_charge_no_fee(conn):
    assert query(conn, "SELECT COUNT(*) AS n FROM transactions WHERE status = 'FAILED' AND fee_aud > 0").loc[0, "n"] == 0


def test_satisfaction_score_1_to_5_or_missing(conn):
    n = query(conn, "SELECT COUNT(*) AS n FROM support_tickets WHERE satisfaction_score NOT BETWEEN 1 AND 5").loc[0, "n"]
    assert n == 0


# --- Dates: nothing in the future, nothing before signup ---
@pytest.mark.parametrize("table,col", [("transactions", "txn_date"), ("app_sessions", "session_date"), ("support_tickets", "created_date")])
def test_no_future_dates(conn, table, col):
    assert query(conn, f"SELECT COUNT(*) AS n FROM {table} WHERE {col} > '{SNAPSHOT}'").loc[0, "n"] == 0


@pytest.mark.parametrize("table,col", [("transactions", "txn_date"), ("app_sessions", "session_date")])
def test_no_activity_before_signup(conn, table, col):
    sql = f"SELECT COUNT(*) AS n FROM {table} t JOIN customers c USING (customer_id) WHERE t.{col} < c.signup_date"
    assert query(conn, sql).loc[0, "n"] == 0


# --- Volume: catches a load that silently dropped most rows ---
def test_reasonable_row_counts(conn):
    counts = {t: query(conn, f"SELECT COUNT(*) AS n FROM {t}").loc[0, "n"] for t in ["customers", "transactions", "app_sessions"]}
    assert counts["customers"] >= 1000
    assert counts["transactions"] >= 10 * counts["customers"]
    assert counts["app_sessions"] >= counts["transactions"]
