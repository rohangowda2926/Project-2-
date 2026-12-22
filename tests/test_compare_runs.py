import unittest

from compare_runs import compare_runs


class CompareRunsTests(unittest.TestCase):
    def setUp(self):
        self.scenarios = [{
            "id": "task",
            "steps": [
                {"id": "read", "tool": "read", "args": {"id": 1}, "depends_on": []},
                {"id": "write", "tool": "write", "args": {"id": 1}, "depends_on": ["read"]},
            ],
        }]
        self.gold = [
            {"tool": "read", "args": {"id": 1}},
            {"tool": "write", "args": {"id": 1}},
        ]

    def test_orders_perfect_run_first(self):
        bad = list(reversed(self.gold))
        report = compare_runs(self.scenarios, {"bad": {"task": bad}, "gold": {"task": self.gold}})
        self.assertEqual([row["run"] for row in report["leaderboard"]], ["gold", "bad"])
        self.assertEqual(report["leaderboard"][0]["exact_success_rate"], 1)
        self.assertEqual(report["leaderboard"][1]["dependency_accuracy"], 0)

    def test_ties_use_name_for_stable_order(self):
        report = compare_runs(self.scenarios, {
            "zeta": {"task": self.gold}, "alpha": {"task": self.gold}
        })
        self.assertEqual([row["run"] for row in report["leaderboard"]], ["alpha", "zeta"])

    def test_missing_scenario_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "trace IDs"):
            compare_runs(self.scenarios, {"incomplete": {}})


if __name__ == "__main__":
    unittest.main()
