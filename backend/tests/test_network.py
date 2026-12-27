"""Opt-in: RUN_NETWORK_TESTS=1 pytest -m network -s"""
import os
import time
import tracemalloc

import pytest

from services.migration.report_builder import build_report

SAMPLE = '''import pandas as pd
from pandas import DataFrame

df = pd.read_csv("data.csv", squeeze=True)
df = df.append({"a": 1}, ignore_index=True)

def add(frame: pd.DataFrame, row):
    return frame.append(row)

other = DataFrame().append({"a": 2}, ignore_index=True)
for name, col in df.iteritems():
    pass
x = pd.Int64Index([1, 2])
items = []
items.append(1)
'''


@pytest.mark.network
@pytest.mark.skipif(not os.environ.get("RUN_NETWORK_TESTS"), reason="set RUN_NETWORK_TESTS=1")
def test_real_pandas_sample(tmp_path):
    (tmp_path / "data.py").write_text(SAMPLE, encoding="utf-8")
    tracemalloc.start()
    started = time.time()
    result = build_report(str(tmp_path), "pandas", "1.5.3", "2.2.0", use_llm=False)
    seconds, (_, peak) = time.time() - started, tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print(f"\n{seconds:.1f}s, peak traced memory {peak / 2**20:.0f} MB")
    print("\n".join(result["warnings"]))
    broken = sorted((o["line"], r["symbol"], r["status"]) for r in result["rules"]
                    for o in r["occurrences"] if r["status"] not in ("supported", "unverified"))
    assert broken == [
        (4, "pandas.read_csv", "signature_changed"),
        (5, "pandas.DataFrame.append", "removed"),
        (8, "pandas.DataFrame.append", "removed"),
        (10, "pandas.DataFrame.append", "removed"),
        (11, "pandas.DataFrame.iteritems", "removed"),
        (13, "pandas.Int64Index", "removed")]
    assert not any(o["line"] == 15 for r in result["rules"] for o in r["occurrences"])
