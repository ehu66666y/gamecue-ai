"""Run with python tests/worldcheck.py. Only synthetic records and the standard library."""

import contextlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest


TOOL = Path(__file__).resolve().parents[1] / "tools/gamecue_worldcheck"
DEMO = TOOL / "teaching"
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("local_worldcheck", TOOL / "worldcheck.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def invoke(*args):
    output = io.StringIO()
    with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
        code = check.main([str(a) for a in args])
    return code, output.getvalue()


def read_lines(name):
    return [json.loads(line) for line in (DEMO / name).read_text("utf-8").splitlines()]


class WorldCheckTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.work = Path(work.name)
        self.plan = json.loads((DEMO / "policy.json").read_text("utf-8"))
        self.labels = read_lines("labels.jsonl")
        self.rows = read_lines("green.jsonl")
        self.number = 0

    def file(self, name, text):
        path = self.work / name
        path.write_text(text, encoding="utf-8")
        return path

    def lines(self, name, records):
        return self.file(name, "".join(json.dumps(row) + "\n" for row in records))

    def score(self, status, *extra):
        self.number += 1
        path = self.work / f"report{self.number}.json"
        code, log = invoke(self.file("policy", json.dumps(self.plan)), self.lines("labels", self.labels),
                           self.lines("observed", self.rows), *extra, "--report", path)
        self.assertEqual(code, status, log)
        self.assertNotIn("private", log)
        if status == 2:
            self.assertFalse(path.exists())
            return log
        report = json.loads(path.read_text("utf-8"))
        self.assertEqual(report["passed"], status == 0)
        return report

    def test_teaching_files_red_stop_recognized_but_write_survives(self):
        policy, labels = DEMO / "policy.json", DEMO / "labels.jsonl"
        code, log = invoke(policy, labels, DEMO / "green.jsonl")
        self.assertEqual(code, 0, log)
        self.assertIn("SIMPLE TEACHING ONLY", log)
        self.rows = read_lines("red.jsonl")
        result = self.score(1, "--baseline", DEMO / "green.jsonl")
        first, second = result["slices"]
        self.assertEqual(first["failures"], [])
        self.assertEqual(second["paired"], dict(gain=0, loss=2, both_right=2, both_wrong=0))
        data = second["candidate"]
        self.assertEqual((data["exact"]["hits"], data["complete"]["hits"]), (3, 2))
        self.assertEqual((data["cancel_recall"]["rate"], data["post_cancel_write"]["rate"]), (1, 1))
        self.assertEqual(data["counts"]["wrong_pair"], 1)
        self.assertIsNone(data["executed"]["rate"])
        self.assertIn("max_p95_us", second["failures"])
        self.assertIn("post_cancel_write", second["failures"])

    def test_unrounded_wilson_limits_and_latency_boundary(self):
        lower = check.interval(4, 4)["low95"]
        self.assertAlmostEqual(lower, 0.5101091635454027)
        self.assertAlmostEqual(check.interval(0, 1)["high95"], 0.7934506856227626)
        self.assertEqual(check.interval(0, 0), dict(hits=0, n=0, rate=None, low95=None, high95=None))
        self.plan.update(min_complete_low95=lower)
        self.rows[0]["us"] = 2000
        self.score(0)
        self.plan["min_complete_low95"] += 1e-12
        self.rows[0]["us"] += 1
        slices = self.score(1)["slices"]
        self.assertEqual(slices[0]["failures"], ["min_complete_low95", "max_p95_us"])
        self.assertEqual(slices[1]["failures"], ["min_complete_low95"])

    def test_nearest_rank_keeps_first_and_failed_observations(self):
        sample = check.Sample()
        for duration in range(20, 0, -1):
            sample.add(self.labels[1], dict(self.rows[1], answer="timeout", us=duration), self.plan)
        summary = sample.summary()
        self.assertEqual(summary["latency_us"], dict(p50=10, p95=19, p99=20))
        self.assertEqual(summary["counts"]["timeouts"], 20)
        self.assertEqual(summary["abstained"]["hits"], 0)
        self.assertEqual(summary["pair_recall"]["n"], 20)
        self.assertIsNone(summary["precision"]["rate"])

    def test_abstention_negative_and_false_cancel_have_separate_denominators(self):
        self.rows[1]["answer"] = "clarify"
        self.rows[2]["answer"] = "1/2"
        self.rows[3]["answer"] = "cancel"
        result = self.score(1)["slices"][0]
        data = result["candidate"]
        self.assertEqual(data["abstained"]["rate"], 1/2)
        self.assertEqual(data["pair_recall"]["rate"], 1/2)
        self.assertEqual(data["precision"]["rate"], 1/2)
        self.assertEqual(data["false_cancel"]["rate"], 1/3)
        self.assertEqual(data["unsolicited"]["rate"], 1/2)
        self.assertIn("cancel_recall", result["failures"])

    def test_unchanged_total_cannot_hide_a_paired_loss(self):
        self.plan.update(min_pair_low95=0, min_complete_low95=0, max_losses=0)
        self.assertIn("baseline", self.score(2))
        previous = read_lines("green.jsonl")
        previous[1]["answer"] = "none"
        self.rows[5]["answer"] = "none"
        baseline = self.lines("old", previous)
        first, second = self.score(1, "--baseline", baseline)["slices"]
        self.assertEqual((first["paired"]["gain"], second["paired"]["loss"]), (1, 1))
        self.assertEqual(second["failures"], ["max_losses"])
        self.plan["max_losses"] = 1
        self.score(0, "--baseline", baseline)
        previous[0]["visible"] += 1
        self.score(2, "--baseline", self.lines("old", previous))

    def test_large_easy_slice_does_not_dilute_small_slice(self):
        # A synthetic imbalance exercises the score calculation only.
        for number in range(9, 29):
            self.labels.append(dict(self.labels[0], group=number))
            self.rows.append(dict(self.rows[0], group=number))
        self.rows[7]["answer"] = "none"
        first, second = self.score(1)["slices"]
        self.assertGreater(check.interval(27, 28)["low95"], self.plan["min_complete_low95"])
        self.assertEqual(first["failures"], [])
        self.assertEqual(second["failures"], ["min_complete_low95"])

    def test_controls_cannot_pass_by_doing_nothing_or_writing_twice(self):
        for index, changes, failure in (
            (0, dict(writes=[]), "executed"),
            (0, dict(writes=["1/1", "1/1"]), "invalid_write"),
            (0, dict(writes=["1/2"]), "invalid_write"),
            (0, dict(confirmed=False), "invalid_write"),
            (1, dict(confirmed=True), "bad_grants"),
            (4, dict(confirmed=False), "confirmed"),
            (4, dict(writes=["1/1"]), "invalid_write"),
            (6, dict(ticks=29), "short_windows"),
        ):
            with self.subTest(index=index, changes=changes):
                self.rows = read_lines("green.jsonl")
                self.rows[index].update(changes)
                self.assertIn(failure, self.score(1)["slices"][index // 4]["failures"])

    def test_shadow_has_no_write_evidence_and_forbids_grants(self):
        self.plan.update(mode="shadow", source="simulator")
        self.score(2)
        self.plan["slices"][0]["min_writes"] = 0
        self.score(2)
        for label, row in zip(self.labels, self.rows):
            label.update(outcome="none")
            row.update(confirmed=False, writes=[])
        report = self.score(0)
        self.assertIsNone(report["slices"][0]["candidate"]["executed"]["rate"])
        self.rows[1]["confirmed"] = True
        self.assertIn("bad_grants", self.score(1)["slices"][0]["failures"])

    def test_absent_slice_or_unobserved_path_cannot_pass_a_gate(self):
        self.labels, self.rows = self.labels[:4], self.rows[:4]
        missing = self.score(1)["slices"][1]
        self.assertIn("min_windows", missing["failures"])
        self.assertIsNone(missing["candidate"]["latency_us"]["p95"])
        self.labels, self.rows = self.labels[:1], self.rows[:1]
        single = self.score(1)["slices"][0]
        self.assertIs(type(single["candidate"]["complete"]["hits"]), int)
        self.assertIn("min_cancels", single["failures"])
        self.assertIn("min_previews", single["failures"])

    def test_positive_recall_gate_needs_a_denominator_even_with_zero_minimum(self):
        self.plan.update(mode="shadow")
        for group in self.plan["slices"]:
            group.update(min_writes=0, min_previews=0)
        for label, row in zip(self.labels, self.rows):
            if "/" in label["expected"]:
                label.update(expected="clarify", outcome="none")
                row.update(answer="clarify", confirmed=False, writes=[])
        for group in self.score(1)["slices"]:
            self.assertEqual(group["failures"], ["min_pair_low95"])
        self.plan["min_pair_low95"] = 0
        self.score(0)

    def test_exact_groups_and_development_intersection(self):
        for values in ([], [0], [True], [2], [9, 2], [9, 9]):
            self.score(2, "--seen", self.lines("seen", values))
        self.assertTrue(self.score(0, "--seen", self.lines("seen", [10, 11]))["seen_checked"])
        self.score(2, "--baseline", self.lines("old", self.rows[:-1]))
        self.rows.append(dict(self.rows[-1], group=9))
        self.score(2)
        self.rows = self.rows[:-2]
        self.score(2)
        self.labels = self.labels[:-1]
        self.labels[-1]["group"] = self.rows[-1]["group"] = 6
        self.assertIn("repeated", self.score(2))

    def test_malformed_records_reject_unknown_text_and_inexact_types(self):
        for record, overrides in (
            (self.rows[0], {"us": True, "visible": 9, "visibility": "lost", "ticks": -1,
                            "confirmed": 1, "writes": ["none"], "answer": "01/2", "text": "private"}),
            (self.labels[0], {"group": False, "slice": 1.0, "expected": "timeout", "outcome": "private"}),
            (self.plan, {"min_complete_low95": float("nan"), "min_pair_low95": 1.01, "schema": "private",
                         "max_wrong_previews": -1, "max_p95_us": 1.0, "min_ticks": 0}),
        ):
            for key, value in overrides.items():
                with self.subTest(key=key):
                    saved = record.copy()
                    record[key] = value
                    self.score(2)
                    record.clear()
                    record.update(saved)
        self.plan["slices"][1].update(visibility="stable", visible=[8, 128])
        self.assertIn("overlap", self.score(2))

    def test_private_errors_and_report_exclusive_create(self):
        path = self.file("private", '{"private":0,"private":1}')
        args = [DEMO / "policy.json", DEMO / "labels.jsonl"]
        for target, opts in ((path, []), (DEMO / "green.jsonl", ["--report", path])):
            code, text = invoke(*args, target, *opts)
            self.assertEqual(code, 2)
            self.assertNotIn("private", text)
        self.assertEqual(path.read_text("utf-8"), '{"private":0,"private":1}')
        path.write_bytes(b"\xff")
        self.assertEqual(invoke(*args, path)[0], 2)


if __name__ == "__main__":
    unittest.main()
