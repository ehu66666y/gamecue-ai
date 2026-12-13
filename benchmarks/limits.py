"""Run the scene under process-local Windows CPU caps or verify a capture anywhere."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import shutil
from statistics import median
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "tools/gamecue_fit"))
from data import digest, load_spec, read, save
from measure import p95

# Pin one logical processor per physical core, then bound CPU cycles of the whole job.
LEVELS = ((4, 1.0), (2, 1.0), (1, 1.0), (1, 0.50), (1, 0.25))
BUDGET = 34
FPS = 60


def require(ok, message):
    if not ok:
        raise ValueError(message)


def cases():
    _, tasks = load_spec(ROOT / "examples/fit/ferry.json")
    control = 0
    for key, task in tasks.items():
        for row in task["splits"]["test"]:
            request = dict(task["contexts"][row["language"]], input=row["input"])
            if task["kind"] == "control":
                control += 2
                request["revision"] = control
            yield key, row, task["keys"], request


def order():
    # Counterbalance the thread comparison across caps.
    for i, (cores, share) in enumerate(LEVELS):
        for threads in ((2, 1) if i % 2 == 0 else (1, 2)):
            yield cores, share, threads


def prepare(engine, kit, root):
    project = root / "game"
    addon = project / "addons/gamecue_ai"
    shutil.copytree(kit / "gamecue", project / "gamecue")
    shutil.copytree(kit / "addons/gamecue_ai/native", addon / "native")
    for script in (ROOT / "godot/addons/gamecue_ai").glob("*.gd"):
        shutil.copyfile(script, addon / script.name)
    shutil.copyfile(HERE / "limits.gd", project / "limits.gd")
    save(project / "limits.json", [x[3] for x in cases()])
    (project / "project.godot").write_text(
        'config_version=5\n[application]\nconfig/name="GameCueLimits"\n'
        '[autoload]\nGameCueAI="*res://addons/gamecue_ai/client.gd"\n', encoding="utf-8")
    env = dict(os.environ, APPDATA=str(root), LOCALAPPDATA=str(root))
    cmd = [str(engine), "--headless", "--path", str(project)]
    init = subprocess.run([*cmd, "--editor", "--quit"], cwd=project, env=env, capture_output=True,
                          timeout=90, encoding="utf-8", errors="replace", creationflags=subprocess.CREATE_NO_WINDOW)
    require(not init.returncode and "ERROR:" not in init.stdout + init.stderr, (init.stdout + init.stderr)[-1000:])
    return project, env, [*cmd, "--max-fps", str(FPS), "--script", "res://limits.gd"]


def collect(args):
    from win_budget import run
    out = args.out.resolve()
    kit = args.kit.resolve(strict=True)
    engine = args.engine.resolve(strict=True)
    require(not out.is_relative_to(kit), "Use a new directory outside the kit.")
    out.mkdir(parents=True)
    with tempfile.TemporaryDirectory(dir=out) as temp:
        project, env, cmd = prepare(engine, kit, Path(temp))
        bundle = project / "gamecue/bundle.json"
        manifest = read(bundle)
        meta = {"format": 1, "fps": FPS, "budgetMs": BUDGET, "engine": digest(engine),
                "dataset": digest(project / "limits.json"), "driver": digest(project / "limits.gd"),
                "profile": digest(project / "gamecue/profile.json"),
                "runtime": digest(project / "addons/gamecue_ai/native/gamecue.dll"),
                "models": read(project / "gamecue/profile.json")["models"],
                "sources": {f.name: digest(f) for f in sorted((project / "addons/gamecue_ai").glob("*.gd"))}}
        with (out / "limits.jsonl").open("x", encoding="utf-8", newline="\n") as stream:
            def emit(row):
                print(json.dumps(row, ensure_ascii=False, separators=(",", ":")), file=stream, flush=True)
            emit(meta)
            for cores, share, threads in order():
                manifest["threads"] = threads
                bundle.write_text(json.dumps(manifest), encoding="utf-8")
                proc, job = run(cmd, cwd=project, env=env, cores=cores, share=share, timeout=240)
                log = proc.stdout + proc.stderr
                require(proc.returncode == 0 and "ERROR:" not in log, log[-1500:])
                start, = [int(line[6:]) for line in log.splitlines() if line.startswith("READY ")]
                rows = [json.loads(line) for line in (project / "observations.jsonl").read_text("utf-8").splitlines()]
                record = {"threads": threads, "job": job, "readyUs": start, "results": rows}
                emit(record)
                print(f"{cores * share:g} CPUs, {threads} threads", summarize(record)["fresh"], flush=True)


def summarize(run):
    items = list(cases())
    require(len(items) == 104 and len(run["results"]) == 2 * len(items), "Incomplete test results.")
    report = {}
    for trial, label in enumerate(("fresh", "repeat")):
        rows = run["results"][trial::2]
        totals = Counter()
        times, workers, hits = [], [], []
        for (key, row, keys, _), r in zip(items, rows, strict=True):
            require(r["trial"] == trial and r["reason"] in ("ok", "halted", "budget", "lowConfidence",
                                                            "backendError", "timeout", "busy"), "Invalid result.")
            actual = keys[0] if r["actual"] is None else r["actual"]
            active = actual != keys[0]
            require(actual in keys and active == (r["reason"] == "ok"), "Unknown output or fallback mismatch.")
            require(r["wallUs"] >= r["workerUs"] >= 0 and r["frames"] >= 0, "Invalid latency.")
            require(not r["cached"] or (trial and active and run["results"][2 * len(times)]["actual"] == actual),
                    "Unexpected cache hit.")
            correct = actual == row["expected"]
            totals["correct"] += correct
            totals["guide" if key == "ferry.guide" else "answers"] += correct
            totals["wrongActive"] += active and not correct
            totals["wrongMove"] += active and not correct and key == "ferry.guide"
            totals["missed"] += not active and not correct
            totals["budget"] += r["reason"] == "budget"
            totals["timeouts"] += r["reason"] == "timeout"
            totals["errors"] += r["reason"] in ("backendError", "busy")
            totals["overBudget"] += r["wallUs"] >= BUDGET * 1000
            totals["lateActive"] += r["wallUs"] >= BUDGET * 1000 and active
            totals["cached"] += r["cached"]
            times.append(r["wallUs"])
            if r["workerUs"]:
                workers.append(r["workerUs"])
            if r["cached"]:
                hits.append(r["wallUs"])
        report[label] = {**totals, "p50Us": median(times), "p95Us": p95(times), "maxUs": max(times),
                         "workerReports": len(workers), "workerP95Us": p95(workers) if workers else None,
                         "cachedP95Us": p95(hits) if hits else None}
    return report


def report(folder):
    path = folder / "limits.jsonl"
    meta, *runs = [json.loads(s) for s in path.read_text("utf-8").splitlines()]
    require((meta["format"], meta["fps"], meta["budgetMs"]) == (1, FPS, BUDGET), "Limits protocol changed.")
    records = []
    for (cores, share, threads), row in zip(order(), runs, strict=True):
        job = row["job"]
        require((job["cores"], job["share"], row["threads"]) == (cores, share, threads), "Wrong limits.")
        require(job["affinityMask"].bit_count() == cores and job["affinityMask"] == job["jobAffinityMask"],
                "Affinity mismatch.")
        require(job["cpuRate"] == int(10000 * cores * share / job["logicalCpus"]), "Unverified job limit.")
        records.append({"targetCores": cores * share, "threads": threads, "capCores": job["capCores"],
                        "cpuUs": job["cpuUs"], "wallUs": job["wallUs"], **summarize(row)})
    return {**meta, "rawSha256": digest(path), "records": records}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("engine", "kit", "out", "check"):
        parser.add_argument("--" + arg, type=Path)
    args = parser.parse_args()
    if args.check:
        require(not (args.engine or args.kit or args.out), "Use only --check DIRECTORY.")
        require(read(args.check / "limits.json") == report(args.check), "Stale CPU results.")
        print("Verified 10 CPU configurations and 2,080 requests.")
    else:
        if not args.out or not args.engine or not args.kit:
            parser.error("Provide --engine FILE --kit DIRECTORY --out NEW_DIRECTORY.")
        collect(args)
        save(args.out / "limits.json", report(args.out))


if __name__ == "__main__":
    main()
