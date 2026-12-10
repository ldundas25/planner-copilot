import sqlite3

c = sqlite3.connect("data/sales.db")
rows = c.execute("""
    SELECT item_id, SUM(units_sold)
    FROM sales
    WHERE date BETWEEN '2016-04-01' AND '2016-04-30'
    GROUP BY item_id
    ORDER BY 2 DESC
    LIMIT 5
""").fetchall()
for item, units in rows:
    print(item, units)