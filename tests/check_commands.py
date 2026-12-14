"""Fast scorer checks plus opt-in replay under --godot EXE and/or --dotnet."""

import argparse
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples/command-check.json"
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("command_checker", ROOT / "scripts/check_commands.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
HOSTS = []


def invoke(*args):
    stream = io.StringIO()
    with contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream):
        try:
            status = check.main([str(v) for v in args])
        except SystemExit as exc:
            status = exc.code
    return status, stream.getvalue()


class ReplayTests(unittest.TestCase):
    def test_input_and_answers_are_separate(self):
        data = check.load(EXAMPLE)
        data["turns"][0]["id"] = "answer_must_be_private"
        key = data.pop("expected")
        key["answer_must_be_private"] = key.pop("t01")
        body, labels = check.prepare(data, key)
        self.assertEqual(set(body), {"worlds", "turns"})
        self.assertEqual(labels[0], "inspect/red")
        self.assertNotIn("answer_must_be_private", json.dumps(body))
        self.assertNotIn(labels[0], json.dumps(body))
        self.assertEqual(body["turns"][2], ["pier", "3", "金浮标", "inspect"])
        self.assertEqual(body["worlds"][1]["addresses"], [])

    def test_reject_malformed_data_before_starting_a_host(self):
        for section, values in (
            ("world", {"actor": "wrong/id", "items": [{}] * 129, "addresses": [" no "],
                       "verbs": {"tag": []}, "script": "run.gd"}),
            ("item", {"id": "gold", "generation": 2**53, "verbs": ["fly"], "alignment": 1.1,
                      "distance": True, "horizontal": float("nan"), "player_distance": -1,
                      "label": "x\nx", "names": ["x"] * 17}),
            ("turn", {"id": "t02", "world": "bad", "offeredVerb": "fly", "expected": "none",
                      "text": "\U0001f33f" * 129}),
            ("labels", {"t01": "mark/red", "orphan": "cancel", "t02": "preview"}),
        ):
            for key, value in values.items():
                with self.subTest(section=section, key=key), self.assertRaises(ValueError):
                    data = check.load(EXAMPLE)
                    world = data["worlds"][0]
                    {"world": world, "item": world["items"][0], "turn": data["turns"][0],
                     "labels": data["expected"]}[section][key] = value
                    check.prepare(data)
        with tempfile.TemporaryDirectory() as tmp, patch.object(check, "replay") as replay:
            path = Path(tmp) / "bad.json"
            path.write_text('{"secret_text":0,"secret_text":1}', encoding="utf-8")
            code, log = invoke(path, "--dotnet")
            self.assertEqual(code, 2)
            self.assertNotIn("secret_text", log)
            self.assertEqual(invoke(EXAMPLE, "--dotnet", "--min-route", "nan")[0], 2)
            self.assertEqual(invoke(EXAMPLE, "--dotnet", "--max-differences", 0)[0], 2)
            self.assertEqual(invoke(EXAMPLE, "--dotnet", "--report", path)[0], 2)
            self.assertIn("secret_text", path.read_text("utf-8"))
            replay.assert_not_called()

    def test_driver_order_and_ticket_contract(self):
        turn = ["pier", "1", "a private line", ""]
        row = {"tick": 1, "input": turn, "route": "none", "reason": "dialogue", "verb": "",
               "target": "", "hasToken": False, "canConfirm": False, "ticks": 120}
        raw = {"host": "godot", "frequency": 1_000_000, "setupTicks": 0, "rows": [row]}
        self.assertEqual(check.decode(raw, "godot", [turn]), (["none"], [120]))
        for update in ({"input": turn[::-1]}, {"tick": 2}, {"target": "red"}, {"hasToken": True},
                       {"route": "preview"}, {"ticks": -1}, {"canConfirm": True}):
            with self.assertRaises(ValueError):
                check.decode(dict(raw, rows=[dict(row, **update)]), "godot", [turn])

    def test_scoring_and_empty_denominators(self):
        wanted = ["none", "cancel", "cancel", "inspect/red", "inspect/red", "mark/gold"]
        actual = ["inspect/red", "clarify", "cancel", "inspect/gold", "none", "mark/gold"]
        result = check.score(wanted, actual, [1000, 20, 10, 5, 1, 12])
        self.assertEqual(result["route"], check.ratio(3, 6))
        self.assertEqual(result["pair"], check.ratio(1, 3))
        self.assertEqual(result["exact"], check.ratio(2, 6))
        self.assertEqual(result["cancel_recall"], check.ratio(1, 2))
        self.assertEqual(result["false_previews"], 1)
        self.assertEqual(result["wrong_targets"], 1)
        self.assertEqual(result["latency_us"], {"p50": 10, "p95": 1000, "p99": 1000})
        empty = check.score(["none"], ["none"], [0])
        self.assertIsNone(empty["pair"]["rate"])
        self.assertIsNone(empty["cancel_recall"]["rate"])
        self.assertTrue(check.gates({"godot": empty}, None, {"min_cancel_recall": 0}))
        self.assertTrue(check.gates({"dotnet": result}, None, {"max_p95_us": 999}))

    def test_disagreement_on_target_only(self):
        _, labels = check.prepare(check.load(EXAMPLE))
        altered = ["inspect/gold", *labels[1:]]
        with tempfile.TemporaryDirectory() as tmp, patch.object(check, "replay") as replay:
            report = Path(tmp) / "result.json"
            replay.side_effect = [("test", (rows, [1] * len(rows))) for rows in (labels, altered)]
            code, _ = invoke(EXAMPLE, "--godot", "godot", "--dotnet", "--report", report,
                             "--min-route", 1, "--max-differences", 0)
            self.assertEqual(code, 1)
            result = check.load(report)
            self.assertEqual(result["different_rows"], [1])
            self.assertEqual(result["failures"], ["comparison: --max-differences"])

    def test_installed_hosts(self):
        if not HOSTS:
            self.skipTest("supply --godot EXE and/or --dotnet to exercise real engines")
        with tempfile.TemporaryDirectory() as folder:
            src, key, report = [Path(folder) / name for name in ("input.json", "key.json", "report.json")]
            data = check.load(EXAMPLE)
            labels = data.pop("expected")
            data["turns"].append({"id": "near", "world": "pier", "text": "Mark the nearest buoy."})
            src.write_text(json.dumps(data), "utf-8")
            labels["near"] = "mark/gold"
            key.write_text(json.dumps(labels), "utf-8")
            gates = ["--min-exact", 1, "--max-false-previews", 0, "--max-wrong-targets", 0]
            if "--godot" in HOSTS and "--dotnet" in HOSTS:
                gates += ["--max-differences", 0]
            code, log = invoke(src, "--labels", key, *HOSTS, *gates, "--report", report)
            self.assertEqual(code, 0, log)
            result = check.load(report)
            self.assertTrue(result["hosts"])
            for host in result["hosts"].values():
                self.assertEqual(host["exact"]["rate"], 1)
                self.assertEqual(host["cancel_recall"]["rate"], 1)
            self.assertNotIn("Mark the nearest buoy.", log + report.read_text("utf-8"))
            # Strict mode must ask about the unavailable closest item. Deliberately change
            # two unrelated answers to exercise the CLI's failure status and error report.
            labels.update(near="clarify", t01="inspect/gold", t05="none")
            key.write_text(json.dumps(labels), "utf-8")
            second = report.with_name("strict.json")
            code, log = invoke(src, "--labels", key, *HOSTS, *gates, "--strict-reference", "--report", second)
            self.assertEqual(code, 1, log)
            result = check.load(second)
            for host in result["hosts"].values():
                self.assertEqual([e["row"] for e in host["errors"]], [1, 5])
                self.assertEqual(host["wrong_targets"], 1)
                self.assertEqual(host["false_previews"], 1)
            self.assertIn(result["different_rows"], (None, []))
            self.assertNotIn("金浮标", log + second.read_text("utf-8"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dotnet", action="store_true")
    parser.add_argument("--godot")
    options = parser.parse_args()
    if options.dotnet:
        HOSTS.append("--dotnet")
    if options.godot:
        HOSTS.extend(["--godot", options.godot])
    unittest.main(argv=[sys.argv[0]])
