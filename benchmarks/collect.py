"""Measure trusted, extracted Windows exports. Never download or execute a ZIP automatically."""
import argparse
import contextlib
import csv
import hashlib
import io
import json
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from verify_player import check, launch

VARIANTS = {"offline": "GameCueAI-Windows-Offline-0.3.0",
            "intent": "GameCueAI-Windows-Intent-0.3.0", "generate": "GameCueAI-Windows-0.3.0"}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_rows(path, rows):
    with path.open("x", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def measure(args):
    if not 1 <= args.pairs <= 100:
        raise ValueError("Choose 1 to 100 paired launches.")
    args.out.mkdir(parents=True, exist_ok=False)
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    metadata = dict(source=revision, cpu=args.cpu, os=platform.platform(), architecture=platform.machine(),
                    pairs=args.pairs, variants={})
    games = {}
    for tier, folder in VARIANTS.items():
        exe = (args.games / folder / "GameCueAI.exe").resolve(strict=True)
        archive = args.archives / (folder + ".zip")
        with zipfile.ZipFile(archive) as package:
            files = [e for e in package.infolist() if not e.is_dir()]
            local = {p.relative_to(exe.parent).as_posix() for p in exe.parent.rglob("*") if p.is_file()}
            if {e.filename for e in files} != {folder + "/" + name for name in local}:
                raise ValueError("Archive content differs from the extracted folder.")
            for entry in files:
                with package.open(entry) as stream:
                    if hashlib.file_digest(stream, "sha256").hexdigest() != digest(exe.parent.parent / entry.filename):
                        raise ValueError("Packaged file mismatch.")
        details = dict(zipBytes=archive.stat().st_size, zipSha256=digest(archive), exeSha256=digest(exe))
        if tier != "offline":
            details["manifest"] = json.loads((exe.parent / "Licenses/model-manifest.json").read_text("utf-8"))
        metadata["variants"][tier] = details
        games[tier] = exe

    runs, events = [], []
    tiers = list(VARIANTS)
    for pair in range(1, args.pairs + 1):
        offset = (pair - 1) % len(tiers)
        for tier in tiers[offset:] + tiers[:offset]:
            roles = {"offline": [], "intent": ["intent"], "generate": ["intent", "generate"]}[tier]
            with tempfile.TemporaryDirectory(dir=args.out) as tmp:
                for phase in ("first", "repeat"):
                    with contextlib.redirect_stdout(io.StringIO()):
                        data = launch(games[tier], Path(tmp).resolve(), phase)
                    check(data, tier, dict.fromkeys(roles, "extracted" if phase == "first" else "cached"))
                    key = dict(pair=pair, variant=tier, launch=phase)
                    zh, en = data["checks"]
                    runs.append(dict(**key, ready_ms=data["startupMs"], passed=zh["passed"] + en["passed"],
                                     wrong_actions=zh["wrongActions"] + en["wrongActions"],
                                     halted=zh["halted"] + en["halted"], model_hits=zh["modelHits"] + en["modelHits"]))
                    for field, names in (
                        ("answers", ["fare.zh.auto", "fare.zh.intent", "fare.zh.offline"]),
                        ("english", ["fare.en.auto", "fare.en.intent", "fare.en.offline"]),
                        ("search", ["bag.rain", "bag.light", "bag.crossing", "bag.ticket", "bag.unrelated"]),
                        ("control", ["move.pier", "move.inn", "move.wait"]),
                    ):
                        for task, result in zip(names, data[field], strict=True):
                            # Explicit allowlist. Neither generated text nor the player's words leave the harness.
                            events.append(dict(**key, event=task, tier=result["tier"], source=result["source"],
                                               reason=result["reason"], elapsed_ms=result["elapsedMs"]))
        print("Paired launches completed per build", pair, flush=True)
    write_rows(args.out / "runs.csv", runs)
    write_rows(args.out / "events.csv", events)
    (args.out / "environment.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--games", required=True, type=Path, help="Parent of the three trusted, unpacked build folders")
    parser.add_argument("--archives", required=True, type=Path, help="Directory containing the matching ZIP files")
    parser.add_argument("--pairs", type=int, default=12)
    parser.add_argument("--cpu", required=True, help="Public CPU model label, without serial numbers")
    parser.add_argument("--out", type=Path, required=True, help="New directory. Existing snapshots are never replaced.")
    measure(parser.parse_args())
