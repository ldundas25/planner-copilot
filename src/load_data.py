"""Load M5 data (store CA_1, HOBBIES, last 365 days) into data/sales.db."""
import csv
import math
import random
import sqlite3
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DB_PATH = DATA_DIR / "sales.db"
STORE = "CA_1"
CATEGORY = "HOBBIES"
DAYS = 365
DEMAND_WINDOW = 28
SEED = 42


def load_calendar() -> dict[str, tuple[str, str]]:
    """Return {d_number: (date, wm_yr_wk)} for every day in the calendar."""
    with open(DATA_DIR / "calendar.csv", newline="") as f:
        return {r["d"]: (r["date"], r["wm_yr_wk"]) for r in csv.DictReader(f)}


def load_prices() -> dict[tuple[str, str], float]:
    """Return {(item_id, wm_yr_wk): sell_price} for the store."""
    prices = {}
    with open(DATA_DIR / "sell_prices.csv", newline="") as f:
        for r in csv.DictReader(f):
            if r["store_id"] == STORE:
                prices[(r["item_id"], r["wm_yr_wk"])] = float(r["sell_price"])
    return prices


def load_sales() -> list[tuple]:
    """Return long-format rows: (item_id, date, units_sold, sell_price)."""
    calendar = load_calendar()
    prices = load_prices()
    rows = []
    with open(DATA_DIR / "sales_train_evaluation.csv", newline="") as f:
        reader = csv.DictReader(f)
        # Last DAYS day columns (the calendar also has future days without sales).
        day_cols = [c for c in reader.fieldnames if c.startswith("d_")][-DAYS:]
        for r in reader:
            if r["store_id"] != STORE or r["cat_id"] != CATEGORY:
                continue
            for d in day_cols:  # wide -> long
                date, week = calendar[d]
                # No price for that week = item not on sale yet -> NULL.
                price = prices.get((r["item_id"], week))
                rows.append((r["item_id"], date, int(r[d]), price))
    return rows


def make_inventory(sales: list[tuple]) -> list[tuple]:
    """Return SIMULATED inventory rows per item.

    SIMULATED DATA: stock_on_hand, lead_time_days and safety_stock are NOT real.
    They are random (fixed seed), scaled to each item's recent demand (average
    daily units over the last 28 days) so that some items end up at stockout risk.

    Chosen ranges (in days of recent demand):
    - stock_on_hand: 20 to 90 days. A retailer typically holds a few weeks to a
      few months of cover; the low end is below the 4-week planning horizon
      plus buffer, so a minority of items run short.
    - safety_stock: 2 to 10 days, a small buffer on top of cycle stock.
    - lead_time_days: 7 to 21 days.
    """
    rng = random.Random(SEED)
    items = sorted({s[0] for s in sales})
    last_dates = sorted({s[1] for s in sales})[-DEMAND_WINDOW:]
    recent = dict.fromkeys(items, 0)
    for item_id, date, units, _ in sales:
        if date in last_dates:
            recent[item_id] += units

    inventory = []
    for item_id in items:
        avg_demand = recent[item_id] / DEMAND_WINDOW
        inventory.append((
            item_id,
            math.ceil(avg_demand * rng.uniform(20, 90)),  # stock_on_hand
            rng.randint(7, 21),  # lead_time_days
            math.ceil(avg_demand * rng.uniform(2, 10)),  # safety_stock
        ))
    return inventory


def main() -> None:
    sales = load_sales()
    inventory = make_inventory(sales)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("DROP TABLE IF EXISTS sales")
        conn.execute("DROP TABLE IF EXISTS inventory")
        conn.execute(
            "CREATE TABLE sales (item_id TEXT, date TEXT, units_sold INTEGER, sell_price REAL)"
        )
        # inventory is SIMULATED (see make_inventory).
        conn.execute(
            "CREATE TABLE inventory (item_id TEXT, stock_on_hand INTEGER, "
            "lead_time_days INTEGER, safety_stock INTEGER)"
        )
        conn.executemany("INSERT INTO sales VALUES (?, ?, ?, ?)", sales)
        conn.executemany("INSERT INTO inventory VALUES (?, ?, ?, ?)", inventory)
        for table in ("sales", "inventory"):
            count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            print(f"{table}: {count} rows")


if __name__ == "__main__":
    main()
