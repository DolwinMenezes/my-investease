"""
Step 6 — Export a star schema for Power BI (or Tableau / Excel).

A "star schema" = one or more FACT tables (events: transactions, sessions)
surrounded by DIMENSION tables (things that describe events: customer, date).
It's the standard shape BI tools expect, and it's a common interview question.

            dim_date
               |
  dim_customer -- fact_transactions
       |      \
       |       fact_monthly_engagement
  fact_support_tickets

Run:  python src/export_powerbi.py
"""

import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "processed" / "investease.db"
OUT_DIR = ROOT / "powerbi" / "data"
RISK_SCORES = ROOT / "reports" / "churn_risk_scores.csv"


def build_dim_customer(conn) -> pd.DataFrame:
    dim = pd.read_sql_query(
        """
        WITH activity AS (
            SELECT customer_id, session_date AS d FROM app_sessions
            UNION ALL SELECT customer_id, txn_date FROM transactions
        )
        SELECT c.*,
               MAX(a.d) AS last_active_date,
               CASE WHEN MAX(a.d) >= DATE('2026-06-30', '-90 day') THEN 'Active' ELSE 'Churned' END AS status,
               CASE WHEN c.age < 25 THEN '18-24' WHEN c.age < 35 THEN '25-34'
                    WHEN c.age < 45 THEN '35-44' WHEN c.age < 55 THEN '45-54' ELSE '55+' END AS age_group
        FROM customers c
        LEFT JOIN activity a ON a.customer_id = c.customer_id
        GROUP BY c.customer_id
        """,
        conn,
    )
    if RISK_SCORES.exists():
        dim = dim.merge(pd.read_csv(RISK_SCORES), on="customer_id", how="left")
        dim["risk_band"] = dim["risk_band"].fillna("Not scored (inactive)")
    return dim


def build_dim_date(start="2024-01-01", end="2026-06-30") -> pd.DataFrame:
    d = pd.DataFrame({"date": pd.date_range(start, end, freq="D")})
    d["year"] = d["date"].dt.year
    d["quarter"] = "Q" + d["date"].dt.quarter.astype(str)
    d["month_num"] = d["date"].dt.month
    d["month_name"] = d["date"].dt.strftime("%b")
    d["year_month"] = d["date"].dt.strftime("%Y-%m")
    d["weekday"] = d["date"].dt.day_name()
    d["is_weekend"] = d["date"].dt.dayofweek >= 5
    d["date"] = d["date"].dt.strftime("%Y-%m-%d")
    return d


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        tables = {
            "dim_customer": build_dim_customer(conn),
            "dim_date": build_dim_date(),
            "fact_transactions": pd.read_sql_query(
                """
                SELECT *,
                       CASE WHEN status = 'SUCCESS' AND txn_type = 'DEPOSIT'    THEN amount_aud
                            WHEN status = 'SUCCESS' AND txn_type = 'WITHDRAWAL' THEN -amount_aud
                            ELSE 0 END AS net_flow_aud
                FROM transactions
                """,
                conn,
            ),
            # Sessions are aggregated to customer x month to keep the file small
            "fact_monthly_engagement": pd.read_sql_query(
                """
                SELECT customer_id,
                       STRFTIME('%Y-%m-01', session_date) AS month_start,
                       COUNT(*)                           AS sessions,
                       ROUND(SUM(duration_min), 1)        AS total_minutes
                FROM app_sessions
                GROUP BY customer_id, month_start
                """,
                conn,
            ),
            "fact_support_tickets": pd.read_sql_query("SELECT * FROM support_tickets", conn),
        }
    for name, df in tables.items():
        df.to_csv(OUT_DIR / f"{name}.csv", index=False)
        print(f"{name:<26} {len(df):>8,} rows")
    print(f"\nPower BI files written to {OUT_DIR.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
