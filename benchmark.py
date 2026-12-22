"""Generate diagnostic traces for scorer regression checks.

These mutations test the evaluator, not any agent model.
"""

from __future__ import annotations

import argparse
from copy import deepcopy
import json
from pathlib import Path
from typing import Any

from agent_trace_audit import evaluate, validate_scenario


def gold_trace(scenario: dict[str, Any]) -> list[dict[str, Any]]:
    """Produce a stable topological ordering of the scenario's expected calls."""
    validate_scenario(scenario)
    pending = list(scenario["steps"])
    completed: set[str] = set()
    calls: list[dict[str, Any]] = []
    while pending:
        ready = next(
            step for step in pending
            if set(step.get("depends_on", [])) <= completed
        )
        calls.append({"tool": ready["tool"], "args": deepcopy(ready["args"])})
        completed.add(ready["id"])
        pending.remove(ready)
    return calls


def diagnostic_traces(scenario: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    """Make deterministic single-fault mutations, when an edge is available."""
    gold = gold_trace(scenario)
    variants = {
        "gold": deepcopy(gold),
        "missing_last": deepcopy(gold[:-1]),
        "extra_call": deepcopy(gold) + [deepcopy(gold[0])],
        "wrong_arguments": deepcopy(gold),
    }
    variants["wrong_arguments"][0]["args"]["_audit_invalid"] = True

    steps = scenario["steps"]
    first_edge = next(
        ((dep, step["id"]) for step in steps for dep in step.get("depends_on", [])),
        None,
    )
    if first_edge:
        by_id = {step["id"]: step for step in steps}
        parent, child = first_edge
        parent_call = {"tool": by_id[parent]["tool"], "args": by_id[parent]["args"]}
        child_call = {"tool": by_id[child]["tool"], "args": by_id[child]["args"]}
        inverted = deepcopy(gold)
        i, j = inverted.index(parent_call), inverted.index(child_call)
        inverted[i], inverted[j] = inverted[j], inverted[i]
        variants["dependency_inversion"] = inverted
    return variants


def run_diagnostics(scenarios: list[dict[str, Any]]) -> dict[str, Any]:
    """Report each mutation across all applicable scenarios."""
    if not isinstance(scenarios, list) or not scenarios:
        raise ValueError("provide a nonempty scenario list")
    ids = [scenario.get("id") for scenario in scenarios]
    if len(set(ids)) != len(ids):
        raise ValueError("scenario IDs must be unique")
    generated = {scenario["id"]: diagnostic_traces(scenario) for scenario in scenarios}
    names = ("gold", "missing_last", "extra_call", "wrong_arguments",
             "dependency_inversion")
    reports = {}
    for name in names:
        applicable = [scenario for scenario in scenarios if name in generated[scenario["id"]]]
        if applicable:
            traces = {scenario["id"]: generated[scenario["id"]][name] for scenario in applicable}
            report = evaluate(applicable, traces)
            reports[name] = {
                "scenario_count": len(applicable),
                "summary": report["summary"],
                "results": report["results"],
            }
    return {"description": "Scorer diagnostics on synthetic mutations; no model is evaluated",
            "variants": reports}


def main() -> None:
    parser = argparse.ArgumentParser(description="Run synthetic scorer diagnostics")
    parser.add_argument("--scenarios", type=Path, default=Path("examples/scenarios.json"))
    args = parser.parse_args()
    scenarios = json.loads(args.scenarios.read_text(encoding="utf-8"))
    print(json.dumps(run_diagnostics(scenarios), indent=2))


if __name__ == "__main__":
    main()
