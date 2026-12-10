# Outlier patterns

617 outlier days (items averaging at least 1 unit/day, day above 5x the item's average) joined with `data/calendar.csv`. 133 items qualify. Each share is compared with the share of all item-days of those 133 items. Read-only; no data was changed.

- **Weekends are the clearest pattern.** 37.8% of outliers fall on Sat/Sun (233 of 617) vs 28.8% of all days. Sunday is highest (19.6% vs 14.5%), then Saturday (18.2% vs 14.2%). Weekday shares are all at or below the baseline. Plan for weekend spikes, not for a spike on any random day.
- **HOBBIES_2 spikes more often than its size suggests.** 9.4% of outliers (58) come from HOBBIES_2 vs 3.8% of days. That is 2.5x. Only 5 HOBBIES_2 items qualify, so this is a few items, not the whole sub-category. HOBBIES_1 is slightly under-represented (90.6% vs 96.2%).
- **Events do not explain the outliers.** Only 6.0% of outliers fall on an event day (37 of 617) vs 8.2% of all days. No single event stands out (Eid al-Fitr has the most, with 5). Do not add an event uplift to the demand average on this evidence.
- **SNAP days (California) make no real difference.** 34.8% of outliers fall on SNAP days vs 32.9% of all days, which is within normal variation.
- **No month stands out.** Shares are within about 1.5 points of the baseline in every month. July is highest (10.4% vs 8.5%) and February lowest (6.2% vs 7.9%). Neither is a clear signal.

Caveats: the data covers one year (2015-05-24 to 2016-05-22), so seasonal patterns cannot be confirmed. Outliers are concentrated in some items (up to 21 each), so the weekend and HOBBIES_2 gaps are probably less certain than a simple count suggests. Inventory values are simulated, but this analysis uses only sales and calendar data.
