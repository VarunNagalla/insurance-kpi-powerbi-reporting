import sqlite3
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "data"))
sys.path.insert(0, str(ROOT / "reporting"))


@pytest.fixture(scope="session")
def con(tmp_path_factory):
    from generate_data import generate

    raw = tmp_path_factory.mktemp("raw")
    data = generate(seed=11, n_customers=800, out=str(raw))
    c = sqlite3.connect(":memory:")
    c.executescript((ROOT / "sql/01_schema.sql").read_text())
    for name, df in data.items():
        df.to_sql(name, c, if_exists="append", index=False)
    c.executescript((ROOT / "sql/02_kpi_views.sql").read_text())
    return c
