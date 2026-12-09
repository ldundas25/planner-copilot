---
name: data-validation
description: Use before loading or using any new sales or inventory data. Checks completeness, ranges and consistency, and writes a report. Never changes the data.
---
# Data validation

Run these checks on data/sales.db and write the results to reports/validation_report.md.

1. Completeness: every item has one row per date for the full period. List items with missing dates.
2. Ranges: no negative units_sold or sell_price. Flag possible outliers only for items that average at least 1 unit a day: days above 5x the item's average. Report slow sellers separately as one count, not as warnings.
3. Duplicates: no repeated (item_id, date) rows.
4. Consistency: every item in inventory exists in sales, and the other way round.
5. Known exceptions: a missing sell_price means the item was not on sale yet. Count these rows and report them, but do not count them as a failure.
6. Summary: start the report with one line: PASS, PASS WITH WARNINGS (plus the number of warnings), or FAIL (plus the number of issues). Outliers and known exceptions are warnings, never failures.

Never change the data. Only read it and report.