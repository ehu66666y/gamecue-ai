"""Local adapter regression with synthetic vectors. No inference, native loading or network."""
from __future__ import annotations

import argparse
from contextlib import ExitStack, redirect_stdout
import io
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
HOME = HERE.parent
sys.path.insert(0, str(HOME / "adaptation"))
import adapt
import encoder

host = encoder.host
SYNTHETIC = {"fixture": "direct-head-v1"}
CHECKS = 0


def check(ok, label):
    global CHECKS
    CHECKS += 1
    if not ok:
        raise AssertionError(label)


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(host.canonical(obj))


def read(path):
    return json.loads(path.read_bytes())


def toy_encoder():
    """Metadata with a single dummy tensor, only for content-based discovery."""
    def name(value):
        return struct.pack("<Q", len(value)) + value

    raw = (struct.pack("<4sIQQ", b"GGUF", 3, 1, 3) +
           name(b"general.architecture") + struct.pack("<I", 8) + name(b"bert") +
           name(b"bert.embedding_length") + struct.pack("<II", 4, 2) +
           name(b"bert.pooling_type") + struct.pack("<II", 4, 1) +
           name(b"fixture") + struct.pack("<IQIQ", 1, 2, 0, 0))
    return raw + bytes(-len(raw) % 32 + 8)


class SyntheticHost:
    """A deliberately distinct cache identity. Never set up a real executable."""
    approved = True
    identity = SYNTHETIC

    def __init__(self, engine, runtime, scratch):
        pass

    def encode(self, source, expected, texts, threads):
        check(host.digest(source) == expected, "encoder digest")
        return {"dimension": 2, "pooling": 1}, [
            [0.0, 1.0] if s == "Uncertain" else
            [1.0, 0.0] if "gate" in s.lower() or "门" in s else [-1.0, 0.0]
            for s in texts]


def fit(source, state, recipe):
    item, = encoder.run([source], state, recipe)["models"]
    check(item["status"] in ("built", "reused"), str(item))
    return item, state / item["artifact"]


def legacy(source, state):
    item, artifact = fit(source, state, HOME / "autofit/example.json")
    # Derived from Preview 11's checked-in station recipe and this synthetic host.
    check(item["seal"] == "bc23b2b4b9f721fa1bb830de75ee8b397be8cf6028e2eab3fa9324d418a19885",
          "published multi-option bytes changed")
    check(set(encoder.godot_files(artifact, item["seal"])) ==
          {"gamecue/profile.json", "gamecue/bundle.json"}, "unchanged Godot layout")
    again, _ = fit(source, state, HOME / "autofit/example.json")
    check(again["reused"] == ["station.ask"] and again["encoded"] == 0, "reuse multi-option")
    check(again["seal"] == item["seal"], "legacy replay")
    original = host.digest
    with patch.object(host, "digest", lambda path: "0" * 64 if path.name == "encoder.py" else original(path)):
        try:
            encoder._open(artifact, item["seal"])
        except ValueError as exc:
            check(str(exc) == "artifact-protocol", "unknown SDK must fail closed")
        else:
            raise AssertionError("accepted a different SDK")
    return read(artifact)["profile"]


def binary(source, state, recipe):
    bundle = encoder.bundle_files()
    check(all(key in bundle for key in ("gate/recipe.json", "encoder_build.json", encoder.SPECIALISTS)),
          "standalone Fit bundle includes the example and compatible dispatcher")
    item, artifact = fit(source, state, recipe)
    seal = item["seal"]
    profile = encoder._open(artifact, seal)["profile"]
    task = profile["tasks"]["yard.gate"]
    check(task["labels"] == ["rest", "approach"], "designated fallback first")
    check(set(task["heads"][0]) == {"direct"}, "binary direct head")
    check(len(task["heads"][0]["direct"]["weights"]) == 2, "two logits")
    check(all(p["policy"] == "direct" for p in task["plans"].values()), "no synthetic review")
    check(item["validation"]["n"] == 6 and not item["validation"]["wrong"], "held-out replay")
    check(item["trained"] == item["calibrated"] == ["yard.gate"], "first fit")
    direct = task["heads"][0]
    strict = encoder.head.calibrate(direct, "control", [([1.0, 0.0], 0, False),
                                                       ([-1.0, 0.0], 1, False)])
    check(strict["wrongActive"] == 0 and strict["wrong"] == 1 and strict["policy"] == "direct",
          "calibration penalizes a wrong action above a missed action")
    check(encoder.head.decide(encoder.head.signal(direct, [1.0, 0.0]), strict["margin"], "direct") == 0,
          "calibrated abstention")
    exported = encoder.godot_files(artifact, seal)
    check(set(exported) == {"gamecue/profile.json", "gamecue/bundle.json", encoder.SPECIALISTS},
          "new dispatcher exported")
    check(adapt.catalog.fingerprint(exported[encoder.SPECIALISTS]) == encoder.SPECIALISTS_SHA,
          "dispatcher digest")
    destination = state / "GateExport"
    argv = ["encoder.py", "export-godot", "--artifact", str(artifact), "--seal", seal,
            "--out", str(destination)]
    with patch.object(sys, "argv", argv), redirect_stdout(io.StringIO()) as stdout:
        try:
            encoder.main()
        except SystemExit as result:
            check(result.code == 0, "export-godot")
    check(json.loads(stdout.getvalue()) == {"files": sorted(exported)}, "CLI lists the dispatcher")
    check(all((destination / key).read_bytes() == data for key, data in exported.items()),
          "CLI exports each nested path")
    for lang, text, suggestion, reason in [
            ("en", "Walk to the gate.", "approach", "ok"),
            ("en", "Uncertain", "rest", "lowConfidence"),
            ("en", "Stop, go to the gate.", "rest", "halted"),
            ("zh-CN", "先别去院门。", "rest", "halted"),
            ("zh-CN", "原地等待。", "rest", "lowConfidence"),
            ("zh-CN", "往院门走。", "approach", "ok")]:
        result = encoder.predict(artifact, source, "yard.gate", lang, text,
                                 engine=None, runtime=None, seal=seal)
        check(result == {"suggestion": suggestion, "reason": reason}, f"{lang} {text}")
    again, _ = fit(source, state, recipe)
    check(again["reused"] == ["yard.gate"] and again["encoded"] == 0 and again["seal"] == seal,
          "binary reuse")
    for phase, change in [
            ("validation", "rescore"), ("recipe", "calibrate"), ("train", "fit")]:
        file = recipe.with_name(phase + ".json")
        cases = read(file)
        if change == "rescore":
            cases[0]["expected"], cases[2]["expected"] = cases[2]["expected"], cases[0]["expected"]
        elif change == "calibrate":
            cases["tasks"][0]["block"]["en"].append("disregard")
        else:
            cases[0]["input"] = "Move toward the west gate."
        write(file, cases)
        row, _ = fit(source, state, recipe)
        if change == "rescore":
            check(not row["trained"] and not row["calibrated"] and not row["encoded"] and row["seal"] == seal,
                  "validation labels must not train")
            check(row["validation"]["wrong"] == 2 and row["validation"]["wrongActive"] == 1,
                  "validation must be rescored")
        elif change == "calibrate":
            check(not row["trained"] and row["calibrated"] == ["yard.gate"] and not row["encoded"],
                  "guard-only changes recalibrate")
            check(row["calibration"]["yard.gate"]["zh-CN"] == item["calibration"]["yard.gate"]["zh-CN"],
                  "unaffected language reused")
        else:
            check(row["trained"] == ["yard.gate"] and row["encoded"] == 1, "new training text")
    return exported


def mixed_tasks(source, state, recipe, multi):
    # Use the exact re-scored gate recipe and the original multi-option task.
    spec = read(recipe)
    station = read(HOME / "autofit/example.json")
    for key in encoder.EXAMPLE:
        if key.startswith("example/"):
            write(recipe.parent / key, read(HOME / "autofit" / key))
    spec["tasks"].extend(station["tasks"])
    mixed = recipe.with_name("mixed.json")
    write(mixed, spec)
    item, artifact = fit(source, state, mixed)
    doc = encoder._open(artifact, item["seal"])
    check(item["reused"] == ["station.ask", "yard.gate"] and not item["encoded"], "reuse both head types")
    check(doc["profile"]["tasks"]["station.ask"] == multi["tasks"]["station.ask"],
          "mixed profile preserves existing three heads and calibration")
    check(doc["protocol"] != encoder.LEGACY_PROTOCOL, "two-option task needs the new dispatcher")
    check(encoder.SPECIALISTS in encoder.godot_files(artifact, item["seal"]), "mixed export dispatcher")
    with patch.object(encoder, "SPECIALISTS_SHA", "0" * 64):
        try:
            encoder.godot_files(artifact, item["seal"])
        except ValueError as exc:
            check(str(exc) == "changed-binary-dispatcher", "reject unknown scripts")
        else:
            raise AssertionError("accepted unverified dispatcher")
    # Calibration changes must not invalidate the other language or the station.
    spec["tasks"][0]["block"]["zh-CN"].append("算了")
    write(mixed, spec)
    again, _ = fit(source, state, mixed)
    check(again["reused"] == ["station.ask"] and not again["trained"] and
          again["calibrated"] == ["yard.gate"], "only recalibrate the affected task")


def overlay_check(root, source, recipe, addon):
    """Exercise the installer against the real pinned addon. No native DLLs in this fixture."""
    tools = adapt.prepare.environment(root / "offline-tools")
    tools["addon"] = addon
    licenses = {}
    for name in ("Licenses/llama.cpp-LICENSE.txt", "Licenses/ggml-LICENSE.txt"):
        path = tools["story"] / name
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(b"test fixture only")
        licenses[name] = host.digest(path)
    state = root / "overlay"
    options = dict(kit=root / "kit", tools=tools, precision="keep")
    # Keep the full addon verification. Model execution is disabled. The test
    # uses no redistributable code or model from a native deployment.
    with patch.dict(adapt.prepare.PINS, {"native": {}, "story": licenses}):
        first = adapt.adapt(source.parent, state, recipe=recipe, **options)
        check(first["status"] == "ready", str(first))
        target = state / first["ready"] / "Godot"
        check(host.digest(target / encoder.SPECIALISTS) == encoder.SPECIALISTS_SHA, "installed dispatcher")
        check(host.digest(target / "gamecue/intent.gguf") == host.digest(source), "selected encoder bytes")
        check(adapt.adapt(source.parent, state, verify_only=True, **options)["status"] == "verified",
              "verify installed candidate")
        previous = (state / "active.json").read_bytes()
        same = adapt.adapt(source.parent, state, recipe=recipe, **options)
        check(same["status"] == "ready" and not same["activeChanged"] and
              same["decisions"]["encoder"][0]["exportReused"], "reuse complete deployment")
        (target / encoder.SPECIALISTS).write_bytes(b"corrupt test copy")
        bad = adapt.adapt(source.parent, state, verify_only=True, **options)
        check(bad.get("error") == "changed_active_artifact" and
              (state / "active.json").read_bytes() == previous, "detect a corrupt installed script")
        other = adapt.adapt(source.parent, root / "old-layout", recipe=HOME / "autofit/example.json", **options)
        check(other["status"] == "ready", str(other))
        base = root / "old-layout" / other["ready"] / "Godot"
        check(host.digest(base / encoder.SPECIALISTS) == adapt.prepare.PINS["addon"]["specialists.gd"],
              "keep the original addon for multi-option-only exports")
        if (HOME / "DevKit" / adapt.ready.RULES).is_file():
            strict = root / "strict"
            result = adapt.adapt(source.parent, strict, kit=HOME / "DevKit", tools=tools,
                                 precision="keep", recipe=recipe)
            check(result["status"] == "ready", str(result))
            selected = strict / result["ready"]
            check(host.digest(selected / adapt.ready.RULES) == adapt.ready.RULES_HASH,
                  "keep the stricter SDK rules")
            check(host.digest(selected / "Godot" / encoder.SPECIALISTS) == encoder.SPECIALISTS_SHA,
                  "use the direct head alongside SDK rules")


def recipe_scope(root, source, recipe):
    models, state = source.parent, root / "active"
    options = dict(precision="keep", kit=root / "kit", tools=root / "tools")
    profiles = root / "profiles.json"
    write(profiles, {host.digest(source): {"prefix": "fixture: "}})
    first = adapt.adapt(models, state, recipe=recipe, profiles=profiles, **options)
    check(first["status"] == "ready", str(first))
    pointer = state / "active.json"
    before = pointer.read_bytes()
    check("retainedRecipeNotChecked" not in first, "new fit should be scored")
    missing = adapt.adapt(models, state, recipe=root / "missing.json", **options)
    check(missing.get("error") == "missing_recipe" and missing["recovery"] == "restore_recipe",
          "missing explicit recipe")
    check(adapt.adapt(root / "missing-inbox", state, recipe=recipe, **options).get("error") ==
          "recipe_requires_encoder", "missing model directory")
    for flag in ("verify_only", "refresh_only"):
        skipped = adapt.adapt(models, state, recipe=recipe, **options, **{flag: True})
        check(skipped.get("error") == "recipe_requires_encoder", f"explicit recipe in {flag}")
    check(pointer.read_bytes() == before, "failed requests preserve selected build")
    source.unlink()
    result = adapt.adapt(models, state, recipe=recipe, plan=True, **options)
    check(result.get("error") == "recipe_requires_encoder", "empty model inbox")
    # Only a motion profile is present. The guard must run before any managed probe.
    data = b"GCG1\x06\x08\x05\x40" + bytes(101)
    (models / "move.bytes").write_bytes(data + bytes.fromhex(adapt.catalog.fingerprint(data)))
    for mode in ({}, {"plan": True}, {"cache_only": True}, {"verify_only": True}, {"refresh_only": True}):
        bad = adapt.adapt(models, state, recipe=root / "changed.json", **options, **mode)
        check(bad.get("error") == "recipe_requires_encoder" and bad.get("recovery") == "resubmit_encoders",
              f"recipe was ignored for {mode}")
        check(not bad["activeChanged"] and pointer.read_bytes() == before, "preserve active build")
    # Copy only probe dependencies so --plan can inspect them without executing a process.
    kit = options["kit"]
    rows = []
    for name in (adapt.roles.CHECK, adapt.roles.GESTURE, adapt.roles.PLAYER, "swap/MotionProbe.cs.txt"):
        target = kit / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(HOME / "DevKit" / name, target)
        rows.append(host.digest(target) + "  " + name + "\n")
    (kit / "SHA256SUMS.txt").write_bytes("".join(rows).encode())
    # An unrelated implicit project config must never be parsed or executed here.
    project = root / "test-home/Project"
    project.mkdir(parents=True)
    (project / "recipe.json").write_bytes(b"not a recipe")
    with patch.object(adapt, "HOME", project.parent):
        for mode, status in [({"plan": True}, "planned"), ({"verify_only": True}, "verified"),
                             ({"refresh_only": True}, "ready")]:
            kept = adapt.adapt(models, state, **mode, **options)
            check(kept["status"] == status and kept.get("retainedRecipeNotChecked") is True, str(kept))
            check(kept["digest"] == first["digest"] if status != "planned" else kept["retained"] == ["encoder"],
                  "no implicit refit")
            check(pointer.read_bytes() == before, "unchanged active deployment")
    with redirect_stdout(io.StringIO()) as result:
        code = adapt.main(["--models", str(models), "--state", str(state), "--kit", str(kit),
                           "--recipe", str(recipe), "--plan", "--json"])
    check(code == 1 and json.loads(result.getvalue())["error"] == "recipe_requires_encoder", "CLI failure")


def engine_check(root, engine, addon, exported, multi):
    folder = root / "engine"
    folder.mkdir()
    # Use the approved portable pair with an isolated data directory.
    for name, pin in (("Godot_v4.8-stable_win64_console.exe", host.CONSOLE),
                      ("Godot_v4.8-stable_win64.exe", host.EDITOR)):
        exe = engine if name.endswith("_console.exe") else engine.with_name(name)
        check(host.digest(exe) == pin, "expected the approved Godot 4.8 Windows x64 pair")
        shutil.copyfile(exe, folder / name)
        check(host.digest(folder / name) == pin, "engine copy")
    (folder / "_sc_").touch()
    game = root / "game"
    scripts = game / "addons/gamecue_ai"
    scripts.mkdir(parents=True)
    for name, pin in adapt.prepare.PINS["addon"].items():
        if not name.endswith(".gd"):
            continue
        check(host.digest(addon / name) == pin, "unexpected addon version " + name)
        if name != "specialists.gd":
            shutil.copyfile(addon / name, scripts / name)
            check(host.digest(scripts / name) == pin, "addon copy " + name)
    for key, value in exported.items():
        target = game / key
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(value)
    write(game / "multi.json", multi)
    shutil.copyfile(HERE / "binary_control.gd", game / "binary_control.gd")
    (game / "project.godot").write_bytes(b'config_version=5\n[application]\nconfig/name="Gate"\n')
    env = {key: value for key, value in os.environ.items()
           if key.upper() in {"SYSTEMROOT", "WINDIR", "SYSTEMDRIVE", "OS", "COMSPEC", "PROCESSOR_ARCHITECTURE"}}
    env.update(dict.fromkeys(("HOME", "TMP", "TEMP", "APPDATA", "LOCALAPPDATA", "USERPROFILE"), str(root)))
    proc = subprocess.run([folder / "Godot_v4.8-stable_win64_console.exe", "--headless",
                           "--path", game, "--log-file", game / "game.log",
                           "--script", "res://binary_control.gd"], cwd=game, env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=45,
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    text = proc.stdout.decode("utf-8-sig", "replace")
    marks = [line for line in text.splitlines() if line.startswith("DIRECT_CONTROL_OK ")]
    check(proc.returncode == 0 and len(marks) == 1 and "ERROR:" not in text and "leaked at exit" not in text,
          "headless Godot failed\n" + text[-2200:])
    return int(marks[0].split()[-1])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--scratch", type=Path, help="Existing parent for a private test directory")
    cli.add_argument("--engine", type=Path, help="Godot 4.8 Windows console executable")
    cli.add_argument("--addon", type=Path, help="Original, verified GameCue tools addon")
    args = cli.parse_args()
    if bool(args.engine) != bool(args.addon):
        cli.error("pass --engine and --addon together")
    with tempfile.TemporaryDirectory(dir=args.scratch, prefix="direct-control-") as work, ExitStack() as stack:
        root = Path(work).resolve()
        source = root / "Models/fixture.gguf"
        source.parent.mkdir()
        source.write_bytes(toy_encoder())
        project = root / "recipe"
        for name in encoder.EXAMPLE:
            if name.startswith("gate/"):
                write(project / Path(name).name, read(HOME / "autofit" / name))
        recipe = project / "recipe.json"
        stack.enter_context(patch.object(adapt, "HOME", root / "test-home"))
        stack.enter_context(patch.object(host, "Host", SyntheticHost))
        stack.enter_context(patch.object(host, "identity", return_value=SYNTHETIC))
        # No unrequested probe may execute a tool while a synthetic model is active.
        with patch.object(adapt.prepare, "run_checked", side_effect=AssertionError("unexpected child")):
            multi = legacy(source, root / "fit")
            output = binary(source, root / "fit", recipe)
            mixed_tasks(source, root / "fit", recipe, multi)
            if args.addon:
                overlay_check(root, source, recipe, args.addon.resolve(strict=True))
            recipe_scope(root, source, recipe)
        engine = engine_check(root, args.engine, args.addon, output, multi) if args.engine else 0
    print(json.dumps({"python": CHECKS, "godot": engine, "synthetic": True, "inference": False}))


if __name__ == "__main__":
    main()
