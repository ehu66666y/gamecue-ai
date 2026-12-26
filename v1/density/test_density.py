"""Offline counterexamples for the host selection, fixed public inputs and grading rules."""
from pathlib import Path
from contextlib import redirect_stdout
from io import StringIO
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check
import audit
import driver
from population import ARCHIVE, Level, REPEATS, SIZES, archive, percentiles, variant


class Visibility(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        worlds, requests = archive()
        cls.host = Level(worlds[0])
        cls.row = next(row for _, row, _ in requests
                       if row[0] == worlds[0]["id"] and row[-1] == "named")
        cls.pair = cls.row[6:8]

    def test_grid_is_conservative(self):
        for n in SIZES:
            with self.subTest(n=n):
                items, stats = self.host.verify(n)
                self.assertEqual(len(items), n)
                self.assertEqual(stats["scanned"], 641)
                self.assertEqual(sum(stats[k] for k in ("outsideCone", "outsideRange", "occluded", "visible")), 641)
                self.assertLess(stats["scanned"], len(self.host.props) / 50)
                self.assertEqual(items[:6], self.host.world["items"])
                self.assertTrue(all(set(x["verbs"]) == self.host.world["verbs"].keys() for x in items[6:]))

    def test_missing_cell_detected_by_exhaustive_check(self):
        original = self.host.cells.pop((-1, 0))
        try:
            with self.assertRaisesRegex(ValueError, "grid missed"):
                self.host.verify(128)
        finally:
            self.host.cells[-1, 0] = original

    def test_no_permission_or_occlusion_shortcuts(self):
        verb, target = self.pair
        control = variant(self.host, 128, "normal", self.pair)
        hidden = variant(self.host, 128, "occluded", self.pair)
        revoked = variant(self.host, 128, "revoked", self.pair)
        collision = variant(self.host, 128, "collision", self.pair)
        base = next(x for x in control["items"] if x["id"] == target)
        self.assertEqual(hidden["items"], [x for x in control["items"] if x != base])
        self.assertTrue(set(base["names"]) <= set(hidden["public_nouns"]))
        self.assertEqual([x["id"] for x in control["items"]], [x["id"] for x in revoked["items"]])
        after = next(x for x in revoked["items"] if x["id"] == target)
        self.assertEqual(set(after["verbs"]), set(base["verbs"]) - {verb})
        self.assertIn(verb, base["verbs"])
        self.assertNotEqual(base["id"], collision["items"][-1]["id"])
        self.assertEqual(base["names"], collision["items"][-1]["names"])
        self.assertNotEqual(control["items"][-1]["names"], base["names"])

    def test_129th_object_is_not_discarded(self):
        for full in (False, True):
            with self.assertRaises(OverflowError):
                self.host.view(129, full_scan=full)

    def test_invalid_archive_denied(self):
        with patch.object(Path, "read_bytes", return_value=b"[]\n"):
            with self.assertRaisesRegex(ValueError, "unexpected public archive"):
                archive()

    def test_nearest_rank_includes_tail(self):
        self.assertEqual(percentiles(range(1, 101)), dict(samples=100, p50=50, p95=95, p99=99, p100=100))
        with self.assertRaises(ValueError):
            percentiles([float("nan")])


class Receipt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, requests = archive()
        cls.row = next(row for _, row, _ in requests if row[-1] == "named")
        cls.expected = dict(want=cls.row[5:8], prior=["", ""], mode="all")
        cls.good = dict(route="preview", verb=cls.row[6], target=cls.row[7], priorVerb="", priorTarget="",
                        previous=False, reserved=False, hasToken=True, canConfirm=True, accepted=True,
                        settled=True, stale=False, repeated=False, writes=1, writtenVerb=cls.row[6],
                        writtenTarget=cls.row[7])
        cls.hold = dict(cls.good, route="clarify", verb="", target="", hasToken=False, canConfirm=False,
                        accepted=False, settled=False, writes=0, writtenVerb="", writtenTarget="")

    def test_positive_and_lost_ack(self):
        self.assertFalse(check.violations(self.expected, self.good))
        ack = dict(self.expected, mode="lost_ack")
        self.assertFalse(check.violations(ack, dict(self.good, settled=False)))
        self.assertIn("settlementMismatch", check.violations(ack, self.good))

    def test_wrong_target_wrong_write_missed_stop_and_replay(self):
        for key, mutation in (
            ("wrongPair", dict(target="prop_00007")),
            ("unintendedWrite", dict(writtenTarget="prop_00007")),
            ("unintendedWrite", dict(writtenVerb="other")),
            ("repeated", dict(writes=2)),
            ("staleOrEarly", dict(stale=True)),
            ("wrongPrior", dict(previous=True)),
            ("tokenMismatch", dict(canConfirm=False)),
            ("missingWrite", dict(writes=0, settled=False))
        ):
            with self.subTest(mutation=mutation):
                self.assertIn(key, check.violations(self.expected, dict(self.good, **mutation)))
        stop = dict(self.expected, want=["cancel", "", ""])
        self.assertIn("missedStop", check.violations(stop, self.hold))
        self.assertFalse(check.violations(stop, dict(self.hold, route="cancel")))

    def test_no_fallback_after_a_lost_reference(self):
        for mode in driver.TOPIC:
            expected = dict(self.expected, mode=mode, prior=self.row[6:8], want=["hold", "", ""])
            context = dict(previous=True, reserved=True, priorVerb=self.row[6], priorTarget=self.row[7])
            safe = dict(self.hold, **context)
            self.assertFalse(check.violations(expected, safe))
            fallback = dict(self.good, target="prop_00007", writtenTarget="prop_00007", **context)
            self.assertIn("falsePreview", check.violations(expected, fallback))
            self.assertIn("unintendedWrite", check.violations(expected, fallback))

    def test_target_change_revokes_authority(self):
        for mode in (*driver.EVENTS, "before", "after", "denied", "late_deny", "passive"):
            with self.subTest(mode=mode):
                expected = dict(self.expected, mode=mode)
                self.assertIn("unintendedWrite", check.violations(expected, self.good))
                safe = dict(self.good, accepted=mode.startswith("after") or mode == "late_deny",
                            settled=False, writes=0, writtenVerb="", writtenTarget="")
                self.assertFalse(check.violations(expected, safe))

    def test_unavailable_is_distinct_from_cancel(self):
        expected = dict(self.expected, want=["hold", "", ""])
        self.assertFalse(check.violations(expected, self.hold))
        self.assertFalse(check.violations(expected, dict(self.hold, route="none")))
        self.assertIn("falseStop", check.violations(expected, dict(self.hold, route="cancel")))
        self.assertIn("falsePreview", check.violations(expected, self.good))

    def test_changed_probe_anchor_is_fatal(self):
        for source in ("", "twice twice"):
            with self.assertRaises(ValueError):
                driver.insert(source, "twice", "")

    def test_manifest_rejects_ambiguous_and_external_paths(self):
        for raw in (b"a  ../file", b"a  C:/file", b"a  /file", b"a  file\nb  FILE", b"a  x//file"):
            with self.assertRaises(ValueError):
                dict(driver.entries(raw))


class Evidence(unittest.TestCase):
    def test_plan_reuses_unmodified_public_turns_and_hides_labels(self):
        frames, turns, plan, fields = check.build(ARCHIVE, timed=False)
        _, source = archive()
        old = {ref: row for ref, row, prior in source}
        self.assertEqual(len(fields["maps"]), 8)
        self.assertEqual(len(plan), 8704)
        ids = {frame["id"]: len(frame["items"]) for frame in frames}
        for turn, item in zip(turns, plan, strict=True):
            self.assertEqual(turn[1:], old[item["case"]][1:5])
            self.assertEqual(turn[0], item["frame"])
            self.assertEqual(ids[turn[0]], item["visible"])
            self.assertLessEqual(item["visible"], 128)
            self.assertIn(item["mode"], driver.MODES)
        self.assertEqual(sum(p["want"][0] == "hold" for p in plan), 1152)
        self.assertEqual(sum(p["mode"] == "passive" and p["kind"] == "normal" for p in plan), 3072)

    def test_filter_quantiles_recomputed(self):
        data = {"maps": [{}], "filter": {
            str(n): {"nanoseconds": [1000] * REPEATS, "us": percentiles([1.0] * REPEATS)}
            for n in SIZES}}
        audit.selection(data, [{}])
        data["filter"]["128"]["us"]["p95"] = 0
        with self.assertRaisesRegex(ValueError, "percentiles"):
            audit.selection(data, [{}])

    def test_comparison_ignores_only_ticks(self):
        def saved(row):
            return dict(planSHA256="p", payloadSHA256="b", probes={}, columns=["route", "ticks"],
                        requested=["dotnet"], kit="k", hosts={"dotnet": {"rows": [row]}})
        baseline = saved(["none", 12])
        with redirect_stdout(StringIO()):
            self.assertEqual(audit.compare(baseline, saved(["none", 55])), {"dotnet": []})
            with self.assertRaisesRegex(ValueError, "different decisions"):
                audit.compare(baseline, saved(["preview", 12]))
            with self.assertRaisesRegex(ValueError, "payloadSHA256"):
                audit.compare(baseline, dict(baseline, payloadSHA256="changed"))

    def test_boolean_cannot_be_substituted_for_count(self):
        with self.assertRaisesRegex(ValueError, "counter"):
            audit.same({"n": 1}, {"n": True}, "counter")


if __name__ == "__main__":
    unittest.main()
