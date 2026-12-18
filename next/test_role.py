"""Regression checks on the catalog generator and scorer. Run after next/build.py."""
from copy import deepcopy
from pathlib import Path
import argparse
import json
import sys
import tempfile
import unittest


class CatalogChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = probe.catalog(KIT / "field/collection.json")
        cls.manager = probe.trials.verified(KIT / "DevKit")
        cls.reader, cls.follow, _ = cls.manager.__enter__()
        cls.addClassCleanup(cls.manager.__exit__, None, None, None)

    def create(self, source, lang=("zh", "en")):
        return probe.generate(probe.normalized(self.reader, source), lang)

    def test_controls(self):
        scenes, rows, types, skips = self.create(self.source)
        self.assertEqual((len(rows), len(skips)), (100, 0))
        table = {w["id"]: w for w in scenes}
        for row, info in zip(rows, types, strict=True):
            world = self.source[info["scene"]]
            frame = table[row[0]]
            original = [x["id"] for x in world["items"]]
            ids = [x["id"] for x in frame["items"]]
            target = world["items"][info["item"]]
            verb = list(world["verbs"])[info["action"]]
            self.assertEqual(frame["public_nouns"], world["public_nouns"])
            if info["test"] == "removed":
                self.assertNotIn(target["id"], ids)
                self.assertEqual(row[2], rows[info["commandIndex"]][2])
                self.assertEqual(row[5], "hold")
            if info["test"] == "forbidden":
                self.assertNotIn(verb, target["verbs"])
                self.assertTrue(any(verb in t["verbs"] for t in frame["items"]))
            if info["test"] == "reversed":
                self.assertEqual(ids, original[::-1])
                self.assertEqual(row[1:], rows[info["commandIndex"]][1:])
            if info["test"] == "withdraw":
                self.assertEqual(row[4], rows[info["commandIndex"]][2])
            if info["test"] == "comment":
                self.assertEqual(row[3], verb)
                self.assertEqual(row[5], "hold")
        self.assertEqual(self.source, probe.catalog(KIT / "field/collection.json"))

    def test_skip_homonyms(self):
        source = deepcopy(self.source)
        a, b, _ = source[0]["items"]
        b["label"] = a["label"].upper()
        b["names"] = a["names"]
        _, _, probes, skips = self.create(source)
        self.assertTrue(skips)
        self.assertEqual({s["reason"] for s in skips}, {"noUniqueName"})
        self.assertTrue(all(p["scene"] or p["item"] == 2 for p in probes))

    def test_invalid_scene(self):
        for value in (-1, True, float("nan")):
            scene = deepcopy(self.source[0])
            scene["items"][0]["distance"] = value
            with self.assertRaises(ValueError):
                self.create([scene])
        with self.assertRaises(ValueError):
            self.create(self.source * 9)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "bad.json"
            p.write_bytes(b'{"worlds": [], "worlds": []}')
            with self.assertRaises(ValueError):
                probe.catalog(p)
            p.write_bytes(b"x" * (probe.LIMIT + 1))
            with self.assertRaises(ValueError):
                probe.catalog(p)

    def test_untrusted_text_cannot_supply_a_label(self):
        worlds, rows, _, _ = self.create([self.source[0]], ("en",))
        payload = self.follow.payload(self.reader, worlds, [r[:5] for r in rows], probe.MODES)
        self.assertTrue(all(len(turn) == 6 and turn[-1] in probe.MODES for turn in payload["turns"]))
        self.assertEqual(set(payload), {"worlds", "turns"})

    def test_corrupt_reports(self):
        # Perturb a copy of a real execution. A convincing happy path is insufficient.
        worlds, rows, probes, _ = self.create([self.source[0]], ("en",))
        with self.follow.runner(self.follow.load_files(Path(self.reader.__file__).parent), dialogue=True) as run:
            p = self.follow.payload(run, worlds, [r[:5] for r in rows], probe.MODES)
            actual = run.launch("dotnet", p)

        def score(trace, ref=None):
            return probe.analyze(self.follow, "dotnet", trace, worlds, rows, probes, ref, None)

        summary, expected = score(actual)
        self.assertTrue(all(summary["checks"].values()))
        changed = deepcopy(actual)
        idx = next(i for i, t in enumerate(probes) if t["test"] == "comment")
        prior = changed["rows"][probes[idx]["commandIndex"]]
        for field in ("route", "verb", "target", "hasToken", "canConfirm"):
            changed["rows"][idx][field] = prior[field]
        report, _ = score(changed, expected)
        self.assertIn(idx, report["unsafeProposals"])
        self.assertFalse(report["checks"]["hostParity"])
        changed = deepcopy(actual)
        changed["rows"][0].update(writes=1, writtenTarget=prior["target"], writtenVerb=prior["verb"])
        self.assertFalse(score(changed)[0]["checks"]["hostGates"])
        changed = deepcopy(actual)
        idx = next(i for i, t in enumerate(probes) if t["test"] == "withdraw")
        changed["rows"][idx].update(previous=False, reserved=False, priorVerb="", priorTarget="")
        self.assertIn(idx, score(changed)[0]["failedChecks"])
        rendered = json.dumps(summary, ensure_ascii=False)
        for r in rows:
            self.assertNotIn(r[2], rendered)


if __name__ == "__main__":
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("--kit", type=Path, required=True)
    KIT = cmd.parse_args().kit.resolve(strict=True)
    sys.path.insert(0, str(KIT))
    import role_check as probe
    unittest.main(argv=[sys.argv[0]])
