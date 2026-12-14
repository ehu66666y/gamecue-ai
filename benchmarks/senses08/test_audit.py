"""Independent, in-memory negative controls. Never edit recorded data."""
from pathlib import Path
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit
import cases
import run


class Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, cls.oracle, _, _ = run.prepare(True)
        cls.rows = cases.encode_rows([cases.ACTOR_HEADER, *cls.oracle])
        cls.batches = cases.encode_rows([cases.BATCH_HEADER, *(
            (step, actor, cases.GROUP, 1, 2, 3, 6) for step, actor, *_ in cls.oracle[::cases.GROUP])])
        cls.raw = {k: cls.rows if ".actors." in k else cls.batches for k in audit.RAW}

    def corrupt(self, step, **changes):
        i = step * cases.GROUP
        altered = list(self.oracle)
        entry = list(altered[i])
        for name, value in changes.items():
            entry[cases.ACTOR_HEADER.index(name)] = value
        altered[i] = tuple(entry)
        raw = cases.encode_rows([cases.ACTOR_HEADER, *altered])
        return {key: raw if ".actors." in key else rows for key, rows in self.raw.items()}

    def test_wraparound(self):
        # Only stations 2–9 are on the open side. Group 2 is private.
        q = cases.Query(12, 0, 0, 250, 16, 1, 4, 1, 1, 1, 1, 0)
        row = cases.expected([list(range(256))], q)
        self.assertEqual(audit.mask(row[9]), sum(1 << x for x in range(3, 10)))

    def test_quantile(self):
        self.assertEqual(audit.quantiles(range(32, 0, -1)), {"50": 16, "95": 31, "100": 32})

    def test_shared_errors_cannot_pass_by_agreement(self):
        for step, stat, changes in [
                (1, "signalAdviceErrors", {"dir_signal": "left"}),
                (5, "missed", {"mask": "-", "count": 0}),
                (6, "falseVisible", {"mask": "01" + "00" * 31, "count": 1}),
                (11, "leaks", {"leaks": 1}),
                (14, "wrongIdentities", {"wrong": 1}),
                (18, "survivingRefreshProofs", {"prior": 1}),
                (22, "staleAccepted", {"current": 1})]:
            with self.subTest(step=step):
                result = audit.score(self.corrupt(step, **changes), self.oracle)
                self.assertEqual(result["disagreements"], 0)
                self.assertEqual(result["hosts"]["net"]["counts"][stat], 1)
                with self.assertRaises(ValueError):
                    audit.require_success(result)

    def test_missing_duplicate_out_of_order_invalid_clock(self):
        head, a, b, *rest = self.batches.splitlines(keepends=True)
        for bad in (head + b, head + a + a + b"".join(rest), head + b + a + b"".join(rest),
                    self.batches.replace(b"3\t6\n", b"3\t7\n", 1), self.batches.replace(b"\t2\t", b"\t-2\t", 1)):
            with self.assertRaises(ValueError):
                audit.score({**self.raw, "net.batches.tsv": bad}, self.oracle)

    def test_raw_and_summary_integrity(self):
        if not run.SEAL.exists():
            self.skipTest("No sealed run yet")
        _, oracle, frozen, _ = run.prepare()
        files = run.read_capture()
        original = run.SEAL.read_bytes()
        for key in ("net.actors.tsv", "mono.batches.tsv", "metadata.json", "summary.json", "batch.svg"):
            edited = {**files, key: files[key] + b" "}
            for anchor in (original, run.seal(edited)):
                with self.assertRaises(ValueError):
                    run.validate(edited, anchor, frozen, oracle)


if __name__ == "__main__":
    unittest.main()
