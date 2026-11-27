"""
Tests for the SQL analysis queries: they must run, return data, and give
results that make business sense (e.g. a percentage can't be above 100).
"""

from pathlib import Path

import pandas as pd
import pytest

from run_sql import run_query

SQL_DIR = Path(__file__).resolve().parents[1] / "sql"
SQL_FILES = sorted(SQL_DIR.glob("*.sql"))


@pytest.mark.parametrize("sql_file", SQL_FILES, ids=lambda p: p.stem)
def test_query_runs_and_returns_rows(conn, sql_file):
    assert len(run_query(sql_file, conn)) > 0


def test_kpis_are_sensible(conn):
    k = run_query(SQL_DIR / "01_kpi_overview.sql", conn).iloc[0]
    assert k["monthly_active_users"] <= k["total_customers"]
    assert 0 <= k["failed_txn_pct"] <= 100
    assert 1 <= k["avg_csat"] <= 5


def test_cohort_retention_between_0_and_100(conn):
    df = run_query(SQL_DIR / "03_cohort_retention.sql", conn)
    pct = df[["m1_pct", "m3_pct", "m6_pct", "m12_pct"]].stack()
    assert pct.between(0, 100).all()


def test_revenue_shares_sum_to_100_each_year(conn):
    df = run_query(SQL_DIR / "04_revenue_by_product.sql", conn)
    assert df.groupby("year")["revenue_share_pct"].sum().between(99.5, 100.5).all()


def test_churn_rates_valid_and_free_churns_more(conn):
    df = run_query(SQL_DIR / "05_churn_by_segment.sql", conn)
    assert df["churn_rate_pct"].between(0, 100).all()
    by_plan = df.groupby("plan")[["churned", "customers"]].sum()
    rate = by_plan["churned"] / by_plan["customers"]
    assert rate["Free"] > rate["Premium"]


def test_cumulative_deposits_match_monthly_sum(conn):
    df = run_query(SQL_DIR / "09_deposits_growth.sql", conn)
    assert df["cumulative_aud"].iloc[-1] == pytest.approx(df["net_deposits_aud"].sum(), rel=1e-3)


def test_at_risk_customers_really_declined(conn):
    df = run_query(SQL_DIR / "10_at_risk_customers.sql", conn)
    assert (df["sessions_last_30d"] <= 0.5 * df["avg_sessions_prior_30d"]).all()
