"""Reproduce the shipped profile. Pass --engine for an isolated Godot/Python parity run."""
import argparse
import io
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from gamecue_fit import turn_model as model

INVALID = ["", "   ", "?!！", "#####", "<label>", "a" * 257, "你好\n你好", "can\u202e you",
           "拿" + "🎨" * 128, "zzqvxt"]


class TurnTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = model.read_rows(model.DATA)
        cls.profile = json.loads(model.PROFILE.read_bytes())

    def test_export(self):
        actual = model.serialize(model.fit(list(reversed(self.rows["train"]))))
        self.assertEqual(actual, model.PROFILE.read_bytes())
        self.assertLessEqual(len(actual), model.MAX_PROFILE)
        self.assertTrue(0 < len(self.profile["weights"]) <= model.MAX_FEATURES)
        for row in self.profile["weights"].values():
            self.assertEqual(len(row), 5)
            self.assertTrue(all(type(x) is int and -127 <= x <= 127 for x in row))

    def test_held_out_scenes(self):
        self.assertEqual(len(self.rows["train"]), 320)
        report = model.evaluate(self.profile, self.rows["validation"])
        self.assertEqual((report["correct"], report["total"], report["false_requests"]), (73, 80, 2))
        self.assertEqual(report["languages"], {"zh": {"correct": 36, "total": 40},
                                               "en": {"correct": 37, "total": 40}})
        self.assertEqual(report["confusion"], [[13, 1, 0, 0, 2, 0], [0, 15, 0, 1, 0, 0],
                                               [0, 1, 15, 0, 0, 0], [0, 0, 0, 16, 0, 0],
                                               [2, 0, 0, 0, 14, 0]])
        # These repeated held-out nouns must never enter the vocabulary.
        for key in ("lantern", "ribbon", "scissors", "灯 芯", "缎 带"):
            self.assertNotIn(key, self.profile["weights"])

    def test_input_boundaries(self):
        for line in INVALID:
            self.assertEqual(model.predict(self.profile, line), {})
        self.assertEqual(model.predict({}, "Bring it here"), {})
        self.assertEqual(model.tokens("A12，你 DON'T！"), ("a12", "你", "don", "t", "!"))
        self.assertEqual(model.tokens("Don't"), model.tokens("DON’T"))
        self.assertEqual(model.features(("hat", "hat")), ("^ hat", "hat", "hat $", "hat hat"))
        self.assertEqual(model.predict(self.profile, "帮我递一块陶泥")["label"], "request")
        self.assertEqual(model.predict(self.profile, "Stop. Leave the paper there.")["label"], "cancel")

    def test_scores_and_ties(self):
        p = {"weights": {"a": [127, 127, 0, -127, 0]}, "scale": 0.01}
        out = model.predict(p, "a")
        self.assertEqual((out["label"], out["margin"]), ("request", 0))
        self.assertAlmostEqual(out["score"], 1 / (2 + 2 * math.exp(-1.27) + math.exp(-2.54)))
        for _, _, text in self.rows["validation"]:
            result = model.predict(self.profile, text)
            self.assertTrue(0 <= result["margin"] <= result["score"] <= 1)

    def test_csv_guards(self):
        class Input:
            st_size = 200

            def stat(self):
                return self

            def open(self, *args, **kwargs):
                return io.StringIO("split,scene,language,label,text\ntrain,shop,en,request,Fetch it\n" + extra)

        for extra, reason in [
                ("validation,shop,zh,aside,热闹", "scene crosses"),
                ("validation,pier,en,history,FETCH IT!", "duplicate"),
                ("train,shop,en,walk,Walk", "invalid"),
                ("train,shop,zh,cancel,<>", "invalid"),
                ("train,shop,zh,cancel", "five fields"),
                ("", "all five")]:
            with self.assertRaisesRegex(ValueError, reason):
                model.read_rows(Input())


DRIVER = r'''extends SceneTree
const Model := preload("res://turn_model.gd")
var failures := 0

func check(ok: bool, label: String) -> void:
    if not ok:
        failures += 1
        printerr("FAIL ", label)

func _initialize() -> void:
    var model := Model.new()
    check(model.predict("拿给我").is_empty(), "no loaded profile")
    check(model.load_profile("res://model.json"), "load")
    var rows: Array = JSON.parse_string(FileAccess.get_file_as_string("res://parity.json"))
    for row in rows:
        var result := model.predict(row[0])
        if row[1].is_empty():
            check(result.is_empty(), row[0])
        else:
            check(result.get("label") == row[1].label and absf(result.score - row[1].score) < 0.0000001
                and absf(result.margin - row[1].margin) < 0.0000001, row[0])
    for name in ["absent", "large", "fractional", "overflow", "no_signal", "scale", "bad_labels", "bad_row"]:
        check(model.load_profile("res://model.json"), "reload")
        check(not model.load_profile("res://" + name + ".json"), name)
        check(model.predict("bring me the box").is_empty(), "clear failed reload " + name)
    print("GAMECUE_TURN_MODEL rows=", rows.size(), " failures=", failures)
    quit(2 if failures else 0)
'''


def godot_parity(engine):
    """Build a disposable project containing only the text head and reviewed inputs."""
    profile = json.loads(model.PROFILE.read_bytes())
    parts = model.read_rows(model.DATA)
    texts = [text for rows in parts.values() for _, _, text in rows]
    texts += INVALID + ["BRING me a map！", "What’s that？", "别拿 A12，拿 B3", "🎨 早安!"]
    outputs = [[text, model.predict(profile, text)] for text in texts]
    artifacts = ROOT / ".artifacts"
    artifacts.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=artifacts, prefix="turn-model-") as tmp:
        folder = Path(tmp)
        (folder / "project.godot").write_text('config_version=5\n[application]\nconfig/name="Turn model tests"\n')
        (folder / "turn_model.gd").write_bytes((ROOT / "godot/addons/gamecue_ai/turn_model.gd").read_bytes())
        (folder / "test.gd").write_text(DRIVER, encoding="utf-8")
        (folder / "parity.json").write_text(json.dumps(outputs, ensure_ascii=False), encoding="utf-8")
        (folder / "model.json").write_bytes(model.PROFILE.read_bytes())
        (folder / "large.json").write_bytes(b" " * (model.MAX_PROFILE + 1))
        for name, override in [
                ("fractional", {"weights": {"x": [0, 1, 2, 3.5, 4]}}),
                ("overflow", {"weights": {"x": [0, 1, 2, 128, 4]}}),
                ("no_signal", {"weights": {"x": [1, 1, 1, 1, 1]}}),
                ("scale", {"scale": 0}),
                ("bad_labels", {"labels": list(reversed(model.LABELS))}),
                ("bad_row", {"weights": {"x": [1, 2]}})]:
            (folder / (name + ".json")).write_text(json.dumps(profile | override, ensure_ascii=False), encoding="utf-8")
        run = subprocess.run([engine.resolve(strict=True), "--headless", "--path", folder, "--script", "res://test.gd"],
                             cwd=folder, env={**os.environ, "APPDATA": tmp, "LOCALAPPDATA": tmp, "HOME": tmp,
                                              "XDG_DATA_HOME": tmp}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             encoding="utf-8", errors="replace", timeout=60,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        marker = f"GAMECUE_TURN_MODEL rows={len(texts)} failures=0"
        if run.returncode or "ERROR:" in run.stdout or marker not in run.stdout:
            raise RuntimeError(run.stdout[-1800:])
        print(marker)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path)
    args, other = parser.parse_known_args()
    if not unittest.main(argv=[sys.argv[0], *other], exit=False).result.wasSuccessful():
        raise SystemExit(1)
    if args.engine:
        godot_parity(args.engine)
