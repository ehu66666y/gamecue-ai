"""CI contract tests for the local workflow. No GPU, network, engine or PyTorch required."""
import copy
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/gamecue_fit"))
sys.path.insert(0, str(ROOT / "scripts"))
from data import digest, load_spec, read, save
from fit import make_profile, vector_request
from measure import stats
from quantize import candidates, source_is_float
from train import calibrate, normalized
from export_windows import import_specialists

SPEC = ROOT / "examples/fit/ferry.json"


class FitTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def test_disjoint_vector_request(self):
        _, tasks = load_spec(SPEC)
        request = vector_request(tasks)
        self.assertEqual(256, len(request["inputs"]))
        self.assertEqual({"schema", "inputs", "batchSha256"}, set(request))
        for t in tasks.values():
            for row in t["splits"]["test"]:
                self.assertNotIn(row["input"], request["inputs"])
        alternative = copy.deepcopy(tasks)
        alternative["ferry.ask"]["splits"]["test"].clear()
        self.assertEqual(request, vector_request(alternative))

    def test_cross_split_leakage(self):
        spec = read(SPEC)
        spec["tasks"] = spec["tasks"][:1]
        task = spec["tasks"][0]
        task["sources"] = {k: str(SPEC.parent / v) for k, v in task["sources"].items()}
        for k in ("train", "validation", "test"):
            task[k] = str(SPEC.parent / task[k])
        cases = read(Path(task["test"]))
        cases[0]["input"] = read(Path(task["train"]))[0]["input"] + "！"
        save(self.root / "copy.json", cases)
        task["test"] = "copy.json"
        save(self.root / "bad.json", spec)
        with self.assertRaisesRegex(ValueError, "leakage"):
            load_spec(self.root / "bad.json")

    def test_declared_float_is_not_trusted(self):
        path = self.root / "f16.gguf"
        # Minimal tensor directory fixture. A quantized tensor disallows another conversion.
        for kind in (0, 1, 30, 8):
            path.write_bytes(b"GGUF" + struct.pack("<IQQQIQIQ", 3, 1, 0, 0, 1, 32, kind, 0))
            self.assertEqual(kind != 8, source_is_float(path))
        self.assertEqual("prequantized", next(candidates(path, "must-not-run", self.root, 1))[0])
        path.write_bytes(b"BAD!")
        with self.assertRaises(ValueError):
            source_is_float(path)

    def test_classification_checks(self):
        for values in ([0], [float("nan")], [float("inf")], [0.1] * 2049):
            with self.assertRaises(ValueError):
                normalized(values)
        self.assertEqual([0.6, 0.8], normalized([3, 4]))
        binary = {"weights": [[0, 0], [1, 1]], "scale": [1, 1], "bias": [0, 0]}
        heads = {"direct": {"weights": [[0, 0], [1, 0], [0, 1]], "scale": [1]*3, "bias": [0]*3},
                 "gate": binary, "target": binary}
        self.assertEqual(0, calibrate(heads, ["stay", "a", "b"], [([0,1], "b"), ([1,0], "a")])["wrong"])

    def test_policy_does_not_count_extra_trials_as_accuracy(self):
        records = []
        for i in (1, 2):
            for j, (expected, actual, votes) in enumerate([("wait", "pier", "wait|pier"),
                                                         ("pier", "wait", "wait|wait"),
                                                         ("shore", "shore", "pier|shore")]):
                records.append(dict(id=j, repeat=i, expected=expected, actual=actual, votes=votes,
                                    checks=f"{actual}|{actual}", reason="ok", wallUs=18000 if i == 2 else 3000,
                                    workerUs=2900, budgetMs=16))
        result = stats(records, "wait")
        self.assertEqual([3, 2, 1, 1, 1, 1, 1, 3, 6], [result[k] for k in (
            "n", "wrong", "falsePositive", "missed", "agreedWrong", "fixedByReview", "harmedByReview",
            "deadlineMisses", "timingSamples")])

    def test_no_duplicate_votes(self):
        with self.assertRaisesRegex(ValueError, "distinct"):
            make_profile({}, "fixture", [(None, None, None, {"sha256": "a"*64})] * 2)

    def test_export_allowlist_and_checksums(self):
        src = self.root / "gamecue"
        src.mkdir()
        (src / "intent.gguf").write_bytes(b"GGUF")
        save(src / "profile.json", {})
        def info(name):
            return {"file": name, "bytes": (src / name).stat().st_size, "sha256": digest(src / name)}
        doc = {"storage": "packed", "runtime": "llama.cpp", "intent": info("intent.gguf"),
               "profile": dict(info("profile.json"), peers=[])}
        save(src / "bundle.json", doc)
        (src / "private.txt").write_text("keep private")
        import_specialists(self.root, self.root / "output")
        self.assertFalse((self.root / "output/private.txt").exists())
        (src / "intent.gguf").write_bytes(b"FAKE")
        with self.assertRaisesRegex(ValueError, "Digest"):
            import_specialists(self.root, self.root / "broken")


if __name__ == "__main__":
    unittest.main(verbosity=2)
