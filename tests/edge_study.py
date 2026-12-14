"""Offline release and negative controls for the Edge Study ZIP. Python 3.11+."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import package_edge as edge


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def launch(folder):
    env = dict(os.environ, TEMP=str(folder.parent), TMP=str(folder.parent), TMPDIR=str(folder.parent))
    return subprocess.run([sys.executable, "-I", "-B", "-S", folder / "verify.py"], cwd=folder.parent,
                          env=env, capture_output=True, encoding="utf-8", errors="replace", timeout=240)


class EdgeStudy(unittest.TestCase):
    def setUp(self):
        self.temp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.root = self.temp / "fixture"
        self.out = self.temp / "out"
        self.record = self.root / "benchmarks/demo08/rows.json"
        self.manifest = self.root / edge.MANIFEST
        for path in edge.GUIDES.values():
            write(self.root / path, b"Guide")
        self.make_inventory()

    def make_inventory(self, raw=b"[]"):
        names = sorted(edge.SPECIAL | {"benchmarks/demo08/rows.json"})
        for name in names:
            write(self.root / name, raw)
        rows = [f"{sha256(raw).hexdigest()}  {name}\n" for name in names]
        write(self.manifest, "".join(rows).encode("ascii"))

    def test_two_identical_builds_and_portable_recount(self):
        first = edge.package(self.out).read_bytes()
        second = edge.package(self.temp / "another")
        self.assertEqual(first, second.read_bytes())
        kit = self.temp / "clean extraction"
        with zipfile.ZipFile(second) as archive:
            names = archive.namelist()
            self.assertIsNone(archive.testzip())
            self.assertEqual(names, sorted(set(edge.inventory(ROOT)) | set(edge.GUIDES)
                                           | {"SHA256SUMS.txt", "verify.py"}))
            self.assertEqual(len(names), len({n.casefold() for n in names}))
            for item in archive.infolist():
                self.assertEqual(item.date_time, (1980, 1, 1, 0, 0, 0))
                self.assertEqual((item.create_system, item.external_attr >> 16), (3, 0o100644))
                self.assertNotIn(Path(item.filename).suffix.lower(), {".dll", ".exe", ".gguf", ".zip", ".pyc"})
            for guide in edge.GUIDES:
                for link in re.findall(r"\]\(([^)]+)\)", archive.read(guide).decode("utf-8")):
                    self.assertIn(link, names)
            archive.extractall(kit)
        # Adjacent files must never enter the checkers' import path.
        write(kit / "benchmarks/semantic08/math.py", b"raise RuntimeError('extra source imported')")
        result = launch(kit)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"PASS: {len(edge.CHECKS)} offline recounts", result.stdout)
        for check in ("panels08/check.py", "meaning08/check.py", "confirmation08/run.py",
                      "frames08/measure.py", "senses08/replay/replay.py", "busy08/verify.py",
                      "context08/check.py --check", "launch08/run.py --check",
                      "absence08/check.py --check", "chimes08/run.py --check",
                      "providers08/check.py --check", "providers08/chart.py --check",
                      "order08/check.py --check", "windows08/check.py", "digest08/render.py --check"):
            self.assertIn(check, result.stdout)
        self.assertEqual(re.findall(r"^regression (\d+) ", result.stdout, re.MULTILINE), ["24", "44", "84", "104"])
        strict = subprocess.run([sys.executable, "-I", "-B", "benchmarks/chimes08/run.py", "--check",
                                 "--require-no-regressions"], cwd=kit, capture_output=True, timeout=60)
        self.assertNotEqual(strict.returncode, 0)
        self.assertIn(b"Wrong preview or loss of an originally correct decision", strict.stderr)
        self.assertFalse((kit / ".artifacts").exists())
        write(kit / "benchmarks/frames08/results/batches.tsv", b"changed")
        result = launch(kit)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("SHA-256 mismatch: benchmarks/frames08/results/batches.tsv", result.stderr)
        write(kit / "SHA256SUMS.txt", b"changed")
        self.assertIn("SHA-256 mismatch: SHA256SUMS.txt", launch(kit).stderr)

    def test_published_totals_and_original_line_endings(self):
        files = edge.contents(ROOT)
        self.assertTrue(edge.CHIMES_FILES <= files.keys())
        raw = edge.CHIMES + "original/raw/"
        for name in ("benchmarks/chimes08/host/project.godot", raw + "results.json", raw + "plugin.json",
                     raw + "samples.jsonl", raw + "console.txt"):
            self.assertIn(b"\r\n", files[name])
            self.assertEqual(files[name], (ROOT / name).read_bytes())
        for name, expected in json.loads(files[edge.CHIMES + "replay/manifest.json"])["addon"].items():
            self.assertEqual(sha256(files["godot/addons/gamecue_ai/" + name]).hexdigest(), expected)
        prefix = "benchmarks/results/2026-12-14-"
        direct = json.loads(files[prefix + "launch08/summary.json"])["conditions"]
        strict = json.loads(files[prefix + "absence08/summary.json"])["hosts"]
        for host in ("godot", "unity"):
            prior = direct["prior"]["hosts"][host]["all"]
            novel = direct["novel"]["hosts"][host]["all"]
            self.assertEqual((prior["exact"]["hits"], novel["exact"]["hits"], novel["exact"]["n"]),
                             (221, 218, 256))
            for key, hits, count in (("cancelRecall", 32, 32), ("falseAction", 3, 112), ("activeRecall", 124, 144)):
                self.assertEqual((novel[key]["hits"], novel[key]["n"]), (hits, count))
            self.assertEqual(strict[host]["full"]["exact"]["hits"], 201)
            removed = strict[host]["targetRemoved"]
            self.assertEqual((removed["replacementIds"], removed["replacement"]["n"]), ([125], 112))
        hybrid = json.loads(files[prefix + "context08/attribute/report.json"])["all"]["hybrid"]
        self.assertEqual((hybrid["exact"], hybrid["n"], hybrid["correct"], hybrid["missed"]), (106, 192, 38, 82))

    def test_no_path_traversal_hidden_files_or_executable_entries(self):
        for name in ("../source.py", "benchmarks//a.py", "benchmarks/../a.py", "benchmarks/aux.txt",
                     "benchmarks/COM1.cs", "benchmarks/a./b.py", "benchmarks/.env", "benchmarks/a\\b.json",
                     "C:/secrets.json", "/a.txt", "benchmarks/a:b.py", "secrets.json", "benchmarks/key.exe",
                     "benchmarks/weights.gguf", "benchmarks/x.pyc", "benchmarks/snapshot.dll",
                     "benchmarks/other08/.gitattributes", "benchmarks/chimes08/host/.env",
                     "benchmarks/other08/SHA256SUMS"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                edge.safe_name(name)
        line = next(line for line in self.manifest.read_bytes().splitlines(keepends=True) if b"rows.json" in line)
        write(self.manifest, self.manifest.read_bytes() + line.replace(b"rows", b"Rows"))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            edge.inventory(self.root)
        self.make_inventory()
        write(self.manifest, self.manifest.read_bytes() + line.replace(b"demo08/rows", b"Demo08/extra"))
        with self.assertRaisesRegex(ValueError, "Directory collision"):
            edge.inventory(self.root)

    def test_reject_extra_missing_changed_and_binary_files(self):
        write(self.root / "private.json", b"unrelated")
        self.assertNotIn("private.json", edge.contents(self.root))
        write(self.record.parent / "__pycache__/run.cpython-311.pyc", b"cached")
        self.assertFalse(any(name.endswith(".pyc") for name in edge.contents(self.root)))
        for name in ("extra.json", "other/model.gguf", ".env", "__pycache__/extra.json"):
            extra = write(self.record.parent / name, b"excluded")
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "Unexpected study file"):
                edge.contents(self.root)
            extra.unlink()
        self.record.unlink()
        with self.assertRaises(FileNotFoundError):
            edge.contents(self.root)
        write(self.record, b"[1]")
        with self.assertRaisesRegex(ValueError, "Changed study input"):
            edge.contents(self.root)
        for binary in (b"MZ\x00\x00", b"\xff\xff"):
            self.make_inventory(binary)
            with self.assertRaises(ValueError):
                edge.contents(self.root)

    def test_reject_linked_source_and_destination(self):
        original = self.temp / "original"
        self.record.replace(original)
        try:
            self.record.symlink_to(original)
        except OSError as exc:
            if getattr(exc, "winerror", None) == 1314:
                self.skipTest("Creating symlinks is disabled on this host")
            raise
        with self.assertRaisesRegex(ValueError, "Redirected"):
            edge.contents(self.root)
        self.out.mkdir()
        (self.out / edge.ARCHIVE).symlink_to(original)
        with self.assertRaises(ValueError):
            edge.package(self.out)
        self.assertEqual(original.read_bytes(), b"[]")

    def test_failed_recount_preserves_previous_archive(self):
        prior = write(self.out / edge.ARCHIVE, b"previous")
        with patch.object(edge, "ROOT", self.root), patch.object(subprocess, "run", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                edge.package(self.out, check=True)
        self.assertEqual(prior.read_bytes(), b"previous")
        self.assertEqual(list(self.out.iterdir()), [prior])


if __name__ == "__main__":
    unittest.main()
