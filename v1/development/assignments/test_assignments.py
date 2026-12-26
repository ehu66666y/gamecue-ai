"""Fixture-only checks. Never imports a developer kit or runs a game host."""
from collections import Counter
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from assignment_cases import HOLD, PIN, freeze
from check_assignments import paired_results


class AssignmentCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec, cls.fingerprint = freeze()
        cls.rows = spec["rows"]

    def test_pinned_routes_and_openings(self):
        self.assertEqual(self.fingerprint, PIN)
        self.assertEqual(set(HOLD), {"none", "clarify"})
        self.assertEqual(Counter(r["truth"][0] for r in self.rows),
                         {"preview": 80, "hold": 64, "cancel": 16})
        for kind, count in [("preview", 24), ("cancel", 8), ("hold", 0)]:
            opened = [r for r in self.rows if r["truth"][0] == kind and r["inputs"][4]]
            self.assertEqual(len(opened), count)

    def test_context_removes_only_the_opening(self):
        rows = [r for r in self.rows if r["topic"] == "context"]
        self.assertEqual(len(rows), 32)
        for request, foil in zip(rows[::2], rows[1::2], strict=True):
            self.assertEqual(request["pair"], foil["pair"])
            self.assertEqual(request["inputs"][:4], foil["inputs"][:4])
            self.assertTrue(request["inputs"][4])
            self.assertEqual(foil["inputs"][4], "")
            self.assertEqual(foil["truth"], ["hold", "", ""])

    def test_pair_score_needs_both_sides(self):
        def tally(failures):
            return paired_results(self.rows, failures)["groups"]["overall"]["passed"]

        self.assertEqual(tally([]), 80)
        for side in ("request", "foil"):
            failures = [dict(index=i, mode="passive") for i, row in enumerate(self.rows)
                        if row["side"] == side]
            self.assertEqual(tally(failures), 0)
        same_pair = [dict(index=i, mode="passive") for i in (0, 1)]
        self.assertEqual(tally(same_pair + [dict(index=2, mode="all")]), 79)


if __name__ == "__main__":
    unittest.main()
