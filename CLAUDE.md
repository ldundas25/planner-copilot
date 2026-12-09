# Planner Copilot

An AI assistant that answers supply planners' questions from a sales database.

## Context
- Data: M5 (Walmart, Kaggle), store CA_1, HOBBIES category, last 365 days.
- Inventory data (stock_on_hand, lead_time_days, safety_stock) is SIMULATED. Always say so in code comments and the README.
- Users are supply planners: they need to know what to act on, not how the code was written.
- Stockout risk: projected stock = stock on hand - average daily demand (last 28 days) x horizon days. At risk if projected stock < safety stock.

## Structure
- src/: load_data.py, tools.py, agent.py
- tests/: pytest tests, one file per module
- data/: raw files, never committed

## Rules
- The agent may only **READ** the database. Never write, update or delete.
- Every new tool gets a pytest test before it is used by the agent.
- Answers start with the point, then the numbers that support it.
- Keep code simple: plain functions, type hints, short docstrings.

## Commands
- Run tests: pytest -q
- Ask the agent: python src/agent.py "Which items are at stockout risk?"