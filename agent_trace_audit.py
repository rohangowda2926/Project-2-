"""Deterministic scoring of tool-use traces against dependency graphs."""

from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
from typing import Any


def _f1(precision: float, recall: float) -> float:
    return 0.0 if precision + recall == 0 else 2 * precision * recall / (precision + recall)


def validate_scenario(scenario: dict[str, Any]) -> None:
    steps = scenario.get("steps")
    if not isinstance(steps, list) or not steps:
        raise ValueError("scenario.steps must be a nonempty list")
    ids = [step.get("id") for step in steps]
    if any(not isinstance(value, str) or not value for value in ids) or len(set(ids)) != len(ids):
        raise ValueError("step IDs must be unique nonempty strings")
    by_id = {step["id"]: step for step in steps}
    for step in steps:
        if not isinstance(step.get("tool"), str) or not step["tool"]:
            raise ValueError("every step needs a tool name")
        if not isinstance(step.get("args"), dict):
            raise ValueError("every step needs an args object")
        deps = step.get("depends_on", [])
        if (not isinstance(deps, list) or any(not isinstance(dep, str) for dep in deps)
                or len(deps) != len(set(deps))):
            raise ValueError("depends_on must be a list of unique IDs")
        if any(dep not in by_id or dep == step["id"] for dep in deps):
            raise ValueError("dependency refers to an unknown or identical step")

    signatures = [(step["tool"], json.dumps(step["args"], sort_keys=True)) for step in steps]
    if len(set(signatures)) != len(signatures):
        raise ValueError("each expected tool/args pair must be unique")

    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(step_id: str) -> None:
        if step_id in visiting:
            raise ValueError("dependency graph contains a cycle")
        if step_id in visited:
            return
        visiting.add(step_id)
        for dep in by_id[step_id].get("depends_on", []):
            visit(dep)
        visiting.remove(step_id)
        visited.add(step_id)

    for step_id in ids:
        visit(step_id)


def score_trace(scenario: dict[str, Any], calls: list[dict[str, Any]]) -> dict[str, Any]:
    """Match exact tool/argument pairs; score coverage, extra calls, and ordering."""
    validate_scenario(scenario)
    if not isinstance(calls, list) or any(
        not isinstance(call, dict)
        or not isinstance(call.get("tool"), str)
        or not isinstance(call.get("args"), dict)
        for call in calls
    ):
        raise ValueError("trace must be a list of calls with tool and args")

    steps = scenario["steps"]
    matched: dict[str, int] = {}
    unmatched_calls: list[int] = []
    unmatched_details: list[dict[str, Any]] = []
    for index, call in enumerate(calls):
        step = next(
            (
                item for item in steps
                if item["id"] not in matched
                and item["tool"] == call["tool"]
                and item["args"] == call["args"]
            ),
            None,
        )
        if step is None:
            unmatched_calls.append(index)
            if any(item["tool"] == call["tool"] and item["args"] == call["args"]
                   for item in steps):
                reason = "duplicate_call"
            elif any(item["tool"] == call["tool"] for item in steps):
                reason = "wrong_arguments"
            else:
                reason = "unexpected_tool"
            unmatched_details.append({"index": index, "reason": reason})
        else:
            matched[step["id"]] = index

    expected_tools = Counter(step["tool"] for step in steps)
    actual_tools = Counter(call["tool"] for call in calls)
    tool_hits = sum((expected_tools & actual_tools).values())
    tool_precision = tool_hits / len(calls) if calls else 0.0
    tool_recall = tool_hits / len(steps)
    precision = len(matched) / len(calls) if calls else 0.0
    recall = len(matched) / len(steps)
    edges = [(dep, step["id"]) for step in steps for dep in step.get("depends_on", [])]
    valid_edges = sum(
        dep in matched and child in matched and matched[dep] < matched[child]
        for dep, child in edges
    )
    order_score = valid_edges / len(edges) if edges else 1.0

    return {
        "scenario_id": scenario.get("id"),
        "exact_success": len(matched) == len(steps) == len(calls) and valid_edges == len(edges),
        "step_precision": round(precision, 4),
        "step_recall": round(recall, 4),
        "step_f1": round(_f1(precision, recall), 4),
        "tool_f1": round(_f1(tool_precision, tool_recall), 4),
        "dependency_accuracy": round(order_score, 4),
        "matched_steps": list(matched),
        "missing_steps": [step["id"] for step in steps if step["id"] not in matched],
        "unmatched_call_indices": unmatched_calls,
        "unmatched_call_details": unmatched_details,
        "valid_dependencies": valid_edges,
        "total_dependencies": len(edges),
    }


def evaluate(scenarios: list[dict[str, Any]], traces: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    if not isinstance(scenarios, list) or not isinstance(traces, dict):
        raise ValueError("expected a scenario list and trace map")
    ids = [scenario.get("id") for scenario in scenarios]
    if any(not isinstance(value, str) or not value for value in ids) or len(set(ids)) != len(ids):
        raise ValueError("scenario IDs must be unique nonempty strings")
    if set(traces) != set(ids):
        raise ValueError("trace IDs must match scenario IDs exactly")
    results = [score_trace(scenario, traces[scenario["id"]]) for scenario in scenarios]
    fields = ("step_f1", "tool_f1", "dependency_accuracy")
    summary = {field: round(sum(row[field] for row in results) / len(results), 4)
               for field in fields} if results else {}
    summary["exact_success_rate"] = (
        round(sum(row["exact_success"] for row in results) / len(results), 4)
        if results else 0.0
    )
    return {"summary": summary, "results": results}


def main() -> None:
    parser = argparse.ArgumentParser(description="Score agent tool-use traces")
    parser.add_argument("--scenarios", type=Path, required=True)
    parser.add_argument("--traces", type=Path, required=True)
    args = parser.parse_args()
    scenarios = json.loads(args.scenarios.read_text(encoding="utf-8"))
    traces = json.loads(args.traces.read_text(encoding="utf-8"))
    print(json.dumps(evaluate(scenarios, traces), indent=2))


if __name__ == "__main__":
    main()
