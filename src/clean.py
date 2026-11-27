"""
Step 2 — Clean the raw data and load it into a SQL database.

Each clean_* function takes a raw DataFrame and returns a clean one. Keeping
them as small, separate functions means we can unit-test each one (see
tests/test_clean.py) — that is how real data teams avoid silent bugs.

We use SQLite because it is built into Python (no server to install). The SQL
you write against it is ~95% the same as MySQL / PostgreSQL / SQL Server.

Run:  python src/clean.py
"""

import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
DB_PATH = ROOT / "data" / "processed" / "investease.db"

VALID_STATES = {"NSW", "VIC", "QLD", "WA", "SA", "TAS", "ACT", "NT"}
STATE_ALIASES = {"NEW SOUTH WALES": "NSW", "VICTORIA": "VIC", "QUEENSLAND": "QLD"}
VALID_PRODUCTS = {"ETF", "Shares", "Managed Funds", "Crypto"}
MIN_AGE, MAX_AGE = 18, 100


def clean_customers(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df = df.drop_duplicates()  # exact duplicate rows
    df = df.drop_duplicates(subset="customer_id", keep="first")

    # Standardise state: trim spaces, upper-case, map full names to codes
    state = df["state"].str.strip().str.upper()
    df["state"] = state.replace(STATE_ALIASES)

    # Impossible ages become missing, then fill missing with the median age
    df["age"] = pd.to_numeric(df["age"], errors="coerce")
    df.loc[~df["age"].between(MIN_AGE, MAX_AGE), "age"] = np.nan
    df["age"] = df["age"].fillna(df["age"].median()).astype(int)

    df["signup_date"] = pd.to_datetime(df["signup_date"])
    return df.reset_index(drop=True)


def clean_transactions(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df = df.drop_duplicates(subset="txn_id", keep="first")

    # " etf" -> "ETF", " managed funds" -> "Managed Funds"
    lookup = {p.upper(): p for p in VALID_PRODUCTS}
    df["product"] = df["product"].str.strip().str.upper().map(lookup)

    # Negative amounts are a known upstream sign bug -> take absolute value
    df["amount_aud"] = df["amount_aud"].abs()

    df["txn_date"] = pd.to_datetime(df["txn_date"])
    return df.reset_index(drop=True)


def clean_sessions(df: pd.DataFrame) -> pd.DataFrame:
    df = df.drop_duplicates(subset="session_id").copy()
    df["session_date"] = pd.to_datetime(df["session_date"])
    return df.reset_index(drop=True)


def clean_tickets(df: pd.DataFrame) -> pd.DataFrame:
    # Missing satisfaction_score is kept as NULL on purpose: "customer did not
    # answer the survey" is real information, not an error to be filled in.
    df = df.drop_duplicates(subset="ticket_id").copy()
    df["created_date"] = pd.to_datetime(df["created_date"])
    return df.reset_index(drop=True)


def load_to_sqlite(tables: dict[str, pd.DataFrame], db_path: Path = DB_PATH) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        for name, df in tables.items():
            out = df.copy()
            # Store dates as 'YYYY-MM-DD' text, the standard format for SQLite date functions
            for col in out.select_dtypes(include="datetime").columns:
                out[col] = out[col].dt.strftime("%Y-%m-%d")
            out.to_sql(name, conn, if_exists="replace", index=False)

        # Indexes make joins and filters on these columns much faster
        conn.executescript(
            """
            CREATE INDEX IF NOT EXISTS ix_txn_customer ON transactions(customer_id);
            CREATE INDEX IF NOT EXISTS ix_txn_date ON transactions(txn_date);
            CREATE INDEX IF NOT EXISTS ix_sess_customer ON app_sessions(customer_id);
            CREATE INDEX IF NOT EXISTS ix_sess_date ON app_sessions(session_date);
            CREATE INDEX IF NOT EXISTS ix_tix_customer ON support_tickets(customer_id);
            """
        )


def main():
    raw = {
        "customers": pd.read_csv(RAW_DIR / "customers.csv"),
        "transactions": pd.read_csv(RAW_DIR / "transactions.csv"),
        "app_sessions": pd.read_csv(RAW_DIR / "app_sessions.csv"),
        "support_tickets": pd.read_csv(RAW_DIR / "support_tickets.csv"),
    }
    clean = {
        "customers": clean_customers(raw["customers"]),
        "transactions": clean_transactions(raw["transactions"]),
        "app_sessions": clean_sessions(raw["app_sessions"]),
        "support_tickets": clean_tickets(raw["support_tickets"]),
    }
    for name in raw:
        print(f"{name:<16} raw {len(raw[name]):>8,}  ->  clean {len(clean[name]):>8,}")

    load_to_sqlite(clean)
    print(f"\nLoaded into {DB_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
