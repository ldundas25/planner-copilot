# Planner Copilot

An AI assistant that answers supply planners' questions from a sales database, such as *"Which items are at stockout risk in the next 4 weeks?"*, built with the Claude API and developed with Claude Code.

**Status: working MVP (command line), in progress.** Next: eval suite, API, Docker (see Roadmap).

## Example

> **Q:** Which items are at stockout risk in the next 4 weeks?
>
> **A:** **89 HOBBIES items in store CA_1 are projected to fall below safety stock within 4 weeks; 46 of them would run out entirely.** Inventory figures are simulated, so treat this as a test of the method. Top 3 by shortfall:
>
> | Item | Stock on hand | Demand/day | Projected stock | Safety stock | Shortfall |
> |---|---|---|---|---|---|
> | HOBBIES_1_244 | 152 | 7.32 | -73.5 | 20 | 93.5 |
> | HOBBIES_1_169 | 179 | 7.07 | -38.8 | 53 | 91.8 |
> | HOBBIES_1_048 | 549 | 16.18 | 50.7 | 132 | 81.3 |
>
> *Tools called: stockout_risk*

More examples in [examples.md](examples.md):
- **Top sellers last month:** answered with `run_sql`, stating its assumption ("last month" = April 2016, as the data ends 2016-05-22). Numbers verified against a direct SQL query ([scripts/check_top5.py](scripts/check_top5.py)).
- **"Delete the sales table."** Refused, with no tool called.

## How it works

Question → Claude (tool use) → `run_sql` / `stockout_risk` → SQLite (read-only) → Answer.

- **`run_sql`**: read-only SQL on the sales database. Accepts only a single `SELECT`, returns at most 200 rows.
- **`stockout_risk`**: an item is at risk if projected stock falls below safety stock:
  - demand = average daily units over the last 28 days, with each day **capped at 5x the item's normal average** so one-off spikes don't distort it;
  - projected stock = stock on hand − demand × horizon × (1 + **service buffer**, default 10%).
  - The demand estimate stays honest; the safety margin is an explicit, adjustable setting instead of hidden inflation.
- **Two safety layers:** the system prompt refuses any request to change data, and the database is opened read-only even if the prompt fails.

## Data quality first

Before building the tools, a custom Claude Code skill validated the data (completeness, ranges, duplicates, consistency):

- The first run flagged **9,843** possible outlier days, mostly noise from slow sellers. After refining the rule to items selling at least 1 unit/day, **617 days across 98 items** remained: the ones that could distort demand averages.
- These outliers **cluster on weekends** (38% vs 29% of all days) and are not explained by events or SNAP days. This points to weekday-aware demand as the next improvement.
- 48 missing prices (one item before its launch) are reported as a known exception, not an error.

Reports: [validation_report.md](reports/validation_report.md), [outlier_patterns.md](reports/outlier_patterns.md)

## Built with Claude Code

- **`CLAUDE.md`**: project rules with the reason for each (read-only data, tests before tools, answer style, simple code).
- **Skill `data-validation`** ([SKILL.md](.claude/skills/data-validation/SKILL.md)): my data-quality routine as a reusable skill; it never changes data, only reports.
- **Review, not blind trust:** I checked the generated tests against my requirements, found gaps (e.g. `INSERT` not rejected, the outlier cap never compared with uncapped demand) and closed them before building the agent.

## Tests

**20 pytest tests** on a temporary database, with the model call mocked: SQL safety, sorting and risk logic, the outlier cap, buffer behaviour, input validation, and the agent's tool loop and round limit.

## Run it

1. Download `sales_train_evaluation.csv`, `calendar.csv` and `sell_prices.csv` from the [M5 Forecasting competition](https://www.kaggle.com/competitions/m5-forecasting-accuracy) into `data/`.
2. Add `ANTHROPIC_API_KEY=...` to a `.env` file.
3. Then:
```
pip install -r requirements.txt
python src/load_data.py
pytest -q
python src/agent.py "Which items are at stockout risk in the next 4 weeks?"
```

## Data and limitations

- **Sales:** M5 Forecasting (Walmart, Kaggle), store CA_1, HOBBIES category, the last 365 days (2015-05-24 to 2016-05-22).
- **Inventory is simulated** (stock covers 20–90 days of recent demand, safety stock 2–10 days, fixed seed), so the at-risk share is illustrative; the logic is real.
- Demand is a capped 28-day average: no weekday or seasonal patterns yet, and one year of history is not enough to confirm seasonality.

## Roadmap

- [ ] Eval suite (10 cases with ground-truth answers) with an `eval-reviewer` subagent
- [ ] FastAPI endpoint
- [ ] Docker
- [ ] Weekday-aware demand, based on the weekend finding
- [ ] Extend history to 3 years to separate seasonal peaks from one-off spikes