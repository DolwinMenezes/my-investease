"""
Tests for feature engineering and the churn model.

The leakage test is the most important one in the project: it proves the
model's features never use information from after the cutoff date.
"""

import pandas as pd
import pytest

from churn_model import TEST_CUTOFF, run
from features import CATEGORICAL, NUMERIC, build_features


def test_one_row_per_customer(tables):
    df = build_features(tables, TEST_CUTOFF)
    assert df["customer_id"].is_unique


def test_all_feature_columns_present_and_complete(tables):
    df = build_features(tables, TEST_CUTOFF)
    for col in NUMERIC + CATEGORICAL:
        assert col in df.columns, col
        assert df[col].notna().all(), f"{col} has missing values"


def test_no_data_leakage(tables):
    """Deleting all data after the cutoff must not change a single feature."""
    cutoff = pd.Timestamp(TEST_CUTOFF)
    past_only = {
        "customers": tables["customers"],
        "transactions": tables["transactions"][tables["transactions"]["txn_date"] < cutoff],
        "app_sessions": tables["app_sessions"][tables["app_sessions"]["session_date"] < cutoff],
        "support_tickets": tables["support_tickets"][tables["support_tickets"]["created_date"] < cutoff],
    }
    full = build_features(tables, TEST_CUTOFF, with_label=False)
    trimmed = build_features(past_only, TEST_CUTOFF, with_label=False)
    pd.testing.assert_frame_equal(full, trimmed)


def test_label_is_binary_with_realistic_rate(tables):
    y = build_features(tables, TEST_CUTOFF)["churned"]
    assert set(y.unique()) <= {0, 1}
    assert 0.05 < y.mean() < 0.5


def test_churned_customers_really_have_no_future_activity(tables):
    df = build_features(tables, TEST_CUTOFF)
    churned = set(df.loc[df["churned"] == 1, "customer_id"])
    sess = tables["app_sessions"]
    window = sess[(sess["session_date"] >= TEST_CUTOFF) & (sess["session_date"] < pd.Timestamp(TEST_CUTOFF) + pd.Timedelta(days=90))]
    assert churned.isdisjoint(set(window["customer_id"]))


@pytest.fixture(scope="module")
def model_run(tables):
    return run(tables)


def test_models_beat_random_guessing(model_run):
    results = model_run[0]
    for name, metrics in results.items():
        assert metrics["roc_auc"] > 0.75, f"{name} AUC too low: {metrics['roc_auc']}"
        # PR-AUC of a random model equals the churn rate
        assert metrics["pr_auc"] > 2 * metrics["baseline_churn_rate"]


def test_risk_scores_are_valid_probabilities(model_run):
    current = model_run[3]
    assert current["churn_risk"].between(0, 1).all()
    assert current["customer_id"].is_unique
    assert set(current["risk_band"].astype(str)) <= {"Low", "Medium", "High"}
