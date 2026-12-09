PASS (0 issues; 617 possible outlier days flagged for review, see check 2)

Database: data/sales.db (read-only). Sales: 206,225 rows, 565 items, 365 dates (2015-05-24 to 2016-05-22). Inventory: 565 items.
Note: inventory values (stock_on_hand, lead_time_days, safety_stock) are SIMULATED.

## 1. Completeness: PASS
Every item has one row for each of the 365 dates (565 x 365 = 206,225). No items with missing dates.

## 2. Ranges: PASS (with outlier warnings)
- Negative or null units_sold: 0. Negative sell_price: 0.
- Possible outliers (items averaging at least 1 unit/day, days above 5x the item's average): 617 days across 98 of the 133 items that qualify. Most are promotions or spikes on busy items. Check them before they feed a demand average; the 28-day average is the part that matters for stockout risk.
- Slow sellers (average under 1 unit/day): 432 items, not checked for outliers.
- Outlier flags are warnings, not counted as failures.

## 3. Duplicates: PASS
No repeated (item_id, date) rows in sales. No repeated item_id in inventory.

## 4. Consistency: PASS
All 565 inventory items exist in sales, and all 565 sales items exist in inventory. Inventory has no negative stock or safety stock and no lead time of 0 or less.

## 5. Known exceptions: not a failure
48 sales rows have no sell_price (item not on sale yet). All belong to HOBBIES_2_132, from 2015-05-24 to 2015-07-10, and all have 0 units sold.
