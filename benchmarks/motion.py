"""Offline replay of the demonstration clip fitter and headless Godot frame cost."""
import argparse
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from statistics import median

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "tools/gamecue_fit"))
from data import digest, read, save
from motion import fit


def verify(values):
    demo = ROOT / "examples/motion"
    clips = ROOT / "godot/data/edge/clips.json"
    pack, report = fit(demo / "gestures.csv", demo / "check.csv")
    if read(clips) != pack:
        raise ValueError("The game clip differs from the fitted library.")
    records = []
    for actors, item in zip((1, 32, 128, 512), values, strict=True):
        samples = item["framesUs"]
        if (item["actors"] != actors or not math.isfinite(item["sum"]) or item["sum"] <= 0 or len(samples) != 240
                or not all(type(x) is int and x >= 0 for x in samples)):
            raise ValueError("Incomplete sampling run.")
        records.append({"actors": actors, "medianUs": median(samples), "p95Us": sorted(samples)[227],
                        "maxUs": max(samples)})
    return {"fit": report, "clipSha256": digest(clips), "records": records, "raw": values}


def run(engine):
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        source = ROOT / "godot"
        for item in ["addons/gamecue_ai/motion_clips.gd", "addons/gamecue_ai/rules.gd", "data/edge/clips.json"]:
            (root / item).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source / item, root / item)
        shutil.copyfile(HERE / "motion.gd", root / "motion.gd")
        (root / "project.godot").write_text('config_version=5\n[application]\nconfig/name="MotionTest"\n')
        proc = subprocess.run([engine.resolve(strict=True), "--headless", "--path", root, "--script", "res://motion.gd"],
                              cwd=root, env=dict(os.environ, APPDATA=temp, LOCALAPPDATA=temp, XDG_DATA_HOME=temp),
                              timeout=90, capture_output=True, text=True, encoding="utf-8", errors="replace",
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if proc.returncode or "ERROR:" in proc.stdout + proc.stderr:
            raise ValueError((proc.stdout + proc.stderr)[-1200:])
        return verify([json.loads(s[7:]) for s in proc.stdout.splitlines() if s.startswith("MOTION ")])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--engine", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.check:
        report = read(HERE / "results/2026-12-13-specialists/motion.json")
        if report != verify(report["raw"]):
            raise ValueError("Motion summary changed.")
    elif args.out and args.engine:
        report = run(args.engine)
        save(args.out, report)
    else:
        parser.error("Use --check or --engine EXE --out NEW_FILE")
    print(report["records"])
