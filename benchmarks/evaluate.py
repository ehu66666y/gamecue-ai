"""Run both phrase lists against the same trusted Godot CPU adapter. No calls to model servers."""
import argparse
import csv
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from bundle_models import create
from prepare_vendor import verify


def measure(args):
    if args.output.exists():
        raise FileExistsError("Use a new file for each evaluation.")
    engine = args.engine.resolve(strict=True)
    verify(args.model, "bge-small-zh-v1.5-q8_0.gguf")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as work:
        root = Path(work).resolve()
        game = root / "project"
        shutil.copytree(ROOT / "godot", game, ignore=shutil.ignore_patterns(".godot", "native", "gamecue", "tests"))
        shutil.copytree(args.runtime, game / "addons/gamecue_ai/native")
        for name in ["commands.gd", "commands.json", "holdout.json"]:
            shutil.copyfile(ROOT / "benchmarks" / name, game / name)
        create(game / "gamecue", intent=args.model, threads=4)

        def run(*flags):
            proc = subprocess.run([engine, "--headless", "--path", game, *flags], cwd=game, capture_output=True,
                                  encoding="utf-8", errors="replace", timeout=120,
                                  env={**os.environ, "APPDATA": str(root), "LOCALAPPDATA": str(root)},
                                  creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            if proc.returncode or "ERROR:" in proc.stdout + proc.stderr:
                raise RuntimeError((proc.stdout + proc.stderr)[-1300:])
            return proc.stdout

        run("--editor", "--quit")
        raw = run("--script", "res://commands.gd")
        measured = [json.loads(line.removeprefix("GAMECUE_SAMPLE ")) for line in raw.splitlines()
                    if line.startswith("GAMECUE_SAMPLE ")]
        if len(measured) != (48 + 16 + 30) * 2:
            raise RuntimeError("Incomplete evaluation")
        with args.output.open("x", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=["suite", "language", "case_id", "guard", "expected",
                                                        "actual", "reason", "elapsed_ms"], lineterminator="\n")
            writer.writeheader()
            writer.writerows(measured)
        for group in ("regression", "additional", "holdout"):
            for guard in (0, 1):
                rows = [r for r in measured if r["suite"] == group and r["guard"] == guard]
                errors = [r for r in rows if r["actual"] != r["expected"]]
                print(group, "guard", guard, "correct", len(rows) - len(errors), "/", len(rows),
                      "wrong moves", sum(r["actual"] != "wait" for r in errors))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--engine", type=Path, required=True)
    parser.add_argument("--runtime", type=Path, default=ROOT / ".artifacts/native/runtime")
    parser.add_argument("--model", type=Path, default=ROOT / ".artifacts/vendor/bge-small-zh-v1.5-q8_0.gguf")
    parser.add_argument("--output", type=Path, required=True)
    measure(parser.parse_args())
