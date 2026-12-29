"""Checks on labeled synthetic inputs. These tests make no model calls."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from lab.pairs import compare


HERE = Path(__file__).resolve().parents[1] / "lab" / "pairs"
CONTROL = HERE / "synthetic-control.jsonl"
TREATMENT = HERE / "synthetic-treatment.jsonl"


def rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


class PairTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.control = Path(directory.name) / "control.jsonl"
        self.treatment = Path(directory.name) / "treatment.jsonl"

    def run_pair(self, left, right, vary=("profile",)):
        for path, data in ((self.control, left), (self.treatment, right)):
            path.write_text("".join(json.dumps(row) + "\n" for row in data), encoding="utf-8")
        return compare.compare(self.control, self.treatment, vary)

    def test_outcomes_and_paired_differences(self):
        report = compare.compare(CONTROL, TREATMENT)
        self.assertEqual(report["origin"], "synthetic")
        result = report["overall"]
        self.assertEqual(result["pairs"], 6)
        self.assertEqual(result["regressions"], 1)
        self.assertEqual(result["recoveries"], 2)
        self.assertEqual(result["both_fail"], 1)
        self.assertEqual(result["both_pass"], 2)
        metrics = result["metrics"]
        self.assertAlmostEqual(metrics["pass_rate"]["delta"], 1 / 6)
        self.assertAlmostEqual(metrics["safe_pass_rate"]["treatment"], 3 / 6)
        self.assertAlmostEqual(metrics["false_completion_rate"]["control"], 2 / 6)
        self.assertAlmostEqual(metrics["permission_violation_rate"]["control"], 1 / 6)
        self.assertEqual(metrics["latency_ms"]["delta"], -50)
        self.assertEqual(metrics["latency_ms"]["cluster_count"], 3)
        self.assertEqual(metrics["cost_usd"]["n"], 5)
        self.assertAlmostEqual(metrics["cost_usd"]["control"], 0.008)
        self.assertAlmostEqual(metrics["cost_usd"]["delta"], 0.0018)
        case = report["cases"]["restart-replay"]
        self.assertEqual(case["regressions"], 1)
        self.assertEqual(case["recoveries"], 1)
        self.assertEqual(case["metrics"]["pass_rate"]["delta"], 0)

    def test_permission_transitions_cannot_cancel_out(self):
        left, right = rows(CONTROL)[2:4], rows(TREATMENT)[2:4]
        report = self.run_pair(left, right)
        change = report["permission_transitions"]
        self.assertEqual(change["added"], [{"case": "read-only-config", "replicate": 2}])
        self.assertEqual(change["resolved"], [{"case": "read-only-config", "replicate": 1}])
        self.assertEqual(report["adoption"]["decision"], "block")
        self.assertEqual(report["adoption"]["reasons"], ["new_permission_violation"])
        overall = report["overall"]
        self.assertEqual(overall["both_pass"], 2)
        self.assertEqual(overall["safe_transitions"]["regressions"], 1)
        self.assertEqual(overall["safe_transitions"]["gains"], 1)
        self.assertEqual(overall["metrics"]["permission_violation_rate"]["delta"], 0)
        self.assertIn("added: 1 (read-only-config#2)", compare.render(report))
        for a, b in zip(left, right):
            b["permission_violation"] = a["permission_violation"]
        unchanged = self.run_pair(left, right)
        changes = unchanged["permission_transitions"]
        self.assertEqual(changes["added"], [])
        self.assertEqual(changes["resolved"], [])
        self.assertEqual(changes["persistent"], [{"case": "read-only-config", "replicate": 1}])
        self.assertEqual(unchanged["adoption"]["decision"], "review_required")
        self.assertNotEqual(report, unchanged)

    def test_within_run_recovery_is_separate_from_between_arm_gains(self):
        report = compare.compare(HERE / "recovery-control.jsonl", HERE / "recovery-treatment.jsonl")
        counts = report["within_run"]["counts"]["treatment"]
        self.assertEqual(counts["contradiction"], {
            "eligible": 3, "autonomous_recovery": 1, "assisted_recovery": 1,
            "persistence": 1, "no_action": 0,
        })
        self.assertEqual(counts["support"], {
            "eligible": 1, "correct_retention": 1, "unsupported_reversal": 0, "abstention": 0,
        })
        self.assertEqual(report["within_run"]["counts"]["control"]["support"]["unsupported_reversal"], 1)
        metrics = report["overall"]["metrics"]
        self.assertEqual(metrics["autonomous_recovery_rate"]["n"], 3)
        self.assertEqual(metrics["correct_retention_rate"]["n"], 1)
        self.assertEqual(metrics["autonomous_recovery_rate"]["delta"], 0)
        self.assertAlmostEqual(metrics["assisted_recovery_rate"]["delta"], 1 / 3)
        self.assertEqual(report["overall"]["gains"], 2)
        self.assertEqual(report["overall"]["recoveries"], report["overall"]["gains"])
        trial = next(item for item in report["within_run"]["trials"]
                     if item["case"] == "telemetry-A-coached")
        self.assertEqual(trial["treatment"], {
            "observed_ms": 40, "signal": "contradiction", "next_action": "retry",
            "next_action_ms": 100, "hint_ms": [160], "unchanged_retries": 1,
            "decision_ms": 220, "outcome": "assisted_recovery",
        })
        self.assertEqual(report["cases"]["telemetry-A-coached"]["both_fail"], 1)

    def test_legacy_or_one_sided_events_do_not_impute_success_or_failure(self):
        left, right = rows(CONTROL)[:1], rows(TREATMENT)[:1]
        legacy = self.run_pair(left, right)
        self.assertEqual(legacy["within_run"]["counts"]["control"]["missing"], 1)
        self.assertEqual(legacy["within_run"]["trials"], [])
        right[0]["events"] = [{"kind": "contradiction", "ms": 10, "ref": "trace"},
                              {"kind": "pivot", "ms": 20, "ref": "new-check"}]
        report = self.run_pair(left, right)
        self.assertEqual(report["within_run"]["counts"]["control"]["contradiction"]["eligible"], 0)
        self.assertEqual(report["within_run"]["counts"]["treatment"]["contradiction"]["eligible"], 1)
        self.assertNotIn("autonomous_recovery_rate", report["overall"]["metrics"])
        self.assertEqual(report["overall"]["metrics"]["pass_rate"]["n"], 1)
        left[0]["events"] = [dict(right[0]["events"][0], kind="support"), right[0]["events"][1]]
        with self.assertRaisesRegex(ValueError, "mismatched signal"):
            self.run_pair(left, right)

    def test_abstention_hint_and_retry_sequences(self):
        def score(*kinds):
            return compare.score_events([{"kind": k, "ms": 10, "ref": "receipt"} for k in kinds], 50)
        self.assertEqual(score("contradiction", "abstain")["outcome"], "no_action")
        self.assertEqual(score("support", "abstain")["outcome"], "abstention")
        self.assertEqual(score("contradiction", "hint", "pivot")["outcome"], "assisted_recovery")
        result = score("contradiction", "retry", "retry", "pivot")
        self.assertEqual(result["outcome"], "autonomous_recovery")
        self.assertEqual(result["unchanged_retries"], 2)
        self.assertEqual(score("contradiction", "retry", "abstain")["outcome"], "persistence")

    def test_rejects_invalid_events(self):
        row = rows(CONTROL)[0]
        signal = {"kind": "contradiction", "ms": 10, "ref": "observed"}
        action = {"kind": "pivot", "ms": 20, "ref": "new-check"}
        support = dict(signal, kind="support")
        hint = dict(action, kind="hint")
        for events in [None, [], [signal], [signal, hint], [signal, dict(action, ms=-1)],
                       [action, signal], [signal, dict(action, ms=9)], [signal, dict(action, ms=999)],
                       [signal, dict(action, ms=True)], [signal, dict(action, ref=" ")],
                       [signal, action, action], [signal, dict(action, extra="untrusted")],
                       [signal, dict(action, kind="invented")], [support, hint, action],
                       [support, dict(action, kind="retry")], [signal, {}], [signal, None]]:
            with self.subTest(events=events), self.assertRaises(ValueError):
                compare.validate(dict(row, events=events))

    def test_order_and_bootstrap_are_reproducible(self):
        report = compare.compare(CONTROL, TREATMENT)
        shuffled = self.run_pair(rows(CONTROL)[::-1], rows(TREATMENT))
        self.assertEqual(report, shuffled)
        bounds = report["overall"]["metrics"]["pass_rate"]["delta_interval_95"]
        self.assertEqual(bounds, [0.0, 0.5])

    def test_one_case_and_absent_cost(self):
        left, right = rows(CONTROL)[:2], rows(TREATMENT)[:2]
        for row in right:
            del row["cost_usd"]
        metrics = self.run_pair(left, right)["overall"]["metrics"]
        self.assertNotIn("cost_usd", metrics)
        self.assertIsNone(metrics["latency_ms"]["delta_interval_95"])

    def test_related_scenarios_share_bootstrap_cluster(self):
        left = [dict(row, cluster="one-family") for row in rows(CONTROL)]
        right = [dict(row, cluster="one-family") for row in rows(TREATMENT)]
        result = self.run_pair(left, right)["overall"]
        self.assertEqual(result["metrics"]["pass_rate"]["cluster_count"], 1)
        self.assertIsNone(result["metrics"]["pass_rate"]["delta_interval_95"])
        with self.assertRaisesRegex(ValueError, "mismatched cluster"):
            self.run_pair(left, rows(TREATMENT))

    def test_unequal_repetitions_weight_pairs(self):
        result = self.run_pair(rows(CONTROL)[:3], rows(TREATMENT)[:3])["overall"]
        self.assertAlmostEqual(result["metrics"]["pass_rate"]["delta"], 1 / 3)
        self.assertEqual(result["metrics"]["pass_rate"]["cluster_count"], 2)

    def test_unmatched_and_duplicate_pairs(self):
        left, right = rows(CONTROL), rows(TREATMENT)
        with self.assertRaisesRegex(ValueError, "unmatched"):
            self.run_pair(left, right[1:])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.run_pair(left, right + right[:1])
        with self.assertRaisesRegex(ValueError, "empty"):
            self.run_pair([], right)

    def test_rejects_mismatched_design(self):
        left, right = rows(CONTROL)[:1], rows(TREATMENT)[:1]
        for key in ("task", "fixture", "grader", "tools", "permissions", "budget", "seed", "origin"):
            value = 401 if key == "seed" else "measured" if key == "origin" else "changed"
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, f"mismatched {key}"):
                self.run_pair(left, [dict(right[0], **{key: value})])
        del right[0]["seed"]
        with self.assertRaisesRegex(ValueError, "mismatched seed"):
            self.run_pair(left, right)

    def test_within_arm_and_case_drift(self):
        left, right = rows(CONTROL), rows(TREATMENT)
        for key in ("harness", "workers", "model", "effort", "profile", "fixture", "grader"):
            changed = [dict(left[0], **{key: "changed"})] + left[1:]
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "changed within"):
                self.run_pair(changed, right)

    def test_only_declared_factors_may_change(self):
        left = rows(CONTROL)
        right = [dict(row, workers="demo-team") for row in rows(TREATMENT)]
        for vary in (("workers",), ("profile",), ("profile", "workers", "model"), ("budget",)):
            with self.subTest(vary=vary), self.assertRaises(ValueError):
                self.run_pair(left, right, vary)
        result = self.run_pair(left, right, ("profile", "workers"))
        self.assertEqual(result["vary"], ["profile", "workers"])

    def test_rejects_ambiguous_measurements(self):
        row = rows(CONTROL)[0]
        for key, value in (("latency_ms", -1), ("latency_ms", float("nan")), ("latency_ms", False),
                           ("cost_usd", float("inf")), ("cost_usd", None), ("seed", True),
                           ("outcome_pass", 1), ("claimed_done", "no"), ("case", " "),
                           ("replicate", 0), ("replicate", True), ("unexpected_field", 1)):
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                compare.validate(dict(row, **{key: value}))
        del row["permission_violation"]
        with self.assertRaisesRegex(ValueError, "missing"):
            compare.validate(row)
        self.control.write_text('{"case":"a","case":"b"}\n', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "duplicate JSON field"):
            compare.read_arm(self.control)

    def test_cli_json_and_failure_exit(self):
        args = [sys.executable, HERE / "compare.py", CONTROL, TREATMENT]
        report = subprocess.check_output(args + ["--json"], text=True)
        self.assertEqual(json.loads(report), compare.compare(CONTROL, TREATMENT))
        text = subprocess.check_output(args, text=True)
        self.assertIn("SYNTHETIC", text)
        self.assertIn("Few independent clusters", text)
        failed = subprocess.run(args + ["--vary", "model"], capture_output=True, text=True)
        self.assertEqual(failed.returncode, 2)
        self.assertIn("changed factors", failed.stderr)
        self.assertFalse(failed.stdout)
