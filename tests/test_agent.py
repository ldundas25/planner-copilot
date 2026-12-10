"""Tests for agent.py. The model is faked, so no API key or network is needed."""
import sys
from pathlib import Path
from types import SimpleNamespace as NS

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import agent  # noqa: E402


def _tool_use(name: str, args: dict, id_: str = "t1"):
    block = NS(type="tool_use", name=name, input=args, id=id_)
    return NS(stop_reason="tool_use", content=[block])


def _final(text: str):
    return NS(stop_reason="end_turn", content=[NS(type="text", text=text)])


def test_run_tool_unknown_and_error():
    assert agent.run_tool("nope", {})[1] is True
    content, is_error = agent.run_tool("run_sql", {"query": "DELETE FROM sales"})
    assert is_error and "SELECT" in content


def test_ask_runs_tool_then_answers():
    replies = iter([_tool_use("run_sql", {"query": "SELECT COUNT(*) AS n FROM sales"}), _final("Done.")])
    answer, tools = agent.ask("how many rows?", model_call=lambda m, use_tools=True: next(replies))
    assert answer == "Done."
    assert tools == ["run_sql"]


def test_ask_stops_after_five_tool_rounds():
    calls = []

    def fake(messages, use_tools=True):
        calls.append(use_tools)
        return _tool_use("run_sql", {"query": "SELECT 1"}) if use_tools else _final("Best answer.")

    answer, tools = agent.ask("loop forever", model_call=fake)
    assert answer == "Best answer."
    assert len(tools) == agent.MAX_TOOL_ROUNDS
    assert calls[-1] is False
