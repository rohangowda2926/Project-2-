import json
from pathlib import Path
import unittest

from agent_trace_audit import score_trace
from benchmark import diagnostic_traces, gold_trace, run_diagnostics


FIXTURES = Path(__file__).resolve().parents[1] / "examples" / "scenarios.json"


class DiagnosticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scenarios = json.loads(FIXTURES.read_text(encoding="utf-8"))

    def test_gold_traces_are_valid_for_each_scenario(self):
        for scenario in self.scenarios:
            with self.subTest(scenario=scenario["id"]):
                self.assertTrue(score_trace(scenario, gold_trace(scenario))["exact_success"])

    def test_mutations_fail_for_expected_reasons(self):
        for scenario in self.scenarios:
            with self.subTest(scenario=scenario["id"]):
                variants = diagnostic_traces(scenario)
                self.assertLess(score_trace(scenario, variants["missing_last"])["step_recall"], 1)
                self.assertLess(score_trace(scenario, variants["extra_call"])["step_precision"], 1)
                self.assertLess(score_trace(scenario, variants["wrong_arguments"])["step_recall"], 1)
                inverted = score_trace(scenario, variants["dependency_inversion"])
                self.assertEqual(inverted["step_f1"], 1)
                self.assertLess(inverted["dependency_accuracy"], 1)

    def test_summary_separates_gold_from_faults(self):
        report = run_diagnostics(self.scenarios)
        self.assertEqual(report["variants"]["gold"]["summary"]["exact_success_rate"], 1)
        for name in ("missing_last", "extra_call", "wrong_arguments", "dependency_inversion"):
            self.assertEqual(report["variants"][name]["summary"]["exact_success_rate"], 0)


if __name__ == "__main__":
    unittest.main()
