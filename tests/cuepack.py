"""Offline pack checks. Add --engine PATH to run two isolated Godot 4.8 scene replays."""
import argparse
import copy
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "examples/cuepack"
sys.path.insert(0, str(ROOT / "tools/gamecue_fit"))
import cuepack as cp

ENGINE = None


def raw_pack(meta, records, change=None):
    """Rehash malformed data too, so the semantic checks must stand on their own."""
    names = [*cp.FILES, cp.HEAD]
    lines = [cp.canonical(records[name]) for name in names]
    if change == "duplicate":
        lines[0] = lines[0].replace(b'{"arrive":', b'{"arrive":{},"arrive":', 1)
    elif change == "precision":
        lines[2] = lines[2].replace(b"0.75", b"0.1234567891", 1)
    entries = [{"name": name, "sha256": cp.sha(raw), "bytes": float(len(raw))} for name, raw in zip(names, lines)]
    if change == "path":
        entries[0]["name"] = "../plugin.gd"
    if change == "size":
        entries[0]["bytes"] += 1
    header = cp.canonical({**meta, "files": entries})
    return b"\n".join([b"CUEPACK/1 " + cp.sha(header).encode(), header, *lines, b""])


def fixtures():
    src = SAMPLE / "source"
    meta = cp.parse((src / cp.META).read_bytes())
    records = {n: cp.parse((src / n).read_bytes()) for n in (*cp.FILES, cp.HEAD)}
    packed = cp.encode(meta, records)
    upgrade = copy.deepcopy(records)
    upgrade[cp.HEAD]["weights"] = [[0.577903, 1e-7], [-0.0, 0.987654321]]
    good = {"rain": packed, "upgrade": cp.encode({**meta, "revision": 2}, upgrade),
            "nohead": cp.encode(meta, {n: records[n] for n in cp.FILES})}
    stale = copy.deepcopy(records)
    stale[cp.HEAD]["bindingSha256"] = "0" * 64
    good["stale"] = cp.encode(meta, stale)
    invalid = {"version": raw_pack({**meta, "version": 2.0}, records),
               "tamper": packed.replace(b"Wait,", b"Stay,"),
               "tamper_header": packed.replace(b"rain_greeting", b"rain_Greeting"),
               "bad_utf8": packed.replace(b"rain_greeting", b"rain_\xffreeting"),
               "unknown": raw_pack({**meta, "save": {}}, records),
               "extra": packed + b"extra\n", "oversize": b"x" * (cp.MAX_PACK + 1),
               "depth": b"CUEPACK/1 " + cp.sha(b"[" * 15).encode() + b"\n" + b"[" * 15 + b"\n" * 5,
               "zip": b"PK\x03\x04" + packed}
    for kind in ("duplicate", "path", "size", "precision"):
        invalid[kind] = raw_pack(meta, records, kind)
    for name, nested, value in (
        ("url", ["vocabulary.json", "arrive", "en", "prompt"], "https://example.com"),
        ("expression", ["vocabulary.json", "arrive", "en", "prompt"], "run()"),
        ("absolute", ["vocabulary.json", "arrive", "en", "prompt"], "D:/personal.txt"),
        ("unicode", ["vocabulary.json", "arrive", "en", "prompt"], "hi\u202e"),
        ("missing_locale", ["vocabulary.json", "wait"], {}),
        ("bad_action", ["reactions.json", 0, "beats", 0, "intentId"], "missing"),
        ("script", ["reactions.json", 1, "script"], "extra"),
        ("bad_tag", ["reactions.json", 0, "exclude"], ["rain"]),
        ("bad_time", ["reactions.json", 1, "cooldownMs"], -1.0),
        ("duplicate_channel", ["clips.json", "clips", 0, "channels"], records["clips.json"]["clips"][0]["channels"] * 2),
        ("bad_value", ["clips.json", "clips", 0, "channels", 0, "keys", 1, "value"], 1.1),
        ("failed_test", ["checks.json", 0, "expected"], ["welcome"]),
        ("bad_width", [cp.HEAD, "encoder", "width"], 3.0),
        ("unbound_label", [cp.HEAD, "labels"], ["arrive", "unknown"]),
        ("invalid_digest", [cp.HEAD, "encoder", "modelSha256"], "g" * 64),
    ):
        modified = copy.deepcopy(records)
        obj = modified
        for key in nested[:-1]:
            obj = obj[key]
        obj[nested[-1]] = value
        invalid[name] = raw_pack(meta, modified)
    # Exercise Godot's typed comparisons against malformed JSON, including rehashed input.
    def nested(obj):
        if isinstance(obj, dict):
            for k, v in obj.items():
                yield (k,)
                yield from ((k, *path) for path in nested(v))
        elif isinstance(obj, list) and obj:
            yield (0,)
            yield from ((0, *path) for path in nested(obj[0]))

    original = {cp.META: meta, **records}
    for path in nested(original):
        for value in (None, True, [], {}, "z", 1.0):
            mod = copy.deepcopy(original)
            target = mod
            for key in path[:-1]:
                target = target[key]
            target[path[-1]] = value
            if not isinstance(mod[cp.META], dict):
                continue
            blob = raw_pack(mod[cp.META], mod)
            try:
                cp.check(blob)
            except ValueError:
                invalid["type" + str(len(invalid))] = blob
    return good, invalid


def replay(root, scene, good, invalid):
    folder = root / scene
    project = folder / "project"
    home = folder / "user"
    home.mkdir(parents=True)
    (project / "invalid").mkdir(parents=True)
    for name, blob in good.items():
        (project / (name + ".cuepack")).write_bytes(blob)
    for name, blob in invalid.items():
        (project / "invalid" / (name + ".cuepack")).write_bytes(blob)
    shutil.copyfile(SAMPLE / (scene + ".json"), project / "binding.json")
    shutil.copyfile(SAMPLE / "example-encoder.json", project / "encoder.json")
    # Copy just this map's application dependencies. Never stage native binaries, weights or test corpora.
    godot = ROOT / "godot"
    boot = f"demo/{scene}.tscn"
    modules = {boot, "tests/cuepack.gd", "addons/gamecue_ai/client.gd"}
    assets = ("cabin.json", "relations.json", "side_dialogue.json", "phrasing.json") if scene == "cabin" else (
        "ferry.json", "ferry.en.json", "side_dialogue.json", "edge/motion.json", "edge/clips.json",
        "edge/personality.json", "edge/control.json", "edge/control.en.json")
    for name in assets:
        source = godot / "data" / name
        if source.exists():
            dest = project / "data" / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, dest)
    while modules:
        name = modules.pop()
        target = project / name
        if target.exists():
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(godot / name, target)
        # A preloaded child scene must exist at parse time, even if the user
        # never opens that room. Navigation links alone don't need staging.
        source = target.read_text("utf8")
        modules.update(re.findall(r'preload\(\s*"res://(demo/[a-zA-Z0-9_]+\.tscn)"\s*\)', source))
        modules.update(re.findall(r'res://((?:demo|addons/gamecue_ai)/[a-zA-Z0-9_]+\.gd)"', source))
    (project / "project.godot").write_text(
        f'config_version=5\n[application]\nconfig/name="Cuepack-{scene}"\nrun/main_scene="res://{boot}"\n'
        '[autoload]\nGameCueAI="*res://addons/gamecue_ai/client.gd"\n[display]\n'
        'window/size/viewport_width=1000\nwindow/size/viewport_height=600\n', encoding="utf8")
    env = os.environ.copy()
    for key in ("APPDATA", "LOCALAPPDATA", "XDG_DATA_HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME"):
        env[key] = str(home)
    command = [ENGINE, "--headless", "--path", project, "--quit-after", "120", "--script", "res://tests/cuepack.gd"]
    run = subprocess.run(command, cwd=project, env=env, capture_output=True, encoding="utf8", errors="replace",
                         timeout=60, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    log = run.stdout + run.stderr
    if run.returncode or "ERROR:" in log or "CUEPACK_RESULT " not in run.stdout:
        raise RuntimeError(scene + "\n" + log[:2300])
    result = json.loads(run.stdout.split("CUEPACK_RESULT ", 1)[1].splitlines()[0])
    print(json.dumps(result, sort_keys=True))
    return result


class PackTests(unittest.TestCase):
    def test_source_matches_pack(self):
        blob = cp.build(SAMPLE / "source")
        self.assertEqual(blob, (SAMPLE / "rain.cuepack").read_bytes())
        self.assertEqual("check_host_encoder", cp.check(blob)["head"])
        self.assertEqual(b"[1.0,0.0,0.0000001]", cp.canonical([1, -0.0, 1e-7]))
        with self.assertRaises(ValueError):
            cp.canonical(0.1234567891)

    def test_altered_records(self):
        good, invalid = fixtures()
        self.assertEqual("absent", cp.check(good["nohead"])["head"])
        self.assertEqual("disabled_binding", cp.check(good["stale"])["head"])
        for case, blob in invalid.items():
            with self.subTest(case=case), self.assertRaises(ValueError):
                cp.check(blob)

    def test_unexpected_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "source"
            shutil.copytree(SAMPLE / "source", src)
            (src / "extra.gd").write_text("unused")
            with self.assertRaises(ValueError):
                cp.build(src)

    def test_godot(self):
        if not ENGINE:
            self.skipTest("supply --engine to exercise both scenes")
        good, invalid = fixtures()
        work = ROOT / ".artifacts/cuepack06"
        work.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=work) as td:
            results = [replay(Path(td), scene, good, invalid) for scene in ("ferry", "cabin")]
        self.assertEqual(["lin", "mei"], [r["actor"] for r in results])
        self.assertEqual(["shift", "accent"], [r["slot"] for r in results])
        for r in results:
            self.assertEqual(0, r["failures"])
            self.assertEqual(cp.sha(good["rain"]), r["sha256"])
            self.assertEqual([0, 0.5, 0.75, -0.125, 0], r["poses"])
            self.assertGreater(r["checks"], 45 + len(invalid))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--engine", type=Path)
    args, rest = parser.parse_known_args()
    ENGINE = args.engine.resolve(strict=True) if args.engine else None
    unittest.main(argv=[sys.argv[0], *rest])
