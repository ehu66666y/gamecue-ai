"""Offline delivery checks. No downloads, Godot installation or model files required."""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_table as table
from build_table import cache, storage


def digest(value):
    return sha256(value).hexdigest()


def profile():
    return {
        "version": 1, "tones": {"shy": "低声", "firm": "urgent", "dry": "matter of fact"},
        "anchors": {"expressive": ["urgent", "loud"], "restrained": ["低声", "faint"]},
    }


class Backend:
    identity = "unit-fixture"

    def __init__(self):
        self.calls = []

    def encode(self, source, pin, texts, threads):
        if digest(source.read_bytes()) != pin:
            raise ValueError("source")
        self.calls.append((pin, threads, texts))
        sign = -1 if source.read_bytes() == b"reverse" else 1
        values = {"urgent": sign, "loud": 1, "低声": -1, "faint": -1}
        rows = []
        for text in texts:
            x = values.get(text.removeprefix("cue: "), 0)
            rows.append((float(x), float(x == 0)))
        return {"dimension": 2, "pooling": 1}, rows


class DeliveryChecks(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.backend = Backend()
        self.pin, self.second = digest(b"normal"), digest(b"second")
        self.models = {}
        for data in [b"normal", b"second"]:
            source = self.root / (data.decode()+".fixture")
            source.write_bytes(data)
            self.models[digest(data)] = source, ""

    def run_table(self, spec, models=None, threads=1):
        with patch.object(table.host, "inspect_model", side_effect=lambda p: digest(p.read_bytes())):
            return table.compile_hints(spec, self.models if models is None else models,
                                       self.root/"cache", self.backend, threads)

    def test_labels_only(self):
        content, result = self.run_table(profile())
        self.assertEqual(content, b"GCVM1\ndry\t?\nfirm\t+\nshy\t-\n")
        self.assertEqual(result["sha256"], digest(content))
        self.assertEqual(result["counts"], {"+": 1, "-": 1, "?": 1})
        self.assertEqual([s["encoded"] for s in result["sources"]], [5, 5])
        self.assertNotIn("urgent", str(result))
        self.assertNotIn(str(self.root), str(result))

    def test_reuse(self):
        spec = profile()
        cold, _ = self.run_table(spec)
        spec["tones"]["aside"] = "低声"
        _, result = self.run_table(spec, dict(reversed(list(self.models.items()))))
        self.assertEqual(sum(r["reused"] for r in result["sources"]), 10)
        spec["tones"]["new"] = "later"
        _, result = self.run_table(spec)
        self.assertEqual([r["encoded"] for r in result["sources"]], [1, 1])
        spec["prefixes"] = {self.pin: "cue: "}
        _, result = self.run_table(spec)
        self.assertEqual(sum(r["encoded"] for r in result["sources"]), 6)
        self.assertTrue(all(t.startswith("cue: ") for t in self.backend.calls[-1][2]))
        spec["minimumMilli"] = 2000
        _, result = self.run_table(spec)
        self.assertEqual(result["counts"]["?"], 5)
        self.assertEqual(sum(r["reused"] for r in result["sources"]), 12)
        self.assertEqual(len(self.backend.calls), 5)
        self.assertEqual(cold, self.run_table(profile(), threads=2)[0])
        self.assertEqual(len(self.backend.calls), 7)

    def test_panel(self):
        self.assertEqual(table.vote([2, -2], 0, 1), "?")
        self.assertEqual(table.vote([-16, 2, 3], 0, 2), "?")
        self.assertEqual(table.vote([15, 5], 10, 1), "?")
        self.assertEqual(table.vote([-15, -6], 10, 2), "-")
        self.assertEqual(table.vote([4, 3, -1], 1, 2), "+")
        with self.assertRaisesRegex(ValueError, "invalid-panel"):
            self.run_table(dict(profile(), minimumVotes=3))
        with self.assertRaisesRegex(ValueError, "invalid-panel"):
            self.run_table(profile(), {})
        self.assertEqual(self.backend.calls, [])

    def test_context_profile(self):
        spec = dict(profile(), version=2, observations={"firm": "低声", "high": "urgent"},
                    plots={"firm": "matter of fact"}, situations=profile()["anchors"])
        cold, report = self.run_table(spec)
        self.assertEqual(cold, b"GCVM2\no:firm\t-\no:high\t+\np:firm\t?\nt:dry\t?\nt:firm\t++\nt:shy\t--\n")
        self.assertEqual(report["rule"], "context-consensus-v2")
        self.assertEqual(report["counts"]["o"]["+"], 1)
        self.assertEqual(report["counts"]["t"]["--"], 1)
        self.assertTrue(all(m["encoded"] == 5 for m in report["sources"]))
        changed, warm = self.run_table(dict(spec, observations={"other": "低声"}))
        self.assertNotEqual(cold, changed)
        self.assertTrue(all(m["encoded"] == 0 for m in warm["sources"]))
        _, fresh = self.run_table(dict(spec, plots={"firm": "new plot"}))
        self.assertTrue(all(m["encoded"] == 1 for m in fresh["sources"]))
        self.assertTrue(table.context_profile(storage.read(table.HERE / "context.json")))

    def test_observed_change(self):
        spec = dict(profile(), version=3, observations={"firm": "低声", "high": "urgent"},
                    plots={"firm": "matter of fact"}, situations=profile()["anchors"])
        old, _ = self.run_table(dict(spec, version=2))
        data, report = self.run_table(spec)
        self.assertEqual(data, b"GCVM3\t30\t60\no:firm\t-\t-2000\no:high\t+\t2000\np:firm\t?\t0\n"
                               b"t:dry\t?\t0\nt:firm\t++\t2000\nt:shy\t--\t-2000\n")
        self.assertEqual(report["rule"], "observed-change-v3")
        self.assertTrue(all(m["encoded"] == 0 for m in report["sources"]))
        self.assertEqual(self.run_table(dict(spec, version=2))[0], old)
        changed, warm = self.run_table(dict(spec, shiftMilli=17, lookbackSeconds=15))
        self.assertEqual(changed, data.replace(b"30\t60", b"17\t15"))
        self.assertTrue(all(m["encoded"] == 0 for m in warm["sources"]))
        self.assertNotEqual(report["profile"], warm["profile"])
        self.assertEqual(report["counts"], warm["counts"])
        for fields in ({"shiftMilli": True}, {"shiftMilli": 4001}, {"shiftMilli": 0},
                       {"lookbackSeconds": 301}, {"lookbackSeconds": -1}, {"lookbackSeconds": 3.0},
                       {"shiftMilli": "1"}, {"extra": {}}, {"version": 3.0}):
            with self.assertRaises(ValueError):
                table.transition_profile(dict(spec, **fields))

    def test_context_salience(self):
        cue = table.context_vote
        for slot in ("o", "p"):
            self.assertEqual(cue(slot, [60, -1], 0, 0, 30, 50), "?")
            self.assertEqual(cue(slot, [60, 29], 0, 0, 30, 50), "?")
            self.assertEqual(cue(slot, [60, 30], 0, 0, 30, 50), "+")
            self.assertEqual(cue(slot, [-60, -30], 0, 0, 30, 50), "-")
        self.assertEqual(cue("t", [40, 59], 0, 0, 30, 50), "+")
        self.assertEqual(cue("t", [-40, -60], 0, 0, 30, 50), "--")
        self.assertEqual(cue("t", [120, -2], 0, 2, 30, 50), "?")
        self.assertEqual(cue("t", [12, 8], 10, 2, 30, 50), "?")
        # One profile may share spellings across channels without merging references.
        self.assertTrue(table.context_profile(dict(version=2, plots={"ok": "a single event"})))
        for fields in ({"plots": {}}, {"plots": []}, {"tones": {"t:loud": "loud"}},
                       {"plots": {"x": "a"}, "situations": None}, {"plots": {"x": "a"}, "version": 2.0},
                       {"plots": {"x": "a"}, "extra": 1}, {"plots": {"x": "a"}, "contextMilli": True},
                       {"observations": {"x": "a"}, "strongToneMilli": 0},
                       {"tones": {"x": "a"}, "plots": {str(i): "a" for i in range(4096)}}):
            with self.assertRaises(ValueError):
                table.context_profile({"version": 2, **fields})

    def test_invalid_profile(self):
        for values in [
                {"version": True}, {"extra": 1}, {"minimumVotes": False}, {"minimumMilli": 2001},
                {"tones": {}}, {"tones": {"a\tb": "word"}}, {"tones": {"字": "word"}},
                {"tones": {"x": "turn\nhere"}}, {"tones": {"x": "\u202e"}}, {"tones": {"x": " "}},
                {"tones": {"k"*33: "ok"}}, {"tones": {str(i): "ok" for i in range(4097)}},
                {"anchors": {"expressive": ["yes"], "restrained": [" YES "]}},
                {"anchors": {"expressive": ["high"], "restrained": ["quiet","soft"]}},
                {"prefixes": {"no": "cue: "}}, {"prefixes": {self.pin: "\0"}},
        ]:
            with self.subTest(keys=list(values)), self.assertRaises(ValueError):
                table.read_profile(dict(profile(), **values))
        for path in ("example.json", "anchors.json"):
            self.assertTrue(storage.read(table.HERE/path))
        self.assertTrue(table.read_profile(storage.read(table.HERE/"example.json")))
        bad = self.root/"duplicate.json"
        bad.write_bytes(b'{"version": 1, "version": 1}')
        with self.assertRaises(ValueError):
            storage.read(bad)

    def test_atomic(self):
        path = self.root/"game"/"tone.tsv"
        table.publish(path, b"A")
        table.publish(path, b"A")
        with self.assertRaisesRegex(ValueError, "different-output"):
            table.publish(path, b"B")
        self.assertEqual(path.read_bytes(), b"A")

    def test_corruption(self):
        self.run_table(profile())
        with cache.transaction(self.root/"cache") as db:
            db.db.execute("UPDATE cache SET data=X'00' WHERE kind='vector'")
        with self.assertRaisesRegex(ValueError, "cache-integrity"):
            self.run_table(profile())
        self.assertEqual(len(self.backend.calls), 2)

    def fixture(self):
        model = b"normal"
        head = storage.encode({"encoder": {"prefix": "cue: ", "sha256": self.pin}})
        h = digest(head)
        roles = {"encoder": [{"source": self.pin, "artifactSeal": h, "target": "godot"}]}
        stamp = storage.key(roles)
        result = {"configuration": stamp, "candidateCount": 1}
        spec = {"recipe": "unit-fixture"}
        files = self.root / "Ready" / storage.key(spec) / "files"
        overlay = {"format": "gamecue.overlay.1", "configuration": stamp, "encoders": [
            {"model": self.pin, "destination": "Godot", "sha256": h, "head": "Encoder/head.json"}
        ]}
        content = {"Godot/gamecue/intent.gguf": model, "Encoder/head.json": head,
                   "overlay.json": storage.encode(overlay)}
        for name, data in content.items():
            dest = files/name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
        contents = {name: digest(data) for name, data in content.items()}
        seal = storage.key([spec, contents, result])
        storage.write(files.parent/"receipt.json", dict(spec=spec, result=result, contents=contents, checksum=seal))
        storage.activate(self.root, roles, {"root": files.relative_to(self.root).as_posix(), "seal": seal,
                                            "configuration": stamp})
        return files, stamp

    def test_active(self):
        files, stamp = self.fixture()
        models, current = table.active_sources(self.root)
        self.assertEqual(stamp, current)
        self.assertEqual(models[self.pin][1], "cue: ")
        self.run_table(profile(), models)
        self.assertTrue(self.backend.calls[0][2][0].startswith("cue: "))
        (files/"Godot/gamecue/intent.gguf").write_bytes(b"another")
        with self.assertRaisesRegex(ValueError, "wrong-encoder"):
            self.run_table(profile(), models)
        (files/"Encoder/head.json").write_bytes(b"{}")
        with self.assertRaisesRegex(ValueError, "invalid-head"):
            table.active_sources(self.root)
        (files/"overlay.json").write_bytes(b"{}")
        with self.assertRaisesRegex(ValueError, "invalid-overlay"):
            table.active_sources(self.root)
        (files.parent/"receipt.json").write_bytes(b'{"contents":{},"checksum":"bad"}')
        with self.assertRaisesRegex(ValueError, "invalid-ready-seal"):
            table.active_sources(self.root)
        with self.assertRaisesRegex(ValueError, "invalid-ready-pointer"):
            with patch.object(storage, "active", return_value={}):
                table.active_sources(self.root)


if __name__ == "__main__":
    unittest.main()
