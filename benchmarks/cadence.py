"""Measure callback delivery under Godot frame caps in a disposable, headless project."""
import argparse
import csv
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "tools/gamecue_fit"))
from data import digest, read, save
from measure import p95


def test(args):
    out = args.out.resolve()
    out.mkdir(parents=True)
    rows = []
    with tempfile.TemporaryDirectory(dir=out) as temp:
        root = Path(temp)
        project = root / "game"
        shutil.copytree(args.kit, project)
        # Load the current scene policy and matching client. Keep only the kit's runtime and fitted files.
        for script in (ROOT / "godot/addons/gamecue_ai").glob("*.gd"):
            shutil.copyfile(script, project / "addons/gamecue_ai" / script.name)
        shutil.copyfile(HERE / "cadence.gd", project / "cadence.gd")
        shutil.copyfile(ROOT / "godot/data/edge/control.en.json", project / "case.json")
        (project / "project.godot").write_text(
            'config_version=5\n[application]\nconfig/name="GameCueFrame"\n'
            '[autoload]\nGameCueAI="*res://addons/gamecue_ai/client.gd"\n', encoding="utf-8")

        def run(flags):
            cmd = [args.engine.resolve(strict=True), "--headless", "--path", project, *flags]
            result = subprocess.run(cmd, cwd=project, capture_output=True, encoding="utf-8", errors="replace",
                                    timeout=100, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                                    env={**os.environ, "APPDATA": temp, "LOCALAPPDATA": temp})
            if result.returncode or "ERROR:" in result.stdout + result.stderr:
                raise RuntimeError((result.stdout + result.stderr)[-800:])
            return result.stdout

        run(["--editor", "--quit"])
        table = []
        for fps in (60, 120):
            raw = run(["--max-fps", str(fps), "--script", "res://cadence.gd"])
            measured = [json.loads(line[6:]) for line in raw.splitlines() if line.startswith("FRAME ")]
            if len(measured) != 240:
                raise ValueError("Incomplete cadence log.")
            for test in ("1", "8", "16", "34", "adaptive", "repeat"):
                group = [r for r in measured if r["test"] == test]
                record = {"fpsCap": fps, "test": test, "n": len(group),
                          "correct": sum(r["actual"] == "pier" for r in group),
                          "timeouts": sum(r["reason"] == "timeout" for r in group),
                          "skipped": sum(r["reason"] == "budget" for r in group),
                          "lateActive": sum(r["actual"] != "wait" and r["wallUs"] > r["budgetMs"] * 1000 for r in group),
                          "cacheHits": sum(r["cached"] for r in group),
                          "p95Us": p95([r["wallUs"] for r in group])}
                print(record)
                table.append(record)
            rows += [{"fpsCap": fps, **r} for r in measured]
    with (out / "cadence.csv").open("x", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    save(out / "cadence.json", {"profileSha256": digest(args.kit / "gamecue/profile.json"), "records": table})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for key in ("engine", "kit", "out"):
        parser.add_argument("--" + key, required=True, type=Path)
    test(parser.parse_args())
