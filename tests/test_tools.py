"""Tests for src/tools.py (uses a small temporary database; inventory is simulated)."""
import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import tools  # noqa: E402


@pytest.fixture
def db(tmp_path, monkeypatch):
    path = tmp_path / "t.db"
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE sales (item_id TEXT, date TEXT, units_sold INTEGER, sell_price REAL)")
    conn.execute("CREATE TABLE inventory (item_id TEXT, stock_on_hand INTEGER, lead_time_days INTEGER, safety_stock INTEGER)")
    # A: 2 units/day, with one 100-unit spike on the last day (capped at 5 x normal_avg)
    for i in range(100):
        conn.execute("INSERT INTO sales VALUES ('A', ?, 2, 1)", (f"2020-01-{i:03d}",))
        conn.execute("INSERT INTO sales VALUES ('B', ?, 0, 1)", (f"2020-01-{i:03d}",))
    for i in range(100, 128):
        conn.execute("INSERT INTO sales VALUES ('A', ?, ?, 1)", (f"2020-01-{i:03d}", 100 if i == 127 else 2))
        conn.execute("INSERT INTO sales VALUES ('B', ?, 0, 1)", (f"2020-01-{i:03d}",))
    conn.execute("INSERT INTO inventory VALUES ('A', 100, 7, 10)")
    conn.execute("INSERT INTO inventory VALUES ('B', 5, 7, 10)")
    conn.commit()
    conn.close()
    monkeypatch.setattr(tools, "DB_PATH", path)
    return path


def test_run_sql_select(db):
    assert tools.run_sql("SELECT COUNT(*) AS n FROM inventory;") == [{"n": 2}]


@pytest.mark.parametrize("q", ["DELETE FROM sales", "DROP TABLE sales", "SELECT 1; SELECT 2", "UPDATE sales SET units_sold=0", "INSERT INTO inventory VALUES ('Z', 1, 1, 1)"])
def test_run_sql_rejects_non_select(db, q):
    with pytest.raises(ValueError, match="single SELECT"):
        tools.run_sql(q)
    assert tools.run_sql("SELECT COUNT(*) AS n FROM inventory") == [{"n": 2}]  # nothing changed


def test_run_sql_limit(db):
    assert len(tools.run_sql("SELECT * FROM sales")) == 200


def test_stockout_risk_values(db):
    res = tools.stockout_risk(horizon_weeks=1, service_buffer=0.0)
    by_item = {r["item_id"]: r for r in res}
    # A: normal_avg = (127*2+100)/128 = 2.766, cap 13.83; demand = (27*2+13.83)/28 = 2.42; projected = 83 -> not at risk
    assert "A" not in by_item
    # B: no demand, stock 5 < safety 10 -> shortfall 5
    assert by_item["B"]["shortfall"] == 5
    assert by_item["B"]["capped_days"] == 0


def test_stockout_risk_cap_and_sort(db):
    res = tools.stockout_risk(horizon_weeks=26, service_buffer=0.0)
    assert [r["item_id"] for r in res] == ["A", "B"]  # A: 100 - 2.42*182 = -340 -> biggest shortfall
    assert res[0]["capped_days"] == 1
    assert res[0]["demand"] == pytest.approx(2.42, abs=0.01)


@pytest.mark.parametrize("kwargs", [{"horizon_weeks": 0}, {"horizon_weeks": 27}, {"service_buffer": -0.1}, {"service_buffer": 1.5}])
def test_stockout_risk_validates(db, kwargs):
    with pytest.raises(ValueError, match="must be between"):
        tools.stockout_risk(**kwargs)


def test_stockout_risk_validates_examples(db):
    with pytest.raises(ValueError, match="horizon_weeks must be between 1 and 26"):
        tools.stockout_risk(horizon_weeks=0)
    with pytest.raises(ValueError, match="service_buffer must be between 0 and 1"):
        tools.stockout_risk(service_buffer=2)


def test_stockout_risk_only_at_risk_and_sorted(db):
    res = tools.stockout_risk(horizon_weeks=26, service_buffer=0.0)
    assert res
    assert all(r["projected_stock"] < r["safety_stock"] for r in res)
    assert all(r["shortfall"] > 0 for r in res)
    shortfalls = [r["shortfall"] for r in res]
    assert shortfalls == sorted(shortfalls, reverse=True)


def test_cap_lowers_demand_and_is_counted(db):
    last28 = "SELECT SUM(units_sold) AS u FROM sales WHERE item_id='A' AND date >= '2020-01-100'"
    uncapped = tools.run_sql(last28)[0]["u"] / 28  # spike counted in full
    res = {r["item_id"]: r for r in tools.stockout_risk(horizon_weeks=26, service_buffer=0.0)}
    assert res["A"]["demand"] < uncapped
    assert res["A"]["capped_days"] == 1


def test_higher_buffer_never_fewer_at_risk(db):
    counts = [len(tools.stockout_risk(horizon_weeks=4, service_buffer=b)) for b in (0, 0.1, 0.25, 0.5, 1)]
    assert counts == sorted(counts)
