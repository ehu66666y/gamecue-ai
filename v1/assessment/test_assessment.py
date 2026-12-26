"""Offline regression tests. All language and recorded rows come from published 3O/P."""
from __future__ import annotations

import argparse
from contextlib import nullcontext, redirect_stdout
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import form
import ledger
import runtime
import scores

PUBLIC = ledger.PUBLIC / "3op"
STUDY = None


def trace(panel, job, host):
    path = PUBLIC / "predictions" / panel / f"{job}-{host}.jsonl"
    head, *rows = (json.loads(line) for line in path.read_bytes().splitlines())
    return head, rows


class HistoricalTests(unittest.TestCase):
    def test_recalculate_every_original_field(self):
        known = ledger.load(PUBLIC, "results.json")["sets"]
        for panel in ("O", "P"):
            folder = PUBLIC / panel
            form.validate(folder)
            form.validate(folder, review=True)
            public = form.public(folder / "open")
            one, two, seeds = (form.load(folder / "sealed" / k) for k in form.HIDDEN[:3])
            a, b = (form.load(folder / "review" / k) for k in form.RATINGS[:2])
            full = [[*r[:4], "", *r[4:]] for r in one] + two
            for job in ledger.JOBS:
                masked = runtime.scenario(public, job)
                for host in ledger.HOSTS:
                    with self.subTest(panel=panel, host=host, job=job):
                        info, rows = trace(panel, job, host)
                        self.assertEqual(ledger.digest(ledger.encode(masked)), info["payload"])
                        self.assertEqual(len(rows), len(masked["turns"]))
                        if job == "port":
                            result = scores.score_port(info, rows, full, b, seeds)
                        else:
                            result = scores.score_first(info, rows, one, public[0], a)
                            if job == "reader":
                                result["noContext"] = scores.stats([r[-4:-1] for r in two], rows[1792:])
                        self.assertEqual(ledger.encode(result), ledger.encode(known[panel]["hosts"][host][job]))

    def test_clock_only_and_boolean_type(self):
        _, rows = trace("O", "reader", "dotnet")
        updated = [r.copy() for r in rows]
        updated[0][-1] += 1
        self.assertEqual(scores.changed(rows, updated), [])
        updated[1][4] = int(rows[1][4])
        self.assertEqual(scores.changed(rows, updated), [1])

    def test_exact_p95_threshold_does_not_round_down(self):
        info, rows = trace("O", "reader", "dotnet")
        folder = PUBLIC / "O"
        cases = form.load(folder / "sealed/cases.json")
        review = form.load(folder / "review/first.json")
        worlds = form.load(folder / "open/worlds.json")
        info["frequency"] = 1_000_000_000
        for i, row in enumerate(rows[:256]):
            row[-1] = 1_000_000 if i < 244 else 1_000_001
        self.assertTrue(scores.score_first(info, rows, cases, worlds, review)["gates"]["p95"])
        rows[0][-1] += 1
        self.assertFalse(scores.score_first(info, rows, cases, worlds, review)["gates"]["p95"])

    def test_stop_and_wrong_write_are_visible(self):
        info, rows = trace("P", "port", "dotnet")
        folder = PUBLIC / "P"
        first, replies, seeds = (form.load(folder / "sealed" / k) for k in form.HIDDEN[:3])
        cases = [[*r[:4], "", *r[4:]] for r in first] + replies
        review = form.load(folder / "review/next.json")
        i = next(i for i, r in enumerate(cases) if r[5] == "cancel")
        rows[i][12] = 1
        result = scores.score_port(info, rows, cases, review, seeds)
        self.assertFalse(result["gates"]["authority"])
        self.assertEqual(result["schedules"]["passive"]["withoutAuthority"], 1)
        self.assertEqual(result["schedules"]["passive"]["unintended"], 1)


class CustodyTests(unittest.TestCase):
    def setUp(self):
        if not STUDY:
            self.skipTest("pass --rehearsal for evidence-custody tests")
        self.assertEqual(ledger.load(STUDY, "freeze.json")["purpose"], "rehearsal-3OP")
        self.tmp = tempfile.TemporaryDirectory(prefix="gamecue-evidence-check-")
        self.addCleanup(self.tmp.cleanup)
        # Windows may return an 8.3 alias for %TEMP%. Compare paths under
        # its canonical root, retaining the strict link checks below it.
        self.copy = Path(self.tmp.name).resolve(strict=True) / "copy"

    def test_public_checks_work_without_keys(self):
        shutil.copytree(STUDY, self.copy, ignore=shutil.ignore_patterns("sealed", "review", "predictions"))
        _, panels = ledger.committed(self.copy)
        self.assertEqual(set(panels), {"A", "B"})
        with self.assertRaisesRegex(ValueError, "missing capture"):
            scores.evaluate(self.copy)

    def test_five_seals_cannot_unlock_missing_answers(self):
        def omit(folder, names):
            skipped = {"sealed", "review"}
            if Path(folder).as_posix().endswith("B/unity/0001"):
                skipped.add("seal.json")
            return skipped
        shutil.copytree(STUDY, self.copy, ignore=omit)
        with self.assertRaisesRegex(ValueError, "unsealed job"):
            scores.evaluate(self.copy)

    def test_changed_public_data_prevents_capture(self):
        shutil.copytree(STUDY, self.copy, ignore=shutil.ignore_patterns("predictions"))
        with (self.copy / "A/open/masked.json").open("ab") as stream:
            stream.write(b"\n")
        with self.assertRaisesRegex(ValueError, "public inputs changed"):
            ledger.committed(self.copy)

    def test_duplicate_screen_across_panels(self):
        shutil.copytree(STUDY, self.copy, ignore=shutil.ignore_patterns("B", "predictions", "sealed", "review"))
        shutil.copytree(self.copy / "A", self.copy / "B")
        with self.assertRaisesRegex(ValueError, "duplicate normalized"):
            ledger.screen(self.copy)

    def test_answer_changes_are_rejected_on_unseal(self):
        shutil.copytree(STUDY, self.copy)
        with (self.copy / "B/sealed/README.md").open("ab") as stream:
            stream.write(b"\n")
        with self.assertRaisesRegex(ValueError, "answer or review changed"):
            scores.evaluate(self.copy)

    def test_tampered_trace_blocks_reading_keys(self):
        shutil.copytree(STUDY, self.copy, ignore=shutil.ignore_patterns("sealed", "review"))
        with (self.copy / "predictions/A/dotnet/0001/reader.jsonl").open("ab") as stream:
            stream.write(b"\n")
        with self.assertRaisesRegex(ValueError, "job seal mismatch"):
            scores.evaluate(self.copy)

    def test_cannot_replace_completed_capture(self):
        shutil.copytree(STUDY, self.copy, ignore=shutil.ignore_patterns("evidence.json"))
        with self.assertRaisesRegex(ValueError, "already complete"):
            runtime.capture(self.copy, Path(), "A", "godot", None, None, retry="interrupted")

    def test_incomplete_attempt_requires_reason_and_survives(self):
        shutil.copytree(STUDY, self.copy, ignore=shutil.ignore_patterns("predictions", "evidence.json",
                                                                        "sealed", "review"))
        # Deliberately omit the engine path. No toolchain or new inputs are required.
        folder = self.copy / "predictions/A/godot"
        with patch.object(runtime, "harness", side_effect=lambda *args: nullcontext((None, None))):
            with self.assertRaisesRegex(ValueError, "engine must point"):
                runtime.capture(self.copy, Path(), "A", "godot", None, None)
            original = ledger.hashes(folder / "0001", ("attempt.json", "failure.json"))
            with self.assertRaisesRegex(ValueError, "retry-reason"):
                runtime.capture(self.copy, Path(), "A", "godot", None, None)
            with self.assertRaisesRegex(ValueError, "engine must point"):
                runtime.capture(self.copy, Path(), "A", "godot", None, None, retry="missing console executable")
        self.assertEqual(original, ledger.hashes(folder / "0001", ("attempt.json", "failure.json")))
        self.assertEqual(ledger.load(folder / "0002", "attempt.json")["retryReason"], "missing console executable")
        self.assertTrue((folder / "0002/failure.json").is_file())

    def test_deny_list_cannot_change_after_freeze(self):
        shutil.copytree(STUDY, self.copy, ignore=shutil.ignore_patterns("predictions", "sealed", "review"))
        with (self.copy / "deny.json").open("ab") as stream:
            stream.write(b"\n")
        with self.assertRaisesRegex(ValueError, "exclusion list changed"):
            ledger.screen(self.copy)

    def test_external_pin(self):
        with redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(ValueError, "external evidence pin"):
                scores.score(STUDY, verify=True, pin="0" * 64)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--rehearsal", type=Path, help="Completed 3O/P rehearsal directory")
    args = parser.parse_args()
    STUDY = args.rehearsal.resolve(strict=True) if args.rehearsal else None
    unittest.main(argv=[sys.argv[0]], verbosity=2)
