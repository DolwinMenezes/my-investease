"""Shared test setup: make src/ importable and give tests access to the database."""

import sqlite3
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

DB_PATH = ROOT / "data" / "processed" / "investease.db"


@pytest.fixture(scope="session")
def conn():
    if not DB_PATH.exists():
        pytest.skip("Database not built yet — run `python run_pipeline.py` first")
    connection = sqlite3.connect(DB_PATH)
    yield connection
    connection.close()


@pytest.fixture(scope="session")
def tables(conn):
    from features import load_tables

    return load_tables(conn)
