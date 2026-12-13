"""Replay the Rain House room in Godot, or verify a recorded run with Python alone."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DEFAULT = HERE / "results/2026-12-13-cabin/records.json"
SOURCES = ["benchmarks/cabin-inputs.json", "benchmarks/cabin-generalization.json", "benchmarks/cabin_probe.gd",
           "examples/cabin/replay.json", "godot/data/cabin.json", "godot/demo/cabin_world.gd",
           "godot/tests/interactions.gd", "godot/tests/simulate.gd"] + [
               "godot/addons/gamecue_ai/" + name + ".gd" for name in
               ("interaction", "smart_object", "affordances", "rules", "client", "requests", "bundle")]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text("utf-8"))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def source_hashes(phase):
    files = {name: ROOT / name for name in SOURCES}
    if phase == "initial":
        files["godot/data/cabin.json"] = DEFAULT.parent / "initial-recipe.json"
        files["godot/demo/cabin_world.gd"] = DEFAULT.parent / "initial-world.gd"
    if phase == "followup":
        files["benchmarks/cabin-generalization.json"] = HERE / "cabin-followup.json"
    return {name: digest(path) for name, path in files.items()}


def collect(engine, kit, phase):
    result = {"schema": 1, "sources": source_hashes(phase), "engine": digest(engine)}
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        project = root / "room"
        shutil.copytree(ROOT / "godot", project, ignore=shutil.ignore_patterns(".godot", "native", "gamecue"))
        env = dict(os.environ, APPDATA=tmp, LOCALAPPDATA=tmp, HOME=tmp,
                   GAMECUE_CABIN_CASES=str(HERE / "cabin-inputs.json"))

        def run(script, prefix, *args):
            command = [engine, "--headless", "--path", project]
            command.extend(["--script", "res://" + script] if script else ["--editor", "--quit"])
            p = subprocess.run([*command, *args], env=env, cwd=project, capture_output=True, timeout=90,
                               encoding="utf-8", errors="replace", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            log = p.stdout + p.stderr
            require(not p.returncode and "ERROR:" not in log and "FAIL:" not in log, log[-1200:])
            if prefix:
                data, = (line[len(prefix):] for line in log.splitlines() if line.startswith(prefix))
                return json.loads(data)

        result["sweep"] = run("tests/interactions.gd", "GAMECUE_CABIN ")
        trace = ("tests/simulate.gd", "GAMECUE_TRACE ", "--", ROOT / "examples/cabin/replay.json")
        result["trace"] = run(*trace)
        require(result["trace"] == run(*trace), "Trace diverged between launches")
        for folder in ("gamecue", "addons/gamecue_ai/native"):
            shutil.copytree(kit / folder, project / folder)
        runtime = project / "addons/gamecue_ai/native/gamecue.dll"
        result["runtime"] = digest(runtime)
        result["encoder"] = digest(project / "gamecue/intent.gguf")
        shutil.copyfile(HERE / "cabin_probe.gd", project / "probe.gd")
        shutil.copyfile(HERE / ("cabin-followup.json" if phase == "followup" else "cabin-generalization.json"), project / "trials.json")
        run(None, None)
        result["probes"] = run("probe.gd", "GAMECUE_PROBE ")
    return result


def verify(data, phase):
    print("Cabin", phase)
    require(data["schema"] == 1 and data["sources"] == source_hashes(phase), "Inputs changed")
    base = read(HERE / "results/2026-12-13-specialists/live/limits.json")
    require(data["runtime"] == base["runtime"] and data["encoder"] == base["models"][0] and
            data["engine"] == base["engine"], "Engine, embedding model or native runtime changed")
    sweep = data["sweep"]
    require(sweep["checks"] == 230 and sweep["failures"] == 0, "Engine checks failed")
    labels = read(HERE / "cabin-inputs.json")
    rows = sweep["records"]["language"]
    expected = [[loft, i, r[1], r[1]] for loft in (False, True) for i, r in enumerate(labels)]
    require(len(labels) == 36 and [r[:4] for r in rows] == expected, "Regression label mismatch")
    physics = sweep["records"]["physics"]
    require(len(physics) == 24, "Missing simulations")
    for i, row in enumerate(physics):
        mask, goal = i // 3, i % 3
        blocked = bool(mask & (1 << goal))
        wanted = ["blocked", "blocked", "failed"][goal] if blocked else "succeeded"
        why = ["locked", "wet", "crate"][goal] if blocked else "verified"
        require(row[:7] == [mask, ("cabin.red", "wood", "exit")[goal], wanted, why,
                            int(goal == 0 and not blocked), goal == 1 and not blocked, goal == 2 and not blocked],
                f"Bad world delta at row {i}")
        require(0 <= row[7] <= 360, "Non-terminating trial")
    trace = data["trace"]
    require(len(trace) == len(read(ROOT / "examples/cabin/replay.json")) == 21, "Wrong trace length")
    require([trace[i]["result"]["reason"] for i in (3, 7, 11, 14, 19)] ==
            ["locked", "changed", "verified", "wet", "crate"], "Trace result mismatch")
    require(trace[19]["x"] < 748 and trace[-1]["world"]["inventory"] == ["cabin.blue"] and
            trace[-1]["epoch"] > trace[0]["epoch"] and trace[-1]["result"] == {}, "Reload or blockage mismatch")
    cases = read(HERE / ("cabin-followup.json" if phase == "followup" else "cabin-generalization.json"))
    require(len(cases) == 32 and len(data["probes"]) == 64, "Unexpected generalization set")
    print("Verified 230 engine checks including 72 reference resolutions and 24 physics scenarios. Trace length 21.")
    for mode in ("rules", "retrieval"):
        batch = [r for r in data["probes"] if r[0] == mode]
        require([r[1:3] for r in batch] == [[i, c[1]] for i, c in enumerate(cases)], "Probe labels changed")
        for _, i, _, got, us, search, used in batch:
            require(got in ("red", "blue", "wood", "exit", "none", "clarify") and us >= 0 and
                    (not used or (mode == "retrieval" and search and got == "clarify")), f"Invalid row {i}")
        misses = [r for r in batch if r[2] != r[3]]
        print(mode, "correct", len(batch) - len(misses), "wrong concrete proposals",
              sum(r[3] not in ("none", "clarify") for r in misses), "searches", sum(r[5] for r in batch),
              "model shortlists", sum(r[6] for r in batch), "p95 us", sorted(r[4] for r in batch)[30])
        print("Mismatches (zero-based case, expected, actual)", [r[1:4] for r in misses])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    for key in ("engine", "kit", "out"):
        parser.add_argument("--" + key, type=Path)
    parser.add_argument("--phase", choices=("initial", "records", "followup"))
    args = parser.parse_args()
    if args.check and not (args.engine or args.kit):
        for phase in ([args.phase] if args.phase else ["initial", "records", "followup"]):
            verify(read(args.out or DEFAULT.with_name(phase + ".json")), phase)
    elif not args.check and args.engine and args.kit and args.out:
        phase = args.phase or "records"
        require(phase != "initial", "Use the original commit for the archived baseline")
        data = collect(args.engine.resolve(strict=True), args.kit.resolve(strict=True), phase)
        verify(data, phase)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(data, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
    else:
        parser.error("Use --check [--out FILE] or --engine PATH --kit KIT --out NEW_FILE.")
