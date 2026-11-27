"""
Run the whole project end to end with one command:

    python run_pipeline.py

generate data -> clean & load to SQL -> run SQL analysis -> train churn model -> export for Power BI
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

import churn_model  # noqa: E402
import clean  # noqa: E402
import export_powerbi  # noqa: E402
import generate_data  # noqa: E402
import run_sql  # noqa: E402

STEPS = [
    ("1/5 Generating synthetic data", generate_data.main),
    ("2/5 Cleaning & loading into SQLite", clean.main),
    ("3/5 Running SQL analysis", run_sql.main),
    ("4/5 Training churn model", churn_model.main),
    ("5/5 Exporting Power BI tables", export_powerbi.main),
]

if __name__ == "__main__":
    for title, step in STEPS:
        print(f"\n{'=' * 70}\n{title}\n{'=' * 70}")
        start = time.time()
        step()
        print(f"  ({time.time() - start:.1f}s)")
    print("\nDone. Next: `pytest` to run the tests, or open the notebooks/ folder.")
