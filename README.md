# planner-copilot
First run flagged 9,843 possible outlier days, mostly noise from slow sellers. After refining the rule to items selling at least 1 unit/day, 617 days across 98 items remained, the ones that could distort demand averages.

Outlier days cluster on weekends (38% vs 29% of all days), not on events or SNAP days, suggesting weekday-aware demand would improve the forecast."

The test check was worth doing: 4 of the 5 requirements were only partly covered, and now all 17 tests cover them properly. That's a good interview point:

"I reviewed the generated tests against my requirements and found gaps. INSERT wasn't rejected, and the cap was never compared against uncapped demand. I closed them before building the agent."