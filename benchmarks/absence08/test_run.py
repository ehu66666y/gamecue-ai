"""Synthetic checks only. No engine, answer file or benchmark panel required."""

import json
from pathlib import Path
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import run as experiment  # noqa: E402


def decision(tick, route, target=""):
    preview = route == "preview"
    return {"tick": tick, "route": route, "reason": "name" if preview else "",
            "verb": "open" if preview else "", "target": target,
            "hasToken": preview, "canConfirm": preview}


def example():
    world = {"id": "hall", "actor": "guide",
             "items": [{"id": f"x{i}", "distance": 1 + i} for i in range(6)]}
    groups = ("named", "offered", "repair", "spatial", "ambiguous", "cancel", "report", "aside")
    cases = []
    for i, group in enumerate(groups):
        route = experiment.REFERENCE[group]
        cases.append(["hall", "en", f"utterance {i}", "open" if i == 1 else "", route,
                      "open" if i < 4 else "", f"x{i}" if i < 4 else "", group])
    rows = []
    for view in range(7):
        for case, c in enumerate(cases, 1):
            route, target = c[4], c[6]
            if (case, view) in ((1, 1), (3, 3)):
                route, target = "preview", "x1"
            elif (case, view) in ((1, 2), (2, 2), (3, 0)):
                route, target = "clarify", ""
            elif (case, view) in ((4, 4), (7, 0)) or (case == 5 and view):
                route, target = "preview", "x0" if view != 1 else "x1"
            rows.append(decision(len(rows) + 1, route, target))
    return {"hall": world}, cases, rows


class AbsenceTests(unittest.TestCase):
    def test_projection_preserves_input_order_and_removes_only_one_object(self):
        worlds, cases, _ = example()
        turns = [c[:4] for c in cases]
        before = json.dumps([worlds, turns])
        body, queries = experiment.expand(worlds, turns)
        data = json.loads(body)
        self.assertEqual(before, json.dumps([worlds, turns]))
        self.assertEqual(queries, data["turns"])
        self.assertEqual(7 * len(turns), len(queries))
        self.assertEqual(7, len(data["worlds"]))
        for view, room in enumerate(data["worlds"]):
            original = worlds["hall"]["items"]
            self.assertEqual(room["items"], original[:view - 1] + original[view:] if view else original)
            for i, q in enumerate(turns):
                self.assertEqual(queries[view * len(turns) + i], [room["id"], *q[1:]])

    def test_replacement_and_retention_have_different_denominators(self):
        report = experiment.summarize_host(*example())
        full, gone, kept = (report[k] for k in ("full", "targetRemoved", "otherRemoved"))
        self.assertEqual(full["exact"], experiment.rate(6, 8))
        self.assertEqual(full["wrongPreview"], experiment.rate(1, 4))
        self.assertEqual(full["falsePreviewIds"], [7])
        self.assertEqual(gone["replacement"], experiment.rate(2, 3))
        self.assertEqual(gone["replacementIds"], [1, 3])
        self.assertEqual(gone["replacementReasons"], {"name": 2})
        self.assertEqual(gone["whenIntactExact"], experiment.rate(1, 2))
        self.assertEqual(kept["exact"], experiment.rate(14, 15))
        self.assertEqual(kept["retained"], experiment.rate(9, 10))
        self.assertEqual([(p["case"], p["view"], p["tick"]) for p in kept["regressions"]], [(1, 2, 17)])

    def test_spatial_and_ambiguous_removals_are_descriptive(self):
        report = experiment.summarize_host(*example())
        unscored = report["unscored"]
        self.assertEqual(unscored["spatialOriginalTargetGone"]["routes"], {"preview": 1})
        self.assertEqual(unscored["spatialOriginalTargetPresent"]["n"], 5)
        self.assertEqual(unscored["ambiguousAfterRemoval"]["routes"], {"preview": 6})
        self.assertEqual(report["targetRemoved"]["replacementIds"], [1, 3])
        self.assertEqual(report["removedCancelRecall"], experiment.rate(6, 6))

    def test_invisible_target_or_payload_without_preview_is_flagged(self):
        worlds, cases, rows = example()
        rows[8] = decision(9, "preview", "x0")     # Removed ID can never be a visible substitute.
        rows[5]["hasToken"] = True                 # A cancel with a token is not a clean withdrawal.
        report = experiment.summarize_host(worlds, cases, rows)
        self.assertEqual(report["targetRemoved"]["otherAttemptIds"], [1])
        self.assertEqual(report["targetRemoved"]["replacementIds"], [3])
        self.assertEqual(report["full"]["missedCancelIds"], [6])
        self.assertEqual(report["full"]["falsePreviewIds"], [6, 7])

    def test_strict_ask_without_confirmation(self):
        drivers = {Path(k).suffix: v for k, v in experiment.strict_drivers().items()}
        self.assertIn(b"strictReference: true", drivers[".cs"])
        self.assertIn(b"300, null, true)", drivers[".gd"])
        for driver in drivers.values():
            self.assertIn(b".ask(", driver.lower())
            self.assertIn(b".invalidate()", driver.lower())
            self.assertNotIn(b".confirm(", driver.lower())
            self.assertNotIn(b".settle(", driver.lower())


if __name__ == "__main__":
    unittest.main()
