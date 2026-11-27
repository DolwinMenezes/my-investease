"""
Step 4 — Feature engineering: turn raw activity into one row per customer.

A machine-learning model needs a table like:

    customer_id | sessions_last_30d | failed_txns_90d | plan | ... | churned
    C00001      | 12                | 0               | Free | ... | 0

THE most important rule — no data leakage:
    Features may only use data from BEFORE the cutoff date. The label (churned)
    is about what happens AFTER the cutoff. If a feature "peeks" into the
    future, the model looks brilliant in testing and fails in real life.
    tests/test_features.py checks this rule automatically.
"""

import sqlite3

import numpy as np
import pandas as pd

OBSERVATION_DAYS = 90  # how far back we look to describe a customer
CHURN_WINDOW_DAYS = 90  # how far forward we look to decide if they churned

# "state" is deliberately left out: small states (TAS, NT) have so few customers
# that the model would learn noise rather than a real pattern.
CATEGORICAL = ["plan", "acquisition_channel", "risk_profile"]
NUMERIC = [
    "age",
    "tenure_days",
    "sessions_last_30d",
    "sessions_last_90d",
    "avg_session_min",
    "days_since_last_session",
    "session_trend",
    "txns_90d",
    "failed_txns_90d",
    "net_deposits_90d",
    "fees_90d",
    "distinct_products",
    "tickets_180d",
    "worst_csat_180d",
    "had_bad_ticket",
]


def load_tables(conn: sqlite3.Connection) -> dict[str, pd.DataFrame]:
    return {
        "customers": pd.read_sql("SELECT * FROM customers", conn, parse_dates=["signup_date"]),
        "transactions": pd.read_sql("SELECT * FROM transactions", conn, parse_dates=["txn_date"]),
        "app_sessions": pd.read_sql("SELECT * FROM app_sessions", conn, parse_dates=["session_date"]),
        "support_tickets": pd.read_sql("SELECT * FROM support_tickets", conn, parse_dates=["created_date"]),
    }


def build_features(tables: dict[str, pd.DataFrame], cutoff: str, with_label: bool = True) -> pd.DataFrame:
    """One row per customer who was active in the 90 days before `cutoff`."""
    cutoff = pd.Timestamp(cutoff)
    obs_start = cutoff - pd.Timedelta(days=OBSERVATION_DAYS)

    # Only ever look at the past when building features
    sess = tables["app_sessions"]
    txn = tables["transactions"]
    tix = tables["support_tickets"]
    past_sess = sess[sess["session_date"] < cutoff]
    past_txn = txn[txn["txn_date"] < cutoff]
    past_tix = tix[tix["created_date"] < cutoff]

    # Base population: customers active in the observation window
    recent_ids = set(past_sess.loc[past_sess["session_date"] >= obs_start, "customer_id"]) | set(
        past_txn.loc[past_txn["txn_date"] >= obs_start, "customer_id"]
    )
    df = tables["customers"][tables["customers"]["customer_id"].isin(recent_ids)].copy()
    df = df.set_index("customer_id")
    df["tenure_days"] = (cutoff - df["signup_date"]).dt.days

    # --- App engagement ---
    s90 = past_sess[past_sess["session_date"] >= obs_start]
    s30 = past_sess[past_sess["session_date"] >= cutoff - pd.Timedelta(days=30)]
    df["sessions_last_30d"] = s30.groupby("customer_id").size()
    df["sessions_last_90d"] = s90.groupby("customer_id").size()
    df["avg_session_min"] = s90.groupby("customer_id")["duration_min"].mean()
    df["days_since_last_session"] = (cutoff - past_sess.groupby("customer_id")["session_date"].max()).dt.days
    prior_60_avg = (df["sessions_last_90d"].fillna(0) - df["sessions_last_30d"].fillna(0)) / 2
    # >1 means using the app MORE recently than before, <1 means LESS
    df["session_trend"] = (df["sessions_last_30d"].fillna(0) + 1) / (prior_60_avg + 1)

    # --- Transactions ---
    t90 = past_txn[past_txn["txn_date"] >= obs_start]
    signed = np.where(t90["txn_type"] == "DEPOSIT", t90["amount_aud"], np.where(t90["txn_type"] == "WITHDRAWAL", -t90["amount_aud"], 0))
    ok = t90["status"] == "SUCCESS"
    df["txns_90d"] = t90.groupby("customer_id").size()
    df["failed_txns_90d"] = t90[~ok].groupby("customer_id").size()
    df["net_deposits_90d"] = pd.Series(signed[ok.to_numpy()], index=t90[ok].index).groupby(t90.loc[ok, "customer_id"]).sum()
    df["fees_90d"] = t90.groupby("customer_id")["fee_aud"].sum()
    df["distinct_products"] = past_txn.groupby("customer_id")["product"].nunique()

    # --- Support ---
    k180 = past_tix[past_tix["created_date"] >= cutoff - pd.Timedelta(days=180)]
    df["tickets_180d"] = k180.groupby("customer_id").size()
    df["worst_csat_180d"] = k180.groupby("customer_id")["satisfaction_score"].min()
    df["had_bad_ticket"] = (df["worst_csat_180d"] <= 2).astype(int)

    # Missing after a join means "zero activity", except satisfaction:
    # no rating -> treat as neutral (3) so the model isn't confused by NaN.
    count_cols = ["sessions_last_30d", "sessions_last_90d", "avg_session_min", "txns_90d", "failed_txns_90d",
                  "net_deposits_90d", "fees_90d", "distinct_products", "tickets_180d"]
    df[count_cols] = df[count_cols].fillna(0)
    df["worst_csat_180d"] = df["worst_csat_180d"].fillna(3)
    df["days_since_last_session"] = df["days_since_last_session"].fillna(OBSERVATION_DAYS * 2)

    if with_label:
        window_end = cutoff + pd.Timedelta(days=CHURN_WINDOW_DAYS)
        future_ids = set(sess.loc[(sess["session_date"] >= cutoff) & (sess["session_date"] < window_end), "customer_id"]) | set(
            txn.loc[(txn["txn_date"] >= cutoff) & (txn["txn_date"] < window_end), "customer_id"]
        )
        df["churned"] = (~df.index.isin(future_ids)).astype(int)

    return df.drop(columns=["signup_date"]).reset_index()
