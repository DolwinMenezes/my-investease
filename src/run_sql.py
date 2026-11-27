"""
Step 3 — Run every query in sql/ against the database and save the results.

Results are written to reports/sql_results/<query_name>.csv so they can be
read in the notebooks, attached to the README, or loaded into Power BI.

Run:  python src/run_sql.py
"""

import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SQL_DIR = ROOT / "sql"
OUT_DIR = ROOT / "reports" / "sql_results"
DB_PATH = ROOT / "data" / "processed" / "investease.db"


def run_query(sql_file: Path, conn: sqlite3.Connection) -> pd.DataFrame:
    return pd.read_sql_query(sql_file.read_text(), conn)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.width", 160)
    with sqlite3.connect(DB_PATH) as conn:
        for sql_file in sorted(SQL_DIR.glob("*.sql")):
            df = run_query(sql_file, conn)
            df.to_csv(OUT_DIR / f"{sql_file.stem}.csv", index=False)
            print(f"\n=== {sql_file.stem}  ({len(df)} rows) ===")
            print(df.head(8).to_string(index=False))


if __name__ == "__main__":
    main()
