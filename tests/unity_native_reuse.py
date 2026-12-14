"""Small offline fixtures for the 0.8.0 Windows x64 native reuse path."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
import warnings
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import unity_native as native
from unity_native import kit


def sha(data):
    return hashlib.sha256(data).hexdigest()


class ReviewPinTests(unittest.TestCase):
    def test_same_dll_pin_as_review_host(self):
        broker = (ROOT / "src/LSM.GameAI.Review/LocalGguf.cs").read_text("utf-8")
        self.assertIn(f'NativeHash = "{native.NATIVE_070}"', broker)


class NativeReuseTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.out = self.root / "overlay"
        self.zip = self.root / "kit.zip"
        self.enterContext(patch.object(native, "ROOT", self.root))
        self.enterContext(patch.object(kit, "ROOT", self.root))
        self.compile = self.enterContext(patch.object(native, "compile_probe"))
        self.smoke = self.enterContext(patch.object(native, "smoke"))

        (self.root / "native").mkdir()
        for name in native.SOURCES_070:
            shutil.copyfile(ROOT / "native" / name, self.root / "native" / name)
        for name in kit.DOCS:
            (self.root / name).write_bytes(b"current " + name.encode())
        self.assets = {name: b"old " + name.encode() for name in kit.ASSETS}
        self.assets["Packages/com.lsm.gameai/Runtime/old.cs"] = b"do not extract"
        pins = {"llama-cpu.zip": {"sha256": sha(b"cpu")}}
        for key, source in kit.MODELS.items():
            asset = kit.BUNDLE + key + ".gguf"
            self.assets[asset] = b"GGUF" + key.encode()
            pins[source] = {"sha256": sha(self.assets[asset])}
        for name in kit.THIRD_PARTY:
            pins["licenses/" + name] = {"sha256": sha(self.assets[kit.LICENSES + name])}
        for key in pins:
            pins[key]["url"] = "https://example.invalid/" + key
        self.enterContext(patch.object(native, "SOURCES", pins))
        self.enterContext(patch.object(native, "OPENMP_070", sha(self.assets[kit.LICENSES + "OpenMP.txt"])))
        rows = [f"{Path(name).name} {len(data)} {sha(data).upper()}" for name, data in sorted(self.assets.items())
                if name.endswith(".dll")]
        self.enterContext(patch.object(native, "NATIVE_070", sha("\n".join(rows).encode()).upper()))
        self.write_zip()

    def write_zip(self, *, duplicate=None, link=None):
        with zipfile.ZipFile(self.zip, "w") as archive:
            for name, value in self.assets.items():
                info = kit.entry(name)
                if name == link:
                    info.external_attr = 0o120777 << 16
                archive.writestr(info, value)
            if duplicate:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore", UserWarning)
                    archive.writestr(kit.entry(duplicate), b"second")
        self.enterContext(patch.object(native, "KIT_070", sha(self.zip.read_bytes())))

    def build(self, *, version="0.8.0", check=False, compile_only=True):
        native.reuse_070(self.zip, version, self.out, 2, self.root / "Data",
                         check=check, compile_only=compile_only)

    def reject(self, error, **options):
        with self.assertRaisesRegex(ValueError, error):
            self.build(**options)
        self.compile.assert_not_called()
        self.smoke.assert_not_called()
        self.assertFalse(self.out.exists())

    def test_reuse_requires_explicit_switch_and_no_vendor(self):
        package = self.root / "packages/com.lsm.gameai/package.json"
        package.parent.mkdir(parents=True)
        package.write_text('{"version":"0.8.0"}', encoding="utf-8")
        args = ["unity_native.py", "--editor", __file__, "--output", str(self.out), "--compile-only"]
        with patch.object(native, "VENDOR", self.root / "missing"), patch.object(sys, "argv", args):
            with self.assertRaises(FileNotFoundError):
                native.main()
            self.assertFalse(self.out.exists())
            args.extend(["--reuse-0.7.0", str(self.zip)])
            with patch("builtins.print"):
                native.main()
        self.compile.assert_called_once()
        self.smoke.assert_not_called()
        self.assertTrue((self.out / native.PLUGIN / "GameCueUnity.dll").is_file())

    def test_fresh_notices_manifest_and_check(self):
        self.build()
        self.assertEqual({p.relative_to(self.out).as_posix() for p in self.out.rglob("*") if p.is_file()},
                         kit.ASSETS | {"reports/SHA256SUMS.txt"})
        for name in kit.DOCS:
            self.assertEqual((self.out / kit.LICENSES / name).read_bytes(), (self.root / name).read_bytes())
        bundle = json.loads((self.out / kit.BUNDLE / "bundle.json").read_text("utf-8"))
        self.assertEqual(bundle["threads"], 2)
        self.compile.assert_called_once()
        self.smoke.assert_not_called()
        with self.assertRaises(FileExistsError):
            self.build()
        self.build(check=True, compile_only=False)
        self.smoke.assert_called_once()

    def test_zip_mismatch_before_parsing(self):
        self.zip.write_bytes(b"not a zip")
        (self.root / kit.CHECKSUMS).write_text(sha(self.zip.read_bytes()) + "  kit.zip\n", "ascii")
        self.reject("ZIP SHA-256")

    def test_source_and_version_gate(self):
        self.reject("0.8.0 only", version="0.8.1")
        for name in native.SOURCES_070:
            with self.subTest(source=name):
                file = self.root / "native" / name
                original = file.read_bytes()
                file.write_bytes(original + b"\n")
                self.reject("Changed native source")
                file.write_bytes(original)

    def test_untrusted_zip_members(self):
        name = "Assets/Plugins/x86_64/GameCueUnity.dll"
        self.write_zip(link=name)
        self.reject("metadata")
        self.write_zip(duplicate=name)
        self.reject("duplicate")
        del self.assets[name]
        self.write_zip()
        self.reject("missing")
        self.assets["Assets/../../outside.dll"] = b"unexpected"
        self.write_zip()
        self.reject("Unexpected")
        self.assertFalse((self.root / "outside.dll").exists())

    def test_reject_changed_payload_even_with_new_zip_digest(self):
        for name, error in (("Assets/Plugins/x86_64/GameCueUnity.dll", "DLL manifest"),
                            ("Assets/Plugins/x86_64/ggml-cpu-x64.dll", "DLL manifest"),
                            (kit.BUNDLE + "intent.gguf", "Unrecognized model"),
                            (kit.BUNDLE + "generate.gguf", "Unrecognized model"),
                            (kit.LICENSES + "BGE-LICENSE.txt", "Unrecognized license"),
                            (kit.LICENSES + "OpenMP.txt", "OpenMP")):
            with self.subTest(asset=name):
                self.assets[name] += b"!"
                self.write_zip()
                self.reject(error)
                self.assets[name] = self.assets[name][:-1]

    def test_recheck_detects_rehashed_dll(self):
        self.build()
        self.compile.reset_mock()
        (self.out / native.PLUGIN / "llama.dll").write_bytes(b"replaced")
        (self.out / "reports" / kit.CHECKSUMS).write_text(native.checksums(self.out), encoding="ascii")
        with self.assertRaisesRegex(ValueError, "DLL manifest"):
            self.build(check=True, compile_only=False)
        self.compile.assert_not_called()
        self.smoke.assert_not_called()

    def test_recheck_will_not_overwrite_hardlinked_outputs(self):
        self.build()
        self.compile.reset_mock()
        outside = self.root / "original"
        outside.write_bytes(b"unchanged")
        for name in ("obj/LSM.GameAI.dll", "obj/NativeSmoke.exe", "reports/mono.log"):
            with self.subTest(name=name):
                target = self.out / name
                target.hardlink_to(outside)
                with self.assertRaisesRegex(ValueError, "ordinary file"):
                    self.build(check=True, compile_only=False)
                target.unlink()
        self.compile.assert_not_called()
        self.smoke.assert_not_called()
        self.assertEqual(outside.read_bytes(), b"unchanged")

    def test_compile_or_smoke_failure_leaves_no_output(self):
        self.compile.side_effect = RuntimeError("compiler failed")
        with self.assertRaisesRegex(RuntimeError, "compiler failed"):
            self.build()
        self.assertFalse(self.out.exists())
        self.compile.side_effect = None
        self.smoke.side_effect = RuntimeError("probe failed")
        with self.assertRaisesRegex(RuntimeError, "probe failed"):
            self.build(compile_only=False)
        self.assertFalse(self.out.exists())


if __name__ == "__main__":
    unittest.main()
