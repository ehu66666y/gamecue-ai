"""Run the market in an isolated Godot project or verify an existing replay offline."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
from statistics import median
import struct
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ARCHIVE = HERE / "results/2026-12-13-crowd"
SOURCES = ("addons/gamecue_ai/crowd.gd", "demo/crowd_scenario.gd", "demo/crowd.gd",
           "demo/crowd.tscn", "tests/crowd.gd")
FILES = ("crowd.jsonl", "frames.json", "crowd.png")
MODES = ("shared", "independent", "staggered")
STAGES = ("totalUs", "senseUs", "selectUs", "resolveUs", "moveUs")
PROJECT = """config_version=5
[application]
config/name="Crowd06"
run/main_scene="res://demo/crowd.tscn"
[display]
window/size/viewport_width=1000
window/size/viewport_height=600
window/stretch/mode="canvas_items"
[rendering]
renderer/rendering_method="gl_compatibility"
"""


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stats(values):
    samples = sorted(values)
    return {"n": len(samples), "median": median(samples), "p95": samples[math.ceil(.95 * len(samples)) - 1],
            "p99": samples[math.ceil(.99 * len(samples)) - 1], "max": samples[-1]}


def outcomes(count, result):
    require(result["receipts"] == 1 and 0 <= result["owner"] < count, "Missing or duplicated award.")
    require(result["open"] == count // 9 + 1 and result["sheltered"] + result["open"] == count,
            "Not every actor reached shelter or opened an umbrella.")
    require(all(result[k] == 0 for k in ("stopped", "unfinished", "moving", "duplicateSlots", "released",
                                         "expired", "rejected", "merged")), "Unfinished or inconsistent replay.")


def check_tick(row):
    require(len(row) == 9 and all(type(x) is int and x >= 0 for x in row)
            and row[0] >= sum(row[1:5]), "Invalid simulation counters.")


def summarize(run):
    n, mode = run["actors"], run["mode"]
    phases = min(n, 4) if mode == "staggered" else 1
    starts, replay = run["starts"], run["replay"]
    require(len(starts) == 100 and len(replay) == 420, "Incomplete crowd samples.")
    for sample in [*starts, replay[:phases]]:
        require(len(sample) == phases, "Incomplete launch.")
        for i, row in enumerate(sample):
            check_tick(row)
            arrivals = len(range(i, n, phases))
            require(row[5:] == [1 if mode == "shared" else arrivals, arrivals, arrivals, 0],
                    "Incorrect delivery count or deferred work.")
    for i, row in enumerate(replay[phases:], phases):
        check_tick(row)
        bell = i in (12, 18, 65)
        require(row[5] == int(bell) and row[6] == (n if bell else 0), "Unexpected replay stimulus.")
    result = run["outcome"]
    outcomes(n, result)
    require(result["masked"] + result["heard"] == 3 * n and result["glances"] == 0,
            "A bell was lost or interrupted a higher-priority task.")
    finish = run["completedTick"]
    require(phases <= finish <= len(replay), "No arrival tick.")
    # Sums include all four update calls in the staggered case, but exclude time between ticks.
    batches = {k: stats(sum(t[i] for t in sample) for sample in starts) for i, k in enumerate(STAGES)}
    return {"actors": n, "mode": mode, "phases": phases, "batch": batches,
            "maxTickUs": stats(max(t[0] for t in sample) for sample in starts),
            "untilArrivalUs": stats(t[0] for t in replay[:finish]),
            "completedTick": finish, "deferred": sum(t[8] for t in replay), "outcome": result}


def report(folder):
    meta, *runs = [json.loads(line) for line in (folder / "crowd.jsonl").read_bytes().splitlines()]
    require(meta["columns"] == [*STAGES, "events", "sensed", "acted", "deferred"]
            and (meta["trials"], meta["tickHz"], meta["ticks"]) == (100, 60, 420), "Different timing protocol.")
    require([(r["actors"], r["mode"]) for r in runs] == [(n, m) for n in (1, 32, 100, 256) for m in MODES],
            "Missing or reordered schedules.")
    groups = [summarize(run) for run in runs]
    for i in range(0, len(groups), 3):
        require(groups[i]["outcome"] == groups[i+1]["outcome"]
                and groups[i]["completedTick"] == groups[i+1]["completedTick"],
                "Directed and broadcast rain led to different outcomes.")
    graphics = json.loads((folder / "frames.json").read_bytes())
    frames = graphics.pop("frames")
    require(graphics["engine"] == meta["engine"] and graphics["driver"] == "opengl3"
            and graphics["fpsCap"] == 60 and graphics["actors"] == 100 and graphics["rainTick"] == 55
            and len(frames) == 240, "Unexpected rendered replay.")
    require(graphics["columns"] == ["intervalUs", "updateUs", "drawUs", "throughPostDrawUs"]
            and all(0 < t and 0 < u + d <= p for t, u, d, p in frames), "Invalid frame timestamps.")
    outcomes(100, graphics["outcome"])
    graphics["fps"] = round(1e6 * len(frames) / sum(r[0] for r in frames), 3)
    graphics["timing"] = {k: stats(r[i] for r in frames) for i, k in enumerate(graphics["columns"])}
    graphics["rainUpdateUs"] = frames[graphics["rainTick"] - 1][1]
    png = (folder / "crowd.png").read_bytes()
    require(png[:8] == b"\x89PNG\r\n\x1a\n" and struct.unpack(">II", png[16:24]) == (1000, 600),
            "Missing or wrong-size scene capture.")
    return {"protocol": meta, "measurements": groups, "graphics": graphics,
            "sha256": {f: digest(folder / f) for f in FILES}}


def collect(engine, output):
    if output is not None:
        require(not output.exists(), "Use a new output directory.")
    scratch = ROOT / ".artifacts/crowd06"
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch) as folder:
        project = Path(folder) / "game"
        for name in SOURCES:
            dest = project / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / "godot" / name, dest)
        (project / "project.godot").write_text(PROJECT, encoding="utf-8")
        env = dict(os.environ)
        for key in ("APPDATA", "LOCALAPPDATA", "TEMP", "TMP", "XDG_DATA_HOME", "XDG_CACHE_HOME", "XDG_CONFIG_HOME"):
            env[key] = folder

        def run(*flags):
            proc = subprocess.run([engine, "--path", project, *flags], cwd=project, env=env, capture_output=True,
                                  encoding="utf-8", errors="replace", timeout=60,
                                  creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            log = proc.stdout + proc.stderr
            require(proc.returncode == 0 and "ERROR:" not in log and "WARNING:" not in log, log[-1500:])
            return log

        flags = ["--headless", "--script", "res://tests/crowd.gd"]
        if output is not None:
            flags.extend(["--", "--measure-crowd"])
        log = run(*flags)
        require("CROWD_TEST 19 failures=0" in log, log[-1500:])
        if output is None:
            print("Verified 19 actor, perception, priority, expiry and cancellation checks.")
            return
        for option in ("--crowd-preview", "--crowd-frames"):
            run("--windowed", "--position", "16000,16000", "--resolution", "1000x600",
                "--display-driver", "windows", "--rendering-method", "gl_compatibility",
                "--rendering-driver", "opengl3", "--audio-driver", "Dummy", "--disable-vsync",
                "--max-fps", "60", "--quit-after", "320", "res://demo/crowd.tscn", "--", "--zh", option)
        result = report(project)
        output.mkdir(parents=True)
        for name in FILES:
            shutil.copyfile(project / name, output / name)
        save(output, result)


def save(folder, result):
    with (folder / "summary.json").open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, help="Godot 4.8 console executable")
    parser.add_argument("--test", action="store_true", help="run only the headless behavior checks")
    parser.add_argument("--out", type=Path, help="new folder for a fresh Windows replay")
    parser.add_argument("--check", nargs="?", const=ARCHIVE, type=Path, help="verify an archive without Godot")
    args = parser.parse_args()
    if args.check:
        if args.engine or args.out or args.test:
            parser.error("--check accepts only an optional archive path")
        folder = args.check
    else:
        if not args.engine or args.test == bool(args.out):
            parser.error("use --engine FILE with --test or --out NEW_DIR, or use --check")
        collect(args.engine.resolve(strict=True), args.out)
        if args.test:
            return
        folder = args.out
    result = report(folder)
    require(result == json.loads((folder / "summary.json").read_bytes()), "Stale crowd report.")
    print("Verified 1,200 launches, 5,040 simulation ticks and 240 rendered frames.")
    for record in result["measurements"]:
        if record["actors"] == 100:
            print(record["mode"], record["batch"]["totalUs"])
    print("GL timing", result["graphics"]["timing"])


if __name__ == "__main__":
    main()
