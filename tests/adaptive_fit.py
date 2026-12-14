"""Repeat the 0.7 CPU validation ranking and exercise offline teacher safeguards."""
from argparse import Namespace
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
FIT = ROOT / "tools/gamecue_fit"
sys.path.insert(0, str(FIT))
from data import load_spec, digest
import optimize
from distill import feature_map, fit_one, make_profile, read_json, teacher_request, teacher_rows, vector_request
from optimize import recommend, settings

SPEC = ROOT / "examples/fit/ferry.json"
DATA = ROOT / "examples/adaptive"
ENV, TASKS = load_spec(SPEC)


class TeacherTests(unittest.TestCase):
    def setUp(self):
        self.request = teacher_request(ENV, TASKS)
        self.response = {"schema": 1, "reviewed": True, "batchSha256": self.request["batchSha256"],
                         "probabilities": {
                             key: {r["id"]: {label: 1 / len(t["keys"]) for label in t["keys"]}
                                   for r in t["splits"]["train"]} for key, t in TASKS.items()}}
        self.batch = vector_request(TASKS)
        self.vectors = {"schema": 1, "modelSha256": "1" * 64, "batchSha256": self.batch["batchSha256"],
                        "p95Us": 20, "vectors": [[1, i % 7, i % 5] for i in range(len(self.batch["inputs"]))]}

    def test_training_only_request(self):
        self.assertNotIn('"expected"', json.dumps(self.request))
        for key, task in TASKS.items():
            cases = self.request["tasks"][key]["cases"]
            self.assertEqual([r["id"] for r in cases], [r["id"] for r in task["splits"]["train"]])
            forbidden = {r["id"] for split in ("validation", "test") for r in task["splits"][split]}
            self.assertFalse(forbidden.intersection(r["id"] for r in cases))

    def test_requires_review_and_exact_coverage(self):
        for field, bad in (("reviewed", 1), ("batchSha256", "a" * 64), ("probabilities", {})):
            with self.assertRaises(ValueError):
                teacher_rows(self.request, {**self.response, field: bad})
        task = next(iter(self.response["probabilities"].values()))
        row = next(iter(task.values()))
        for bad in (float("nan"), float("inf"), True, -1, 0.99):
            row[next(iter(row))] = bad
            with self.assertRaises(ValueError):
                teacher_rows(self.request, self.response)
        task["unseen"] = row
        with self.assertRaisesRegex(ValueError, "teacher IDs"):
            teacher_rows(self.request, self.response)

    def test_profile_is_int8_and_learns_from_soft_labels(self):
        soft = teacher_rows(self.request, self.response)
        fitted = fit_one(TASKS, self.batch, self.vectors, soft)
        hard = fit_one(TASKS, self.batch, self.vectors, mix=0)
        self.assertNotEqual(hard[1], fitted[1])
        self.assertEqual(hard[1], fit_one(TASKS, self.batch, self.vectors, soft, mix=0)[1])
        profile = make_profile(TASKS, ENV, [fitted])
        self.assertEqual(profile["models"], [self.vectors["modelSha256"]])
        for t in profile["tasks"].values():
            heads, = t["heads"]
            self.assertEqual(set(heads), {"direct", "gate", "target"})
            for head in heads.values():
                self.assertTrue(all(type(w) is int and -127 <= w <= 127 for row in head["weights"] for w in row))
        with self.assertRaises(ValueError):
            fit_one(TASKS, self.batch, self.vectors, soft, mix=0.6)
        with self.assertRaises(ValueError):
            make_profile(TASKS, ENV, [fitted, fitted])

    def test_invalid_embeddings(self):
        for bad in ([1], [0, 0, 0], [False, 1, 1], [1, float("inf"), 0]):
            self.vectors["vectors"][0] = bad
            with self.assertRaises(ValueError):
                feature_map(self.batch, self.vectors)

    def test_cli_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "out.json"
            cmd = [sys.executable, str(FIT / "distill.py"), "teacher-request", "--spec", str(SPEC), "--out", str(dest)]
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            self.assertEqual(read_json(dest), self.request)
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 2)


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.data = read_json(DATA / "measurements.json")
        self.args = dict(target_fps=60, memory_mib=192, max_load_ms=None, min_accuracy=0.75, max_wrong_active=0)

    def rank(self, **changes):
        return recommend(Namespace(**{**self.args, **changes}), self.data, ENV, TASKS)

    def test_reproduce_validation(self):
        report = self.rank()
        self.assertEqual(report, read_json(DATA / "recommendation.json"))
        self.assertEqual(len(report["candidates"]), 9)
        chosen = report["selected"]
        self.assertEqual((chosen["n"], chosen["correct"], chosen["samples"], chosen["wrongActive"]), (64, 49, 128, 0))
        self.assertTrue(any(r["multiVoteSamples"] for r in report["candidates"]))
        self.assertTrue(any("wrongActive" in r["rejected"] and r["correct"] > 49 for r in report["candidates"]))

    def test_constraints_are_hard(self):
        for limits in ({"target_fps": 240}, {"memory_mib": 64}, {"max_load_ms": 10}, {"min_accuracy": 1}):
            self.assertIsNone(self.rank(**limits)["selected"])
        for c in self.data["candidates"]:
            c["peakRssBytes"] = None
        self.assertIsNone(self.rank()["selected"])
        self.assertIsNotNone(self.rank(memory_mib=None)["selected"])

    def test_repeats_do_not_dilute_a_wrong_action(self):
        self.data["candidates"] = [next(c for c in self.data["candidates"] if c["mix"] == 0)]
        rows = self.data["candidates"][0]["rows"]
        case = next(r for r in rows if r["control"] and r["repeat"] == 2 and r["expected"] == r["fallback"])
        case.update(actual="pier", reason="ok")
        report = self.rank()
        self.assertIsNone(report["selected"])
        self.assertEqual(report["candidates"][0]["wrongActive"], 1)
        self.assertIn("unstable", report["candidates"][0]["rejected"])

    def test_mixed_or_truncated_evidence_fails(self):
        self.data["split"] = "test"
        with self.assertRaises(ValueError):
            self.rank()
        self.data["split"] = "validation"
        self.data["candidates"][0]["rows"].pop()
        with self.assertRaises(ValueError):
            self.rank()

    def test_busy_is_a_failed_deadline_even_when_the_fallback_matches(self):
        saved = next(c for c in self.data["candidates"] if c["mix"] == 0)
        self.data["candidates"] = [saved]
        self.assertIsNotNone(self.rank()["selected"])
        case = next(r for r in saved["rows"] if r["repeat"] == 2 and r["expected"] == r["actual"] == r["fallback"])
        case.update(reason="busy", wallUs=80, workerUs=0, votes=0)
        report = self.rank()
        self.assertIsNone(report["selected"])
        verdict, = report["candidates"]
        self.assertEqual((verdict["busy"], verdict["deadlineMisses"], verdict["samples"]), (1, 1, 128))
        self.assertEqual(verdict["rejected"], ["deadline"])
        for field, value in (("reason", "backendError"), ("votes", 1), ("workerUs", 500), ("actual", "pier")):
            old = case[field]
            case[field] = value
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "Unsafe replay response"):
                self.rank()
            case[field] = old

    def test_probe_can_record_a_busy_worker_but_never_an_active_choice(self):
        task = {"kind": "control", "keys": ["wait", "pier"],
                "contexts": {"en": {}}, "splits": {"validation": [
                    {"id": "case", "language": "en", "input": "go", "expected": "pier"}]}}
        args = Namespace(engine=None, runtime=None, threads=2, repeat=1, mode="review", budget_ms=16)
        with tempfile.TemporaryDirectory() as tmp, patch.object(optimize, "copy_addon", lambda _, dest: dest.mkdir()):
            def capture(chosen, reason):
                with patch.object(optimize, "probe", return_value={"results": [[chosen, reason, 70, 0, 0]]}):
                    return optimize.replay(args, [SPEC], {"guide": task}, {"models": [digest(SPEC)]}, tmp)

            row, = capture("wait", "busy")["rows"]
            self.assertEqual((row["actual"], row["reason"], row["workerUs"]), ("wait", "busy", 0))
            for chosen, reason in (("wait", "backendError"), ("pier", "busy")):
                with self.assertRaisesRegex(ValueError, "Unexpected response"):
                    capture(chosen, reason)

    def test_slot_validation(self):
        args = Namespace(model=[["a", SPEC]], candidate=[["pair", "review", "0.25", "a,a"]])
        with self.assertRaises(ValueError):
            settings(args)

    def test_profile_export_without_requiring_native_libraries(self):
        # Exercise command orchestration, substituting the native process only.
        # These fixture vectors and replay results are deliberately unrelated.
        saved = next(c for c in self.data["candidates"] if c["mix"] == 0)
        batch = vector_request(TASKS)

        def encode(engine, kit, job, scratch):
            self.assertEqual(job["inputs"], batch["inputs"])
            return [[500, [1, i % 4, i % 7], 2] for i, _ in enumerate(job["inputs"])]

        def fixture(engine, game, root):
            job = read_json(game / "job.json")
            self.assertEqual(len(job["inputs"]), 128)
            self.assertNotIn('"expected"', json.dumps(job))
            response = {k: saved[k] for k in ("startupUs", "peakRssBytes", "framesUs")}
            response["results"] = [[r["actual"], r["reason"], r["wallUs"], r["workerUs"], r["votes"]]
                                   for r in saved["rows"]]
            return response

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "run"
            args = ["optimize.py", "--spec", str(SPEC), "--engine", str(FIT / "adaptive_probe.gd"), "--runtime", tmp,
                    "--model", "a", str(SPEC), "--model", "b", str(DATA / "recommendation.json"),
                    "--candidate", "pair", "auto", "0", "a,b", "--out", str(out)]
            with patch.object(sys, "argv", args), patch.object(optimize, "run", encode), \
                    patch.object(optimize, "copy_addon", lambda _, dest: dest.mkdir()), \
                    patch.object(optimize, "probe", fixture):
                self.assertEqual(optimize.command()["selected"], "pair")
                selected = read_json(out / "recommendation.json")["selected"]
                self.assertEqual(selected["profileSha256"], digest(out / selected["profile"]))
                self.assertEqual(selected["models"], read_json(out / "profile.json")["models"])
                self.assertFalse(list(out.rglob("*.gguf")))
                with self.assertRaises(ValueError):
                    optimize.command()


if __name__ == "__main__":
    unittest.main()
