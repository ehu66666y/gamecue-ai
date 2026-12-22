"""Regressions for the optional hosted .NET replay checks."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ci_deadlines import complete_batch


def trace(*, size=2000, changes=None):
    base = dict(leadReason="", leadTicks=0, route="clarify", reason="ambiguous",
                ticks=110, hasToken=False, canConfirm=False, accepted=False, stale=False,
                settled=False, repeated=False, verb="", target="", writes=0,
                writtenVerb="", writtenTarget="", previous=False, reserved=False,
                priorVerb="", priorTarget="")
    rows = [base] * size
    for i, patch in (changes or {}).items():
        rows[i] = {**base, **patch}
    return dict(host="dotnet", frequency=1_000_000, rows=rows)


def delayed(**extra):
    return {"reason": "timeout", "ticks": 26_000, **extra}


class ReplayTests(unittest.TestCase):
    def run_batches(self, *runs):
        self.messages = StringIO()
        with redirect_stdout(self.messages):
            return complete_batch(iter(runs).__next__, 1000, 2)

    def test_no_second_run_for_slow_but_correct_row(self):
        first = trace(changes={11: {"ticks": 37_000}})
        self.assertIs(self.run_batches(first), first)

    def test_requires_one_whole_new_trace_and_reports_delays(self):
        first = trace(changes={3: delayed(), 9: {"leadReason": "timeout", "leadTicks": 31_000}})
        final = trace(changes={3: {"route": "cancel"}, 9: {"previous": True}})
        self.assertIs(self.run_batches(first, final), final)
        self.assertEqual(self.messages.getvalue().count("::warning::"), 2)

    def test_no_authority_and_no_side_effects(self):
        for name in ("hasToken", "canConfirm", "accepted", "stale", "settled", "repeated",
                     "writes", "writtenVerb", "writtenTarget", "verb", "target"):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "unsafe timeout"):
                self.run_batches(trace(changes={12: delayed(**{name: 1})}), trace())
        with self.assertRaisesRegex(ValueError, "retained authority"):
            self.run_batches(trace(changes={9: dict(leadReason="timeout", leadTicks=30_000,
                                                   previous=True)}), trace())

    def test_drift_on_another_row_or_on_the_lead_is_fatal(self):
        for changes in ({7: delayed(), 8: {"route": "cancel"}}, {7: delayed(previous=True)},
                        {7: delayed(), 8: {"canConfirm": 0}}):
            with self.assertRaisesRegex(ValueError, "non-timing change"):
                self.run_batches(trace(changes=changes), trace())

    def test_early_repeated_and_frequent_timeouts_are_fatal(self):
        with self.assertRaisesRegex(ValueError, "early timeout"):
            self.run_batches(trace(changes={7: delayed(ticks=19_999)}))
        with self.assertRaisesRegex(ValueError, "repeated matcher"):
            self.run_batches(trace(changes={7: delayed()}), trace(changes={1007: delayed()}))
        with self.assertRaisesRegex(ValueError, "per thousand"):
            self.run_batches(trace(changes={i: delayed() for i in (1, 2, 3)}))

    def test_consecutive_deadlines_and_process_errors_do_not_retry(self):
        with self.assertRaisesRegex(ValueError, "consecutive timeouts"):
            self.run_batches(trace(changes={7: delayed(leadReason="timeout", leadTicks=27_000)}))
        with self.assertRaisesRegex(OSError, "probe failed"):
            def failed():
                raise OSError("probe failed")
            complete_batch(failed, 1000, 2)

    def test_cannot_merge_partial_passes(self):
        with self.assertRaisesRegex(ValueError, "invalid replay"):
            self.run_batches(trace(size=1999))
        with self.assertRaisesRegex(ValueError, "no complete replay"):
            trials = [trace(size=4000, changes={i: delayed()}) for i in range(3)]
            with redirect_stdout(StringIO()):
                complete_batch(iter(trials).__next__, 2000, 2)


if __name__ == "__main__":
    unittest.main()
