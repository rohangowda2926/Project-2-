"""Optional OpenAI-compatible Responses runner for fictional tool-use tasks.

No real external tool is executed. All responses come from a deterministic
simulator. The scorer remains usable offline without the openai package.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

from agent_trace_audit import score_trace, validate_scenario


def _json_type(value: Any) -> str:
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "number"
    if isinstance(value, str):
        return "string"
    raise ValueError("tool arguments must be scalar JSON values")


def tool_definitions(scenario: dict[str, Any]) -> list[dict[str, Any]]:
    """Expose names and argument shapes, never the expected values or graph."""
    validate_scenario(scenario)
    by_name: dict[str, dict[str, str]] = {}
    for step in scenario["steps"]:
        shape = {key: _json_type(value) for key, value in step["args"].items()}
        name = step["tool"]
        if name in by_name and by_name[name] != shape:
            raise ValueError("a tool must use a consistent argument shape")
        by_name[name] = shape
    return [
        {
            "type": "function",
            "name": name,
            "description": f"Simulated {name.replace('_', ' ')} operation for this task.",
            "strict": True,
            "parameters": {
                "type": "object",
                "properties": {
                    key: {"type": kind, "description": f"{key.replace('_', ' ')} for the task"}
                    for key, kind in shape.items()
                },
                "required": list(shape),
                "additionalProperties": False,
            },
        }
        for name, shape in sorted(by_name.items())
    ]


def _field(item: Any, key: str) -> Any:
    return item.get(key) if isinstance(item, dict) else getattr(item, key)


def run_scenario(
    client: Any,
    model: str,
    scenario: dict[str, Any],
    max_turns: int = 8,
    max_calls: int = 12,
) -> dict[str, Any]:
    """Record a bounded agent run and score its tool calls."""
    validate_scenario(scenario)
    if not isinstance(scenario.get("task"), str) or not scenario["task"].strip():
        raise ValueError("a scenario needs a task prompt for live runs")
    if not model or max_turns < 1 or max_calls < 1:
        raise ValueError("model and positive limits are required")

    tools = tool_definitions(scenario)
    expected = {
        (step["tool"], json.dumps(step["args"], sort_keys=True)): step
        for step in scenario["steps"]
    }
    input_items: list[Any] = [{"role": "user", "content": scenario["task"]}]
    calls: list[dict[str, Any]] = []
    completed: set[str] = set()
    status = "turn_limit"

    for _ in range(max_turns):
        response = client.responses.create(
            model=model,
            instructions=(
                "Complete the user's fictional workflow using the supplied simulated tools. "
                "Check prerequisites before later actions. Do not invent tool outputs. "
                "Stop when the task is complete."
            ),
            input=input_items,
            tools=tools,
            store=False,
        )
        output = list(response.output)
        input_items.extend(output)
        function_calls = [item for item in output if _field(item, "type") == "function_call"]
        if not function_calls:
            status = "completed"
            break

        if len(calls) + len(function_calls) > max_calls:
            status = "call_limit"
            break

        for item in function_calls:
            name = _field(item, "name")
            try:
                arguments = json.loads(_field(item, "arguments"))
                if not isinstance(arguments, dict):
                    raise ValueError("arguments must be an object")
            except (TypeError, ValueError):
                arguments = {"_invalid_json": True}
            calls.append({"tool": name, "args": arguments})
            step = expected.get((name, json.dumps(arguments, sort_keys=True)))
            if step is None:
                result = {"status": "invalid_call"}
            elif step["id"] in completed:
                result = {"status": "duplicate"}
            elif not set(step.get("depends_on", [])) <= completed:
                result = {"status": "dependency_not_ready"}
            else:
                completed.add(step["id"])
                result = {"status": "ok"}
            input_items.append({
                "type": "function_call_output",
                "call_id": _field(item, "call_id"),
                "output": json.dumps(result),
            })
    return {
        "scenario_id": scenario["id"],
        "run_status": status,
        "calls": calls,
        "score": score_trace(scenario, calls),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run fictional tool tasks with a Responses API")
    parser.add_argument("--scenarios", type=Path, default=Path("examples/scenarios.json"))
    parser.add_argument("--provider", choices=("groq", "openai"), default="groq")
    parser.add_argument("--model")
    parser.add_argument("--scenario-id", help="run one scenario first to limit API use")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--max-turns", type=int, default=8)
    parser.add_argument("--max-calls", type=int, default=12)
    args = parser.parse_args()
    key_name = "GROQ_API_KEY" if args.provider == "groq" else "OPENAI_API_KEY"
    api_key = os.environ.get(key_name)
    if not api_key:
        parser.error(f"set {key_name} for the selected provider")
    model = args.model or (
        "openai/gpt-oss-20b" if args.provider == "groq"
        else os.environ.get("OPENAI_MODEL")
    )
    if not model:
        parser.error("pass --model or set OPENAI_MODEL")
    from openai import OpenAI

    scenarios = json.loads(args.scenarios.read_text(encoding="utf-8"))
    if args.scenario_id:
        scenarios = [item for item in scenarios if item.get("id") == args.scenario_id]
        if len(scenarios) != 1:
            parser.error("--scenario-id must match exactly one scenario")
    client = (
        OpenAI(api_key=api_key, base_url="https://api.groq.com/openai/v1")
        if args.provider == "groq" else OpenAI(api_key=api_key)
    )
    results = [
        run_scenario(client, model, scenario, args.max_turns, args.max_calls)
        for scenario in scenarios
    ]
    traces = {row["scenario_id"]: row["calls"] for row in results}
    args.output.write_text(json.dumps(traces, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"provider": args.provider, "model": model, "results": results}, indent=2))


if __name__ == "__main__":
    main()
