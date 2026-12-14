"""Exercise the Windows archive boundaries using tiny local fixtures. No engine or model required."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import package_fitted as release


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not isinstance(data, bytes):
        data = (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode()
    path.write_bytes(data)
    return path


class PackageTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.out = self.root / "dist"
        self.player, self.kit = self.root / "export", self.root / "kit"
        self.engine = write(self.root / "fake.console.exe", b"no executable")
        self.models = self.kit / "gamecue"
        self.native = self.kit / release.NATIVE
        self.notices = self.player / "Licenses"
        for name in release.NOTICES:
            write(self.notices / name, b"retain " + name.encode())
        for name in ("LICENSE", "NOTICE", "AUTHORS.md"):
            shutil.copyfile(ROOT / name, self.notices / name)
        shutil.copyfile(ROOT / "native/THIRD-PARTY.md", self.notices / "THIRD-PARTY.md")
        shutil.copyfile(ROOT / "native/PLAYER.txt", self.player / release.PLAY)
        write(self.player / "GameCueAI.exe", b"0" * 8192)
        for name in release.DLLS | {"ggml-cpu-zen4.dll"}:
            shutil.copyfile(write(self.native / name, name.encode()), self.player / name)
        shutil.copyfile(self.notices / "OpenMP.txt", self.native / "LICENSE-LLVM-OpenMP")
        write(self.native / "gamecue.gdextension", b"extension")
        write(self.kit / release.ADDON / "client.gd", b"stale plugin")
        write(self.kit / ".env", b"private")
        write(self.kit / "unselected-f16.gguf", b"unused")
        origins, records, models = {}, [], []
        for lang, name, precision in (("zh", "intent.gguf", "Q4_K_M"), ("en", "peer1.gguf", "Q8_0")):
            path = write(self.models / name, lang.encode())
            origins[lang] = {"sha256": "original-" + lang}
            row = {"bytes": path.stat().st_size, "sha256": release.digest(path)}
            records.append({"sourceSha256": origins[lang]["sha256"], "selected": precision,
                            "candidates": [{"precision": precision, **row}]})
            models.append({"file": name, **row})
        write(self.notices / "Models/sources.json", origins)
        self.profile = {"models": [r["sha256"] for r in models], "tasks": {
            task: {"plans": {lang: {"costUs": [11, 20]} for lang in ("zh-CN", "en")}, "heads": [1, 2]}
            for task in ("ferry.ask", "ferry.guide")}}
        reference = write(self.root / "reference.json", self.profile)
        training = write(self.root / "training.json", {"models": records, "threadsPerEncoder": 2,
                         "profile": {"sha256": release.digest(reference)},
                         "routing": {k: v["plans"] for k, v in self.profile["tasks"].items()}})
        self.profile["tasks"]["ferry.ask"]["plans"]["en"]["costUs"] = [15, 22]
        self.bundle = {"version": 1, "runtime": "llama.cpp", "storage": "packed", "threads": 2,
                       "intent": models[0], "profile": {"peers": models[1:]}}
        self.save_fit()
        self.enterContext(patch.object(release, "OUT", self.out))
        self.enterContext(patch.object(release, "TRAINING", training))

    def save_fit(self):
        profile = write(self.models / "profile.json", self.profile)
        self.bundle["profile"].update(bytes=profile.stat().st_size, sha256=release.digest(profile))
        shutil.copyfile(write(self.models / "bundle.json", self.bundle), self.notices / "model-manifest.json")

    def publish(self, **kwargs):
        release.package(self.player, self.kit, self.engine, **kwargs)

    def test_fresh_extractions_and_install(self):
        def simulate(cmd, **options):
            if cmd[0] == sys.executable and "--player" in cmd:
                self.assertTrue(cmd[-1].is_file())
                self.assertNotEqual(cmd[-1].parent, self.player)
            if "--kit" in cmd:
                self.assertEqual({p.name for p in cmd[-1].iterdir()}, {"addons", "gamecue"})
                self.assertTrue((cmd[-1] / release.NATIVE / "gamecue.dll").is_file())
            if cmd[0] == self.engine:
                self.assertTrue((options["cwd"] / "project.godot").is_file())
                self.assertTrue(Path(options["env"]["APPDATA"]).is_relative_to(self.out))
            report = 'GAMECUE_SPECIALISTS {"ok":true,"checks":[[[1,2]],[[1,2]]]}'
            if "--check-cabin" in cmd:
                report = 'GAMECUE_HOUSE {"ok":true,"model":[[true,"clarify",100],[true,"clarify",120]]}'
            return subprocess.CompletedProcess(cmd, 0, report, "")

        with patch.object(subprocess, "run", side_effect=simulate) as calls, patch("builtins.print"):
            self.publish()
        self.assertEqual(calls.call_count, 5)
        self.assertIn("--editor", calls.call_args_list[2].args[0])
        self.assertIn("--check-cabin", calls.call_args_list[3].args[0])
        self.assertIn("--check-specialists", calls.call_args_list[4].args[0])
        self.assertEqual(len(list(self.out.iterdir())), 2)
        for path in self.out.glob("*.zip"):
            with zipfile.ZipFile(path) as archive:
                files = {n.removeprefix(path.stem + "/"): archive.read(n) for n in archive.namelist()}
            self.assertNotIn(".env", files)
            self.assertNotIn("unselected-f16.gguf", files)
            self.assertIn(b"No generative model is included", files["README.md"])
            for name in release.NOTICES:
                self.assertEqual(files["Licenses/" + name], (self.notices / name).read_bytes())
            if "Fitted-Kit" in path.stem:
                self.assertIn(f'config/version="{release.VERSION}"'.encode(), files["project.godot"])
                for name in release.FIRST_FILES:
                    self.assertEqual(files[release.FIRST_SCENE + name],
                                     (ROOT / "godot" / release.FIRST_SCENE / name).read_bytes())
                for name in ("client.gd", "frame_policy.gd", "actor_journal.gd", "behavior_heads.gd", "crowd.gd",
                             "nav_approach_3d.gd", "cuepack.gd", "cuepack_schema.gd", "scope.gd"):
                    self.assertEqual(files[release.ADDON + name], (ROOT / "godot" / release.ADDON / name).read_bytes())
                for name in ("demo/crowd.tscn", "demo/crowd.gd", "demo/crowd_scenario.gd", "demo/companion_session.gd",
                             "demo/room_history.gd", "demo/scoped_session.gd", "data/behavior.json", "data/phrasing.json"):
                    self.assertEqual(files[name], (ROOT / "godot" / name).read_bytes())
                for stem in ("demo/grounded_session", release.ADDON + "grounded",
                             release.ADDON + "role_signals", release.ADDON + "role_data",
                             "demo/scene_session", release.ADDON + "scene_turns", release.ADDON + "scene_data",
                             release.ADDON + "command_language", release.ADDON + "live_commands"):
                    for suffix in (".gd", ".gd.uid"):
                        name = stem + suffix
                        self.assertEqual(files[name], (ROOT / "godot" / name).read_bytes())
                for name in ("docs/COMMANDS.md", "docs/COMMANDS.zh-CN.md", "docs/CUEPACK.md",
                             "examples/cuepack/rain.cuepack", "examples/cuepack/cabin.json",
                             "examples/cuepack/ferry.json"):
                    self.assertEqual(files[name], (ROOT / name).read_bytes())
                self.assertFalse(any(n.startswith(("benchmarks/", "tests/", "tools/")) or
                                     n.endswith((".tsv", ".jsonl")) for n in files))
                self.assertEqual(files["gamecue/profile.json"], (self.models / "profile.json").read_bytes())
                self.assertIn(b"extends Label", files["README.md"])
                self.assertEqual({n for n in files if n.endswith(".gguf")}, {"gamecue/intent.gguf", "gamecue/peer1.gguf"})
            else:
                self.assertIn("GameCueAI.exe", files)
                self.assertFalse(any(n.endswith(".gguf") for n in files))
                self.assertFalse(any(n.startswith(("examples/", "docs/", "benchmarks/", "tests/")) for n in files))

    def test_export_can_choose_one_thread_without_changing_kit(self):
        path = self.notices / "model-manifest.json"
        write(path, {**self.bundle, "threads": 1})
        _, project = release.collect(self.player, self.kit)
        self.assertEqual(json.loads(project["gamecue/bundle.json"].read_text("utf-8"))["threads"], 1)
        self.assertEqual(json.loads((self.models / "bundle.json").read_text("utf-8"))["threads"], 2)
        for change in ({"threads": 8}, {"threads": True}, {"unexpected": 1}):
            write(path, {**self.bundle, **change})
            with self.assertRaises(ValueError):
                release.collect(self.player, self.kit)

    def test_unexpected_or_tampered_input(self):
        for path in (self.player / ".env", self.notices / "Models/secret.txt", self.native / "other.dll",
                     self.models / "weights-f16.gguf"):
            with self.subTest(path=path):
                write(path, b"extra")
                with self.assertRaises(ValueError):
                    release.collect(self.player, self.kit)
                path.unlink()
        write(self.models / "peer1.gguf", b"XX")
        with self.assertRaisesRegex(ValueError, "encoder"):
            release.collect(self.player, self.kit)

    def test_modified_heads_even_with_consistent_manifest(self):
        self.profile["tasks"]["ferry.ask"]["heads"][0] = 9
        self.save_fit()
        with self.assertRaisesRegex(ValueError, "heads"):
            release.collect(self.player, self.kit)

    def test_wrong_encoder_or_generation_role(self):
        self.bundle["generate"] = self.bundle["intent"]
        self.save_fit()
        with self.assertRaisesRegex(ValueError, "Bundle"):
            release.collect(self.player, self.kit)

    def test_missing_cabin_checks_cannot_publish(self):
        with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "", "")):
            with self.assertRaisesRegex(RuntimeError, "Missing Rain House"):
                self.publish()
        self.assertEqual(list(self.out.iterdir()), [])

    def test_incomplete_godot_report_cannot_publish(self):
        report = ('GAMECUE_HOUSE {"ok":true,"model":[[true,"clarify",100],[true,"clarify",120]]}\n'
                  'GAMECUE_SPECIALISTS {"ok":true,"checks":[[[1,2]]]}')
        with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 0, report, "")):
            with self.assertRaisesRegex(RuntimeError, "bilingual checks"):
                self.publish()
        self.assertEqual(list(self.out.iterdir()), [])

    def test_changed_runtime_or_missing_notice(self):
        write(self.player / "gamecue.dll", b"stale")
        with self.assertRaisesRegex(ValueError, "gamecue.dll"):
            release.collect(self.player, self.kit)
        (self.notices / "Models/BGE-LICENSE.txt").unlink()
        with self.assertRaisesRegex(ValueError, "BGE-LICENSE"):
            release.collect(self.player, self.kit)

    def test_safe_replacement_and_failure(self):
        paths = [write(self.out / f"GameCueAI-Windows-{tier}-{release.VERSION}.zip", tier.encode())
                 for tier in ("Full", "Fitted-Kit")]
        original = [p.read_bytes() for p in paths]
        with self.assertRaises(FileExistsError):
            self.publish()
        with patch.object(release, "verify", side_effect=RuntimeError("smoke failed")), self.assertRaises(RuntimeError):
            self.publish(replace=True)
        self.assertEqual(original, [p.read_bytes() for p in paths])
        link = os.link

        def fail_second(src, dst):
            if src == paths[1]:
                raise OSError("busy")
            link(src, dst)

        with patch.object(release, "verify"), patch.object(os, "link", side_effect=fail_second), self.assertRaises(OSError):
            self.publish(replace=True)
        self.assertEqual(original, [p.read_bytes() for p in paths])
        self.assertEqual(set(self.out.iterdir()), set(paths))


if __name__ == "__main__":
    unittest.main()
