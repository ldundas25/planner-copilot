"""Planner Copilot agent: answers supply planners' questions using read-only tools.

NOTE: inventory values (stock_on_hand, lead_time_days, safety_stock) are SIMULATED.
The agent may only READ the database (see tools.py).

Usage: python src/agent.py "Which items are at stockout risk?"
"""
import json
import sys
from pathlib import Path
from typing import Callable

import anthropic
from dotenv import load_dotenv

from tools import run_sql, stockout_risk

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

MODEL = "claude-haiku-5-5"  # small, cheap Claude model
MAX_TOKENS = 4096
MAX_TOOL_ROUNDS = 5

SYSTEM_PROMPT = (
    "You are an assistant for supply planners. "
    "Start every answer with the point in one sentence, then give the numbers that support it. "
    "Inventory data (stock on hand, lead time, safety stock) is SIMULATED: say so whenever "
    "your numbers rely on it. "
    "You can only read data. Refuse any request to change, add or delete data, "
    "and say that you are read-only."
)

TOOLS = [
    {
        "name": "run_sql",
        "description": (
            "Run one read-only SQLite SELECT query and return up to 200 rows as a list of objects. "
            "Only a single SELECT is allowed; anything else is rejected. "
            "Data: Walmart M5 sales, store CA_1, HOBBIES category, last 365 days "
            "(2015-05-24 to 2016-05-22). Tables:\n"
            "- sales(item_id TEXT, date TEXT 'YYYY-MM-DD', units_sold INTEGER, sell_price REAL): "
            "one row per item per day.\n"
            "- inventory(item_id TEXT, stock_on_hand INTEGER, lead_time_days INTEGER, "
            "safety_stock INTEGER): one row per item. These values are SIMULATED, not real."
        ),
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "A single SQLite SELECT statement."}},
            "required": ["query"],
        },
    },
    {
        "name": "stockout_risk",
        "description": (
            "List items likely to fall below safety stock within a planning horizon, worst first. "
            "Rule: demand = average daily units sold over the last 28 days, where each day is "
            "capped at 5 times the item's normal average (so one-off spikes don't distort it). "
            "Projected stock = stock on hand - demand x horizon days x (1 + service_buffer). "
            "An item is at risk if projected stock is below its safety stock. "
            "service_buffer is an adjustable safety margin (default 0.10 = 10%). "
            "Returns per item: stock_on_hand, demand, projected_stock, safety_stock, shortfall, "
            "capped_days (days where a spike was capped). Inventory values are SIMULATED."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "horizon_weeks": {
                    "type": "integer",
                    "description": "Weeks to look ahead, 1 to 26. Default 4.",
                },
                "service_buffer": {
                    "type": "number",
                    "description": "Safety margin on demand, 0 to 1. Default 0.10 (10%).",
                },
            },
        },
    },
]

TOOL_FUNCTIONS: dict[str, Callable[..., list[dict]]] = {
    "run_sql": run_sql,
    "stockout_risk": stockout_risk,
}


def call_model(messages: list[dict], use_tools: bool = True):
    """Send the conversation to the LLM and return its response.

    This is the only place that talks to the LLM provider; swap it to change provider.
    """
    client = anthropic.Anthropic()
    extra = {"tools": TOOLS} if use_tools else {"tools": TOOLS, "tool_choice": {"type": "none"}}
    return client.messages.create(
        model=MODEL,
        max_tokens=MAX_TOKENS,
        system=SYSTEM_PROMPT,
        messages=messages,
        **extra,
    )


def run_tool(name: str, args: dict) -> tuple[str, bool]:
    """Run one tool. Returns (result as JSON text, is_error)."""
    func = TOOL_FUNCTIONS.get(name)
    if func is None:
        return f"Unknown tool: {name}", True
    try:
        return json.dumps(func(**args), default=str), False
    except Exception as exc:  # report the problem to the model so it can fix its call
        return f"Error: {exc}", True


def _text(response) -> str:
    """Join the text blocks of a response."""
    return "".join(b.text for b in response.content if b.type == "text").strip()


def ask(question: str, model_call: Callable = call_model) -> tuple[str, list[str]]:
    """Answer a question. Returns (final answer, names of tools called, in order)."""
    messages: list[dict] = [{"role": "user", "content": question}]
    tools_called: list[str] = []

    for _ in range(MAX_TOOL_ROUNDS):
        response = model_call(messages)
        if response.stop_reason != "tool_use":
            return _text(response) or f"No answer (stop reason: {response.stop_reason}).", tools_called

        messages.append({"role": "assistant", "content": response.content})
        results = []
        for block in response.content:
            if block.type == "tool_use":
                tools_called.append(block.name)
                content, is_error = run_tool(block.name, block.input)
                results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": content,
                    "is_error": is_error,
                })
        messages.append({"role": "user", "content": results})

    # Tool round limit reached: ask for an answer from what was gathered, no more tools.
    response = model_call(messages, use_tools=False)
    return _text(response) or "No answer within the tool limit.", tools_called


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit('Usage: python src/agent.py "your question"')
    answer, tools_called = ask(" ".join(sys.argv[1:]))
    print(answer)
    print("\nTools called:", ", ".join(tools_called) if tools_called else "none")


if __name__ == "__main__":
    main()
