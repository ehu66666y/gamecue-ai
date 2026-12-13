"""Time known demo requests at capped FPS or verify a burst archive without Godot."""
import argparse
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
from statistics import median
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
GODOT = HERE.parent / "godot"
CAPS = (60, 120)
TESTS = ("serial", "shared", "unbound", "authored")
TRIALS, WIDTH, BUDGET_MS = 20, 8, 100


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def collect(engine, kit, temp):
    project = temp / "game"
    addon = project / "addons/gamecue_ai"
    shutil.copytree(kit / "gamecue", project / "gamecue")
    shutil.copytree(kit / "addons/gamecue_ai/native", addon / "native")
    for script in (GODOT / "addons/gamecue_ai").glob("*.gd"):
        shutil.copyfile(script, addon / script.name)
    for script in (HERE / "burst.gd", GODOT / "data/edge/control.en.json", GODOT / "data/ferry.en.json"):
        shutil.copyfile(script, project / script.name)
    (project / "project.godot").write_text(
        'config_version=5\n[application]\nconfig/name="GameCueBurst"\n'
        '[autoload]\nGameCueAI="*res://addons/gamecue_ai/client.gd"\n', encoding="utf-8")
    metadata = {"format": 1, "profileSha256": digest(project / "gamecue/profile.json"),
                "bundleSha256": digest(project / "gamecue/bundle.json"),
                "scripts": {p.name: digest(p) for p in sorted(addon.glob("*.gd")) + [project / "burst.gd"]},
                "fixtures": {p.name: digest(p) for p in sorted(project.glob("*.en.json"))}}
    env = os.environ.copy()
    for key in ("APPDATA", "LOCALAPPDATA", "XDG_DATA_HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME"):
        env[key] = str(temp)

    def run(*flags):
        result = subprocess.run([engine, "--headless", "--path", project, *flags], cwd=project, env=env,
                                capture_output=True, encoding="utf-8", errors="replace", timeout=120,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if result.returncode or "ERROR:" in result.stdout + result.stderr:
            raise RuntimeError(f"Godot exited {result.returncode}\n" + (result.stdout + result.stderr)[-1600:])
        return result.stdout.splitlines()

    run("--editor", "--quit")
    rows = []
    for cap in CAPS:
        log = run("--max-fps", str(cap), "--script", "res://burst.gd")
        versions = [line[7:] for line in log if line.startswith("ENGINE ")]
        require(len(versions) == 1 and metadata.setdefault("engine", versions[0]) == versions[0],
                "Missing or inconsistent Godot version.")
        rows.extend(json.loads(line[6:]) for line in log if line.startswith("BURST "))
    return metadata, rows


def valid(test, slot, call):
    r = call["reply"]
    authored = test == "authored"
    follower = test == "shared" and slot > 0
    if r.get("cached", False) is not False or r.get("shared", False) is not follower:
        return False
    if test in ("shared", "unbound") and r.get("budgetMs") != BUDGET_MS:
        return False
    if test in ("serial", "shared"):
        if (r.get("id") != "ferry.guide" or r.get("choiceId") != "pier" or r.get("actorId") != "lin"
                or r.get("revision") != call["revision"] or r.get("requiresConfirmation") is not True
                or r.get("targetId") != "dock_end" or r.get("action") != "walk" or r.get("pace") != 0.65):
            return False
    elif (r.get("id") != "ferry.ask" or r.get("routeId") != "fare"
          or r.get("text") != "Two coins. That little basket can ride for free."):
        return False
    origin = (r.get("reason"), r.get("source"), r.get("tier"))
    if authored:
        return origin == ("authored", "authored", "offline") and "review" not in r
    if origin != ("ok", "model", "intent"):
        return False
    if follower:
        return "review" not in r
    # A successful fast-mode leader must have actually run one specialist.
    review = r.get("review", {})
    expected = "fare" if test == "unbound" else "pier"
    return (isinstance(review, dict) and review.get("reason") == "ok" and review.get("choice") == expected
            and review.get("votes") == [expected] and type(review.get("workerUs")) is int and review["workerUs"] > 0)


def summarize(cap, test, batches):
    counts, reasons = Counter(), Counter()
    wall, frames = [], []
    control = test in ("serial", "shared")
    width = WIDTH if control else 1
    for trial, batch in enumerate(batches, 1):
        calls = batch["calls"]
        require(batch["trial"] == trial and len(calls) == width and batch["budgetMs"] == BUDGET_MS
                and batch["input"] == ("Walk toward the ferry" if control else "How much is the fare?"),
                f"Unexpected {cap}/{test} trial {trial}.")
        # The wall measurement ends at the last callback, not the last submitted slot.
        wall.append(max(c["endUs"] for c in calls))
        frames.append(max(c["endFrame"] for c in calls))
        complete = True
        for slot, call in enumerate(calls):
            revision = (trial - 1) * WIDTH * 2 + (WIDTH if test == "shared" else 0) + slot + 1
            require(call["revision"] == (revision if control else None), "Wrong request revision.")
            require(0 <= call["startUs"] <= call["endUs"] and 0 <= call["startFrame"] <= call["endFrame"],
                    "Invalid timestamps.")
            if not slot or test == "shared":
                require(call["startFrame"] == 0, "Burst dispatch spanned multiple frames.")
            if slot:
                previous = calls[slot - 1]
                if test == "shared":
                    require(call["startUs"] >= previous["startUs"], "Reordered submissions.")
                else:
                    require(call["startUs"] >= previous["endUs"] and call["startFrame"] >= previous["endFrame"],
                            "Overlapping serial calls.")
            r = call["reply"]
            reason = r.get("reason", "empty")
            reasons[reason] += 1
            counts["cacheHits"] += bool(r.get("cached"))
            counts["shared"] += bool(r.get("shared"))
            counts["authored"] += r.get("source") == "authored"
            counts["workerReports"] += isinstance(r.get("review"), dict) and "workerUs" in r["review"]
            late = reason == "ok" and call["endUs"] - call["startUs"] >= BUDGET_MS * 1000
            counts["lateActive"] += late
            ok = valid(test, slot, call) and not late
            counts["correct" if ok else "timeouts" if reason == "timeout" else "invalid"] += 1
            complete &= ok
        if test == "shared":
            complete &= calls[-1]["startUs"] <= min(c["endUs"] for c in calls)
        counts["complete"] += complete
    return {"fpsCap": cap, "test": test, "budgetMs": BUDGET_MS, "batches": len(batches), "calls": width * len(batches),
            **{k: counts[k] for k in ("complete", "correct", "invalid", "timeouts", "lateActive", "cacheHits",
                                      "workerReports", "shared", "authored")}, "reasons": dict(reasons),
            "medianUs": median(wall), "p95Us": sorted(wall)[math.ceil(.95 * len(wall)) - 1],
            "medianFrames": median(frames)}


def report(raw):
    header, *rows = [json.loads(line) for line in raw.splitlines()]
    require(header["format"] == 1, "Unsupported burst format.")
    schedule = [(fps, i + 1, TESTS[(i + j) % len(TESTS)]) for fps in CAPS for i in range(TRIALS)
                for j in range(len(TESTS))]
    require([(r["fpsCap"], r["trial"], r["test"]) for r in rows] == schedule, "Incomplete burst schedule.")
    records = [summarize(fps, test, [r for r in rows if (r["fpsCap"], r["test"]) == (fps, test)])
               for fps in CAPS for test in TESTS]
    return {**header, "rawSha256": hashlib.sha256(raw).hexdigest(), "records": records}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, help="local Godot console executable")
    parser.add_argument("--kit", type=Path, help="local fitted ferry kit with native runtime and weights")
    parser.add_argument("--out", type=Path, help="new directory for burst.jsonl and burst.json")
    parser.add_argument("--check", type=Path, help="recompute and verify an existing archive directory offline")
    args = parser.parse_args()
    if args.check:
        if args.engine or args.kit or args.out:
            parser.error("--check takes only the directory of a saved run")
        result = report((args.check / "burst.jsonl").read_bytes())
        require(json.loads((args.check / "burst.json").read_bytes()) == result, "Burst summary or raw data changed.")
    else:
        if not (args.engine and args.kit and args.out):
            parser.error("use --engine FILE --kit DIR --out NEW_DIR, or --check DIR")
        out = args.out.resolve()
        kit = args.kit.resolve(strict=True)
        require(not out.exists() and not out.is_relative_to(kit), "Choose a new output directory outside the kit.")
        out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=out.parent) as temp:
            header, rows = collect(args.engine.resolve(strict=True), kit, Path(temp))
        raw = "".join(json.dumps(row, separators=(",", ":")) + "\n" for row in [header, *rows]).encode()
        result = report(raw)
        out.mkdir()
        with (out / "burst.jsonl").open("xb") as f:
            f.write(raw)
        with (out / "burst.json").open("x", encoding="utf-8", newline="\n") as f:
            json.dump(result, f, indent=2)
            f.write("\n")
    for record in result["records"]:
        print(record)


if __name__ == "__main__":
    main()
