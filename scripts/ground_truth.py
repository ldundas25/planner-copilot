"""Compute ground-truth answers for the TODO cases in evals/cases.yaml.

Run from the project folder: python scripts/ground_truth.py
Only reads data/sales.db, never changes it.
"""
import sqlite3
import sys

WEEKDAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]

conn = sqlite3.connect("file:data/sales.db?mode=ro", uri=True)

# units_last_week: total units sold in the last 7 dates of data
units, first_day, last_day = conn.execute("""
    SELECT SUM(units_sold), MIN(date), MAX(date)
    FROM sales
    WHERE date > date((SELECT MAX(date) FROM sales), '-7 days')
""").fetchone()
print(f"units_last_week:     {units} units ({first_day} to {last_day})")

# best_weekday: weekday with the highest average units per item per day
weekday, avg_units = conn.execute("""
    SELECT CAST(strftime('%w', date) AS INTEGER), AVG(units_sold)
    FROM sales
    GROUP BY 1
    ORDER BY 2 DESC
    LIMIT 1
""").fetchone()
print(f"best_weekday:        {WEEKDAYS[weekday]} ({avg_units:.3f} units per item per day)")

# most_expensive_item: highest average selling price
item, avg_price = conn.execute("""
    SELECT item_id, AVG(sell_price)
    FROM sales
    WHERE sell_price IS NOT NULL
    GROUP BY item_id
    ORDER BY 2 DESC
    LIMIT 1
""").fetchone()
print(f"most_expensive_item: {item} (average price {avg_price:.2f})")

# best_revenue: item with the highest revenue (units x price) in April 2016
item, revenue = conn.execute("""
    SELECT item_id, SUM(units_sold * sell_price)
    FROM sales
    WHERE date BETWEEN '2016-04-01' AND '2016-04-30'
      AND sell_price IS NOT NULL
    GROUP BY item_id
    ORDER BY 2 DESC
    LIMIT 1
""").fetchone()
print(f"best_revenue:        {item} (revenue {revenue:.2f} in April 2016)")

conn.close()

sys.path.insert(0, "src")
from tools import stockout_risk
print(f"custom_horizon:      {len(stockout_risk(horizon_weeks=8))} items at risk in 8 weeks")