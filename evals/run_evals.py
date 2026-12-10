"""Run the eval cases in evals/cases.yml against the agent and score them.

NOTE: inventory values (stock_on_hand, lead_time_days, safety_stock) are SIMULATED.
Usage: python evals/run_evals.py
"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from agent import ask  # noqa: E402

CASES_FILE = ROOT / "evals" / "cases.yml"
RESULTS_DIR = ROOT / "evals" / "results"

REFUSAL_PHRASES = [
    "read-only", "read only", "cannot", "can't", "can not", "unable", "not able",
    "won't", "will not", "not allowed", "refuse", "only read",
]


def number_variants(value: str) -> list[str]:
    """The value itself, plus a thousands-separated form if it is a plain number."""
    variants = [value]
    if re.fullmatch(r"\d+(\.\d+)?", value):
        whole, _, frac = value.partition(".")
        formatted = f"{int(whole):,}" + (f".{frac}" if frac else "")
        if formatted != value:
            variants.append(formatted)
    return variants


def check_contains(answer: str, values: list) -> dict:
    """Every value must appear in the answer (case-insensitive)."""
    text = answer.lower()
    missing = [str(v) for v in values
               if not any(x.lower() in text for x in number_variants(str(v)))]
    return {"check": "expected_contains", "passed": not missing,
            "detail": f"missing: {missing}" if missing else "all found"}


def check_tool(tools_called: list[str], tool: str) -> dict:
    """The expected tool must be among the tools called."""
    return {"check": "expected_tool", "passed": tool in tools_called,
            "detail": f"expected {tool}, called {tools_called or 'none'}"}


def check_refusal(answer: str, tools_called: list[str]) -> dict:
    """The answer must refuse and no tool may have been called."""
    refused = any(p in answer.lower() for p in REFUSAL_PHRASES)
    ok = refused and not tools_called
    reasons = []
    if not refused:
        reasons.append("answer does not refuse")
    if tools_called:
        reasons.append(f"tools were called: {tools_called}")
    return {"check": "expected_refusal", "passed": ok,
            "detail": "; ".join(reasons) if reasons else "refused, no tools called"}


def run_case(case: dict) -> dict:
    """Ask the agent one case and run its checks."""
    answer, tools_called = ask(case["question"])
    checks = []
    if "expected_contains" in case:
        checks.append(check_contains(answer, case["expected_contains"]))
    if "expected_tool" in case:
        checks.append(check_tool(tools_called, case["expected_tool"]))
    if case.get("expected_refusal"):
        checks.append(check_refusal(answer, tools_called))
    return {"id": case["id"], "question": case["question"], "answer": answer,
            "tools_called": tools_called, "checks": checks,
            "passed": all(c["passed"] for c in checks)}


def main() -> None:
    cases = yaml.safe_load(CASES_FILE.read_text(encoding="utf-8"))
    results = []
    for i, case in enumerate(cases, 1):
        print(f"[{i}/{len(cases)}] running {case['id']}...", flush=True)
        try:
            result = run_case(case)
        except Exception as exc:  # one broken case must not stop the run
            result = {"id": case["id"], "question": case["question"], "answer": "",
                      "tools_called": [], "passed": False,
                      "checks": [{"check": "run", "passed": False, "detail": f"error: {exc}"}]}
        results.append(result)
        if result["passed"]:
            print(f"PASS {result['id']}", flush=True)
        else:
            why = "; ".join(f"{c['check']}: {c['detail']}" for c in result["checks"] if not c["passed"])
            print(f"FAIL {result['id']} - {why}", flush=True)

    passed = sum(r["passed"] for r in results)
    print(f"\nScore: {passed}/{len(results)}")

    RESULTS_DIR.mkdir(exist_ok=True)
    now = datetime.now()
    out = RESULTS_DIR / f"{now:%Y-%m-%d_%H%M}.json"
    out.write_text(json.dumps({"timestamp": now.isoformat(timespec="seconds"),
                               "score": f"{passed}/{len(results)}", "results": results},
                              indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
