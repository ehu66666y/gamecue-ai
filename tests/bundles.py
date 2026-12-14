"""Build-time contract checks. No third-party models or native binaries required."""
from pathlib import Path
import hashlib
import json
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from bundle_models import create
from prepare_vendor import verify


class BundleTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.asset = self.root / "fixture.gguf"
        self.asset.write_bytes(b"GGUF" + bytes(range(256)) * 5000)
        self.target = self.root / "gamecue"

    def test_streamed_weights_and_manifest(self):
        result = create(self.target, chat=self.asset, intent=self.asset, threads=2)
        self.assertEqual(result, json.loads((self.target / "bundle.json").read_text("utf-8")))
        self.assertEqual(result["version"], 1)
        self.assertEqual(result["storage"], "packed")
        self.assertEqual(result["threads"], 2)
        for role in ("intent", "generate"):
            data = (self.target / result[role]["file"]).read_bytes()
            self.assertEqual(result[role]["bytes"], len(data))
            self.assertEqual(data, self.asset.read_bytes())
            self.assertEqual(result[role]["sha256"], hashlib.sha256(data).hexdigest())
        with self.assertRaises(FileExistsError):
            create(self.target, intent=self.asset)

    def test_replace_runtime_and_model_format(self):
        alt = self.root / "test.onnx"
        alt.write_bytes(b"fixture data")
        result = create(self.target, intent=alt, storage="sidecar", runtime="fixture")
        self.assertNotIn("generate", result)
        self.assertEqual(result["intent"]["file"], "intent.onnx")
        self.assertEqual(result["runtime"], "fixture")
        self.assertEqual(result["storage"], "sidecar")

    def test_invalid_inputs_do_not_publish_partial_files(self):
        wrong = self.root / "broken.gguf"
        wrong.write_bytes(b"not gguf")
        for kwargs in ({}, dict(intent=self.asset, chat=wrong), dict(intent=self.asset, threads=0),
                       dict(intent=self.asset, threads=9), dict(intent=self.asset, storage="remote")):
            with self.assertRaises(ValueError):
                create(self.target, **kwargs)
            self.assertFalse(self.target.exists())
        with self.assertRaises(ValueError):
            verify(wrong, "llama-cpu.zip")

    def test_bilingual_demo_keeps_equivalent_events(self):
        def pack(filename):
            cues = json.loads((ROOT / "godot/data" / filename).read_text("utf-8"))["cues"]
            return {c["id"]: (c["kind"], [r["id"] for r in c["routes"]]) for c in cues}
        self.assertEqual(pack("ferry.json"), pack("ferry.en.json"))

    def test_apache_license_and_attribution(self):
        # SHA-256 of the canonical https://www.apache.org/licenses/LICENSE-2.0.txt (LF).
        license_text = (ROOT / "LICENSE").read_bytes()
        attribution = b"Copyright 2026 LSM\n\n"
        self.assertTrue(license_text.startswith(attribution))
        self.assertEqual(hashlib.sha256(license_text[len(attribution):]).hexdigest(),
                         "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30")
        notice = (ROOT / "NOTICE").read_bytes()
        self.assertIn(b"Copyright 2026 LSM", notice)
        for package in ("godot/addons/gamecue_ai", "packages/com.lsm.gameai"):
            self.assertEqual((ROOT / package / "LICENSE.md").read_bytes(), license_text)
            self.assertEqual((ROOT / package / "NOTICE.md").read_bytes(), notice)


if __name__ == "__main__":
    unittest.main(verbosity=2)
