"""
Unit tests for the cleaning functions.

Each test builds a tiny, hand-made DataFrame with ONE known problem and checks
the cleaning function fixes it. Small inputs = easy to reason about.
"""

import numpy as np
import pandas as pd

from clean import clean_customers, clean_transactions


def make_customers(**overrides):
    row = {
        "customer_id": "C1",
        "signup_date": "2025-01-15",
        "age": 30,
        "state": "NSW",
        "acquisition_channel": "Referral",
        "plan": "Free",
        "risk_profile": "Balanced",
    }
    row.update(overrides)
    return row


def test_exact_duplicate_customers_are_removed():
    df = pd.DataFrame([make_customers(), make_customers()])
    assert len(clean_customers(df)) == 1


def test_duplicate_customer_id_keeps_first_row():
    df = pd.DataFrame([make_customers(age=30), make_customers(age=45)])
    out = clean_customers(df)
    assert len(out) == 1
    assert out.loc[0, "age"] == 30


def test_state_names_are_standardised():
    raw = ["nsw", " NSW", "New South Wales", "Victoria", "Qld", "WA"]
    df = pd.DataFrame([make_customers(customer_id=f"C{i}", state=s) for i, s in enumerate(raw)])
    assert clean_customers(df)["state"].tolist() == ["NSW", "NSW", "NSW", "VIC", "QLD", "WA"]


def test_impossible_and_missing_ages_get_median():
    ages = [20, 30, 40, 150, -5, np.nan]
    df = pd.DataFrame([make_customers(customer_id=f"C{i}", age=a) for i, a in enumerate(ages)])
    out = clean_customers(df)
    assert out["age"].tolist() == [20, 30, 40, 30, 30, 30]  # median of valid ages = 30
    assert out["age"].between(18, 100).all()


def test_signup_date_becomes_datetime():
    out = clean_customers(pd.DataFrame([make_customers()]))
    assert pd.api.types.is_datetime64_any_dtype(out["signup_date"])


def make_txn(**overrides):
    row = {
        "txn_id": "T1",
        "customer_id": "C1",
        "txn_date": "2025-03-01",
        "product": "ETF",
        "txn_type": "BUY",
        "amount_aud": 100.0,
        "fee_aud": 0.2,
        "status": "SUCCESS",
    }
    row.update(overrides)
    return row


def test_product_names_are_standardised():
    raw = [" etf", "SHARES", " managed funds", "Crypto"]
    df = pd.DataFrame([make_txn(txn_id=f"T{i}", product=p) for i, p in enumerate(raw)])
    assert clean_transactions(df)["product"].tolist() == ["ETF", "Shares", "Managed Funds", "Crypto"]


def test_negative_amounts_are_made_positive():
    df = pd.DataFrame([make_txn(amount_aud=-250.5)])
    assert clean_transactions(df).loc[0, "amount_aud"] == 250.5


def test_duplicate_transactions_are_removed():
    df = pd.DataFrame([make_txn(), make_txn(), make_txn(txn_id="T2")])
    assert clean_transactions(df)["txn_id"].tolist() == ["T1", "T2"]
