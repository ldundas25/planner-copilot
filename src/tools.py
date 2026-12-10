"""Read-only tools for the planner agent.

NOTE: inventory values (stock_on_hand, lead_time_days, safety_stock) are SIMULATED.
"""
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "sales.db"
MAX_ROWS = 200
RECENT_DAYS = 28
CAP_MULTIPLE = 5


def _connect() -> sqlite3.Connection:
    """Open the database read-only."""
    conn = sqlite3.connect(f"file:{DB_PATH.as_posix()}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def run_sql(query: str) -> list[dict]:
    """Run a single SELECT on the database (read-only). Returns at most 200 rows."""
    cleaned = query.strip().rstrip(";").strip()
    if not cleaned.lower().startswith("select"):
        raise ValueError("Only a single SELECT statement is allowed.")
    if ";" in cleaned:
        raise ValueError("Only a single SELECT statement is allowed (found ';').")
    with _connect() as conn:
        rows = conn.execute(cleaned).fetchmany(MAX_ROWS)
    return [dict(r) for r in rows]


def stockout_risk(horizon_weeks: int = 4, service_buffer: float = 0.10) -> list[dict]:
    """List items likely to fall below safety stock within the horizon, worst first.

    demand = average units/day over the last 28 days, each day capped at
    5 x the item's average over the full history.
    projected_stock = stock_on_hand - demand * horizon_weeks * 7 * (1 + service_buffer).
    At risk if projected_stock < safety_stock. Inventory values are SIMULATED.
    """
    if not 1 <= horizon_weeks <= 26:
        raise ValueError("horizon_weeks must be between 1 and 26.")
    if not 0 <= service_buffer <= 1:
        raise ValueError("service_buffer must be between 0 and 1.")

    with _connect() as conn:
        normal = {
            r["item_id"]: r["avg_units"]
            for r in conn.execute(
                "SELECT item_id, AVG(units_sold) AS avg_units FROM sales GROUP BY item_id"
            )
        }
        recent = conn.execute(
            "SELECT item_id, units_sold FROM sales WHERE date IN "
            "(SELECT DISTINCT date FROM sales ORDER BY date DESC LIMIT ?)",
            (RECENT_DAYS,),
        ).fetchall()
        stock = {r["item_id"]: r for r in conn.execute("SELECT * FROM inventory")}

    totals: dict[str, float] = {}
    capped_days: dict[str, int] = {}
    for r in recent:
        item = r["item_id"]
        cap = CAP_MULTIPLE * normal[item]
        units = r["units_sold"]
        if units > cap:
            units = cap
            capped_days[item] = capped_days.get(item, 0) + 1
        totals[item] = totals.get(item, 0) + units

    results = []
    for item, total in totals.items():
        if item not in stock:
            continue
        demand = total / RECENT_DAYS
        on_hand = stock[item]["stock_on_hand"]
        safety = stock[item]["safety_stock"]
        projected = on_hand - demand * horizon_weeks * 7 * (1 + service_buffer)
        if projected < safety:
            results.append({
                "item_id": item,
                "stock_on_hand": on_hand,
                "demand": round(demand, 2),
                "projected_stock": round(projected, 2),
                "safety_stock": safety,
                "shortfall": round(safety - projected, 2),
                "capped_days": capped_days.get(item, 0),
            })
    return sorted(results, key=lambda x: x["shortfall"], reverse=True)
