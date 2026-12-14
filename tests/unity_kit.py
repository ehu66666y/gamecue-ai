"""Offline Unity kit regression tests with a real source tgz and tiny, inert native fixtures."""
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import package, package_unity_kit as kit


class UnityKitTests(unittest.TestCase):
    def setUp(self):
        (ROOT / ".artifacts").mkdir(exist_ok=True)
        tmp = tempfile.TemporaryDirectory(prefix="unity-kit-test-", dir=ROOT / ".artifacts")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.tgz = self.root / "package.tgz"
        self.output = self.root / "Unity/test.zip"
        package.package_unity(self.tgz)
        for name in kit.DOCS | {"godot/data/side_dialogue.json", "docs/COMMANDS.md", "docs/COMMANDS.zh-CN.md"}:
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, self.root / name)
        shutil.copytree(ROOT / "godot/data/edge", self.root / "godot/data/edge")
        local = patch.object(kit, "ROOT", self.root)
        local.start()
        self.addCleanup(local.stop)

        self.assets = {name: self.root / name for name in kit.ASSETS}
        for name, path in self.assets.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.name in kit.DOCS:
                shutil.copyfile(self.root / path.name, path)
            else:
                path.write_bytes(name.encode())
        self.bundle = dict(version=1, runtime="llama.cpp", storage="sidecar", threads=4)
        self.pins = {}
        for key, label in kit.MODELS.items():
            name = key + ".gguf"
            data = self.assets[kit.BUNDLE + name].read_bytes()
            seal = hashlib.sha256(data).hexdigest()
            self.pins[label] = dict(sha256=seal)
            self.bundle[key] = dict(file=name, sha256=seal, bytes=len(data))
        for name in kit.THIRD_PARTY:
            data = self.assets[kit.LICENSES + name].read_bytes()
            self.pins["licenses/" + name] = dict(sha256=hashlib.sha256(data).hexdigest())
        (self.root / "native").mkdir()
        (self.root / "native/sources.json").write_text(json.dumps(self.pins), "utf-8")
        self.report = self.root / "reports/SHA256SUMS.txt"
        self.report.parent.mkdir()
        self.update_report()

    def update_report(self):
        self.assets[kit.BUNDLE + "bundle.json"].write_text(json.dumps(self.bundle), "utf-8")
        self.report.write_bytes(kit.sums(kit.hashes(self.assets)))

    def test_repeatable_clean_project_overlay(self):
        first = kit.build(self.tgz, self.root, self.output)
        self.assertEqual(first, kit.build(self.tgz, self.root, self.output))
        self.assertEqual(first, kit.build(self.tgz, self.root, self.output, check=True))
        with zipfile.ZipFile(self.output) as archive:
            names = set(archive.namelist())
            self.assertFalse(any(name.startswith("ProjectSettings/") for name in names))
            self.assertNotIn("Packages/manifest.json", names)
            self.assertTrue(kit.ASSETS <= names)
            self.assertEqual(archive.read("START-HERE.md"), archive.read("Packages/com.lsm.gameai/README.md"))
            for stem in ("GroundedTurns", "RoleSignals", "RoleData", "SceneData", "SceneIntent",
                         "CommandLanguage", "LiveCommands"):
                for suffix in (".cs", ".cs.meta"):
                    name = "Runtime/" + stem + suffix
                    self.assertEqual(archive.read("Packages/com.lsm.gameai/" + name), (kit.PACK / name).read_bytes())
            for name in ("COMMANDS.md", "COMMANDS.zh-CN.md"):
                self.assertEqual(archive.read("Packages/com.lsm.gameai/Documentation~/" + name),
                                 (ROOT / "docs" / name).read_bytes())
            self.assertFalse(any(name.endswith((".tsv", ".jsonl")) for name in names))
            self.assertEqual({name for name in names if name.endswith(".gguf")},
                             {kit.BUNDLE + "intent.gguf", kit.BUNDLE + "generate.gguf"})
            manifest = {name: hashlib.sha256(archive.read(name)).hexdigest()
                        for name in names if name != kit.CHECKSUMS}
            self.assertEqual(archive.read(kit.CHECKSUMS), kit.sums(manifest))
        self.assertEqual((self.output.parent / kit.CHECKSUMS).read_bytes(),
                         f"{first}  {self.output.name}\n".encode())

    def test_reject_untrusted_tar_members(self):
        with tarfile.open(self.tgz, "r:gz") as archive:
            rows = [(m.name, archive.extractfile(m).read()) for m in archive]
        for name, kind in (("package/../private.txt", tarfile.REGTYPE),
                           ("package/Runtime/private.cs", tarfile.REGTYPE),
                           ("package/Runtime/labels.tsv", tarfile.REGTYPE),
                           ("package/Runtime/weights.gguf", tarfile.REGTYPE),
                           ("package/README.md", tarfile.SYMTYPE),
                           ("package/README.md", tarfile.LNKTYPE),
                           ("package/README.md", tarfile.REGTYPE)):
            with self.subTest(name=name, kind=kind):
                with tarfile.open(self.tgz, "w:gz") as archive:
                    entry = tarfile.TarInfo(name)
                    entry.type = kind
                    if kind != tarfile.REGTYPE:
                        entry.linkname = "../../private.txt"
                    data = dict(rows).get(name, b"") if kind == tarfile.REGTYPE else b""
                    entry.size = len(data)
                    archive.addfile(entry, io.BytesIO(data))
                    for old, data in rows:
                        member = tarfile.TarInfo(old)
                        member.size = len(data)
                        archive.addfile(member, io.BytesIO(data))
                with self.assertRaises(ValueError):
                    kit.package_files(self.tgz)

    def test_missing_command_meta_blocks_both_packages(self):
        pack = self.root / "packages" / kit.PACKAGE
        shutil.copytree(kit.PACK, pack, ignore=shutil.ignore_patterns("LiveCommands.cs.meta"))
        target = self.root / "missing-meta.tgz"
        with patch.object(kit, "PACK", pack):
            with self.assertRaisesRegex(ValueError, "LiveCommands.cs.meta"):
                package.package_unity(target)
            with self.assertRaisesRegex(ValueError, "LiveCommands.cs.meta"):
                kit.package_files(self.tgz)
        self.assertFalse(target.exists())

    def test_reject_stale_or_incomplete_source(self):
        for name in ("godot/data/side_dialogue.json", "docs/COMMANDS.md", "docs/COMMANDS.zh-CN.md"):
            source = self.root / name
            raw = source.read_bytes()
            source.write_bytes(bytes([raw[0] ^ 1]) + raw[1:])
            with self.assertRaisesRegex(ValueError, "Stale package"):
                kit.package_files(self.tgz)
            source.write_bytes(raw)
        with tarfile.open(self.tgz, "w:gz"):
            pass
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            kit.package_files(self.tgz)

    def test_reject_bad_native_manifest_even_after_rehash(self):
        self.report.write_bytes(self.report.read_bytes() * 2)
        with self.assertRaisesRegex(ValueError, "SHA256SUMS"):
            kit.native_files(self.root, self.pins)
        self.bundle["version"] = True
        self.update_report()
        with self.assertRaisesRegex(ValueError, "bundle.json"):
            kit.native_files(self.root, self.pins)
        self.bundle["version"] = 1
        self.assets[kit.BUNDLE + "bundle.json"].write_text(
            '{"runtime":"untrusted",' + json.dumps(self.bundle)[1:], "utf-8")
        self.report.write_bytes(kit.sums(kit.hashes(self.assets)))
        with self.assertRaisesRegex(ValueError, "Duplicate field"):
            kit.native_files(self.root, self.pins)
        self.bundle["intent"]["file"] = "../intent.gguf"
        self.update_report()
        with self.assertRaisesRegex(ValueError, "bundle.json"):
            kit.native_files(self.root, self.pins)
        self.bundle["intent"]["file"] = "intent.gguf"
        self.assets[kit.BUNDLE + "intent.gguf"].write_bytes(b"changed")
        self.update_report()
        with self.assertRaisesRegex(ValueError, "model"):
            kit.native_files(self.root, self.pins)

    def test_reject_private_files_and_hardlinks(self):
        name = kit.BUNDLE + "private.json"
        extra = self.root / name
        extra.write_bytes(b"not part of the kit")
        self.assets[name] = extra
        self.update_report()
        with self.assertRaisesRegex(ValueError, "Unexpected file"):
            kit.native_files(self.root, self.pins)
        os.link(extra, self.root / "other")
        with self.assertRaisesRegex(ValueError, "ordinary file"):
            kit.plain(extra)

    def test_verify_rejects_resealed_zip_changes(self):
        kit.build(self.tgz, self.root, self.output)
        checksum = self.output.parent / kit.CHECKSUMS
        checksum.write_bytes(b"wrong")
        with self.assertRaisesRegex(ValueError, "External"):
            kit.build(self.tgz, self.root, self.output, check=True)
        with zipfile.ZipFile(self.output) as archive:
            files = {name: archive.read(name) for name in archive.namelist()}
        for change in ("Packages/manifest.json", "START-HERE.md", kit.CHECKSUMS):
            with self.subTest(change=change):
                altered = dict(files)
                altered[change] = b"modified"
                with zipfile.ZipFile(self.output, "w") as archive:
                    for name in sorted(altered):
                        archive.writestr(kit.entry(name), altered[name])
                checksum.write_bytes(kit.sums(kit.hashes({self.output.name: self.output})))
                with self.assertRaisesRegex(ValueError, "ZIP"):
                    kit.build(self.tgz, self.root, self.output, check=True)


if __name__ == "__main__":
    unittest.main()
