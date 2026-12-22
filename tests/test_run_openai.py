import json
from types import SimpleNamespace
import unittest

from run_openai import run_scenario, tool_definitions


class FakeResponses:
    def __init__(self, outputs):
        self.outputs = iter(outputs)
        self.requests = []

    def create(self, **kwargs):
        self.requests.append(kwargs)
        return SimpleNamespace(output=next(self.outputs))


class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.scenario = {
            "id": "test",
            "task": "Read item 1 before checking item 1.",
            "steps": [
                {"id": "read", "tool": "read_item", "args": {"id": 1}, "depends_on": []},
                {"id": "check", "tool": "check_item", "args": {"id": 1}, "depends_on": ["read"]},
            ],
        }

    def fake_client(self, outputs):
        return SimpleNamespace(responses=FakeResponses(outputs))

    def test_schema_hides_gold_values_and_graph(self):
        tools = tool_definitions(self.scenario)
        self.assertEqual(len(tools), 2)
        self.assertTrue(all(tool["strict"] for tool in tools))
        self.assertTrue(all(tool["parameters"]["additionalProperties"] is False for tool in tools))
        self.assertNotIn('"depends_on"', json.dumps(tools))
        self.assertNotIn('"enum"', json.dumps(tools))

    def test_records_order_and_returns_simulated_results(self):
        calls = [
            SimpleNamespace(type="function_call", name="check_item",
                            arguments='{"id": 1}', call_id="c1"),
            SimpleNamespace(type="function_call", name="read_item",
                            arguments='{"id": 1}', call_id="c2"),
        ]
        client = self.fake_client([calls, []])
        result = run_scenario(client, "test-model", self.scenario)
        self.assertEqual(result["run_status"], "completed")
        self.assertFalse(result["score"]["exact_success"])
        self.assertEqual(result["score"]["dependency_accuracy"], 0)
        second_input = client.responses.requests[1]["input"]
        outputs = [item for item in second_input if isinstance(item, dict)
                   and item.get("type") == "function_call_output"]
        self.assertEqual(json.loads(outputs[0]["output"])["status"], "dependency_not_ready")
        self.assertEqual(json.loads(outputs[1]["output"])["status"], "ok")

    def test_valid_multiturn_run_reaches_exact_success(self):
        read = SimpleNamespace(type="function_call", name="read_item",
                               arguments='{"id": 1}', call_id="read-call")
        check = SimpleNamespace(type="function_call", name="check_item",
                                arguments='{"id": 1}', call_id="check-call")
        client = self.fake_client([[read], [check], []])
        result = run_scenario(client, "test-model", self.scenario)
        self.assertTrue(result["score"]["exact_success"])
        self.assertEqual(len(client.responses.requests), 3)
        self.assertTrue(all(request["store"] is False
                            for request in client.responses.requests))

    def test_call_limit_stops_before_batch(self):
        call = SimpleNamespace(type="function_call", name="read_item",
                               arguments='{"id": 1}', call_id="c1")
        client = self.fake_client([[call, call]])
        result = run_scenario(client, "test-model", self.scenario, max_calls=1)
        self.assertEqual(result["run_status"], "call_limit")
        self.assertEqual(result["calls"], [])


if __name__ == "__main__":
    unittest.main()
