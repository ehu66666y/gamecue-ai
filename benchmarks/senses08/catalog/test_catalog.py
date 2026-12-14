"""Offline negative controls. The archived files are never changed."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_catalog as study


class CatalogEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        study.WORK.mkdir(parents=True, exist_ok=True)
        if study.WORK.resolve() != study.WORK:
            raise ValueError("Unexpected workspace redirection")
        scratch = tempfile.TemporaryDirectory(dir=study.WORK)
        cls.addClassCleanup(scratch.cleanup)
        _, cls.oracle, protocol, _, cls.prior = study.prepare(Path(scratch.name))
        if protocol != study.replay.read(study.FROZEN):
            raise ValueError("Protocol mismatch")
        cls.files = {name: study.replay.read(study.RESULT / name) for name in study.OUTPUTS}
        cls.anchor = study.replay.read(study.ANCHOR)
        study.check(cls.files, cls.anchor, cls.prior, cls.oracle)

    def reject(self, revised, reason):
        # Even a corresponding change to the outer checksum cannot make an
        # impossible clock, unknown observation digest or forged summary valid.
        with self.assertRaisesRegex(ValueError, reason):
            study.check(revised, study.run.seal(revised), self.prior, self.oracle)

    def test_reordered_batches_and_clocks(self):
        key = "catalog.batches.tsv"
        for failure in ("Missing or misaligned", "Inconsistent elapsed"):
            rows = self.files[key].splitlines(keepends=True)
            if failure.startswith("Missing"):
                rows[1], rows[2] = rows[2], rows[1]
            else:
                rows[1] = rows[1].rsplit(b"\t", 1)[0] + b"\t1\n"
            data = b"".join(rows)
            metrics = json.loads(self.files["metrics.json"])
            metrics["processes"]["catalog"]["batchesSha256"] = study.audit.digest(data)
            self.reject({**self.files, key: data, "metrics.json": study.audit.encode(metrics)}, failure)

    def test_foreign_observations_and_protocol(self):
        for path, key, reason in [((), "protocolSha256", "Protocol hash"),
                                  (("processes", "default"), "actorsSha256", "Actor or batch mismatch"),
                                  (("processes", "catalog"), "actorsSha256", "Actor or batch mismatch")]:
            metrics = json.loads(self.files["metrics.json"])
            target = metrics
            for segment in path:
                target = target[segment]
            target[key] = "0" * 64
            self.reject({**self.files, "metrics.json": study.audit.encode(metrics)}, reason)

    def test_impossible_setup(self):
        for name, value, failure in [("objects", 256, "Memory accounting"),
                                     ("peak_since_launch_bytes", 1, "Memory accounting"),
                                     ("prepare_us", 0, "Setup"), ("extra_with_raw_bytes", True, "Setup")]:
            metrics = json.loads(self.files["metrics.json"])
            metrics["processes"]["catalog"]["setup"][name] = value
            self.reject({**self.files, "metrics.json": study.audit.encode(metrics)}, failure)

    def test_forged_percentile(self):
        summary = json.loads(self.files["summary.json"])
        summary["catalog"]["timings"]["saturated"]["total_us"]["95"] = 1
        changed = {**self.files, "summary.json": study.audit.encode(summary)}
        with self.assertRaisesRegex(ValueError, "Capture digest mismatch"):
            study.check(changed, self.anchor, self.prior, self.oracle)
        self.reject(changed, "Summary mismatch")


if __name__ == "__main__":
    unittest.main()
