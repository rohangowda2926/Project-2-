"""Compare recorded agent traces on the same scenario set."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from agent_trace_audit import evaluate


def compare_runs(
    scenarios: list[dict[str, Any]],
    runs: dict[str, dict[str, list[dict[str, Any]]]],
) -> dict[str, Any]:
    """Score each named run and return a deterministic, transparent ranking."""
    if not isinstance(runs, dict) or not runs:
        raise ValueError("runs must be a nonempty object of named trace maps")
    if any(not isinstance(name, str) or not name.strip() for name in runs):
        raise ValueError("run names must be nonempty strings")

    reports = {name: evaluate(scenarios, traces) for name, traces in runs.items()}
    ranked = sorted(
        reports,
        key=lambda name: (
            -reports[name]["summary"]["exact_success_rate"],
            -reports[name]["summary"]["step_f1"],
            -reports[name]["summary"]["dependency_accuracy"],
            -reports[name]["summary"]["tool_f1"],
            name,
        ),
    )
    return {
        "ranking_rule": "exact_success_rate, step_f1, dependency_accuracy, tool_f1, then name",
        "leaderboard": [
            {"rank": rank, "run": name, **reports[name]["summary"]}
            for rank, name in enumerate(ranked, start=1)
        ],
        "results_by_run": {name: reports[name]["results"] for name in ranked},
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare agent trace runs")
    parser.add_argument("--scenarios", type=Path, required=True)
    parser.add_argument("--runs", type=Path, required=True)
    args = parser.parse_args()
    scenarios = json.loads(args.scenarios.read_text(encoding="utf-8"))
    runs = json.loads(args.runs.read_text(encoding="utf-8"))
    print(json.dumps(compare_runs(scenarios, runs), indent=2))


if __name__ == "__main__":
    main()
