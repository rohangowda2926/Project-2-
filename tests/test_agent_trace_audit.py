import unittest

from agent_trace_audit import evaluate, score_trace, validate_scenario


class TraceAuditTests(unittest.TestCase):
    def setUp(self):
        self.scenario = {
            "id": "sample",
            "steps": [
                {"id": "a", "tool": "read", "args": {"id": 1}, "depends_on": []},
                {"id": "b", "tool": "check", "args": {"id": 1}, "depends_on": ["a"]},
            ],
        }
        self.calls = [
            {"tool": "read", "args": {"id": 1}},
            {"tool": "check", "args": {"id": 1}},
        ]

    def test_perfect_trace(self):
        result = score_trace(self.scenario, self.calls)
        self.assertTrue(result["exact_success"])
        self.assertEqual(result["step_f1"], 1.0)
        self.assertEqual(result["dependency_accuracy"], 1.0)

    def test_wrong_order_is_visible_even_with_full_coverage(self):
        result = score_trace(self.scenario, list(reversed(self.calls)))
        self.assertFalse(result["exact_success"])
        self.assertEqual(result["step_f1"], 1.0)
        self.assertEqual(result["dependency_accuracy"], 0.0)

    def test_extra_call_reduces_precision(self):
        result = score_trace(self.scenario, self.calls + [self.calls[0]])
        self.assertFalse(result["exact_success"])
        self.assertEqual(result["unmatched_call_indices"], [2])
        self.assertEqual(result["unmatched_call_details"], [{"index": 2, "reason": "duplicate_call"}])
        self.assertLess(result["step_precision"], 1.0)

    def test_wrong_arguments_are_not_matched(self):
        result = score_trace(self.scenario, [{"tool": "read", "args": {"id": 2}}])
        self.assertEqual(result["matched_steps"], [])
        self.assertEqual(result["unmatched_call_details"], [{"index": 0, "reason": "wrong_arguments"}])
        self.assertAlmostEqual(result["tool_f1"], 2 / 3, places=4)
        self.assertEqual(result["step_f1"], 0.0)

    def test_unexpected_tool_reason(self):
        result = score_trace(self.scenario, [{"tool": "delete", "args": {}}])
        self.assertEqual(result["unmatched_call_details"],
                         [{"index": 0, "reason": "unexpected_tool"}])

    def test_cycle_is_rejected(self):
        self.scenario["steps"][0]["depends_on"] = ["b"]
        with self.assertRaisesRegex(ValueError, "cycle"):
            validate_scenario(self.scenario)

    def test_trace_ids_must_match(self):
        with self.assertRaisesRegex(ValueError, "trace IDs"):
            evaluate([self.scenario], {"other": self.calls})


if __name__ == "__main__":
    unittest.main()
