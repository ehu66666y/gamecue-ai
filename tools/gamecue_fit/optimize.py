"""Profile GameCue students in an isolated Godot project. No test rows used for selection."""
import argparse
import ctypes
import json
import math
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from data import check_id, digest, load_spec, save
from distill import fit_one, make_profile, read_json, require, teacher_request, teacher_rows, vector_request, fingerprint
from measure import p95, safe_outcome
from runner import copy_addon, run


def win_peak(pid):
    # PeakWorkingSetSize includes the engine and the native CPU adapter.
    from ctypes import wintypes
    kernel, psapi = ctypes.WinDLL("kernel32"), ctypes.WinDLL("psapi")
    kernel.OpenProcess.restype = wintypes.HANDLE
    handle = kernel.OpenProcess(0x0400 | 0x0010, False, pid)
    if not handle:
        return None
    try:
        class Counters(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD),
                        ("peak", ctypes.c_size_t), ("other", ctypes.c_size_t * 7)]
        data = Counters()
        data.cb = ctypes.sizeof(data)
        if psapi.GetProcessMemoryInfo(wintypes.HANDLE(handle), ctypes.byref(data), data.cb):
            return data.peak or None
    finally:
        kernel.CloseHandle(wintypes.HANDLE(handle))


def peak_rss(pid):
    if sys.platform == "win32":
        return win_peak(pid)
    if sys.platform.startswith("linux"):
        try:
            for line in Path(f"/proc/{pid}/status").read_text().splitlines():
                if line.startswith("VmHWM:"):
                    return int(line.split()[1]) * 1024
        except OSError:
            pass
    return None


def probe(engine, game, root):
    env = {**os.environ, **dict.fromkeys(("APPDATA", "LOCALAPPDATA", "XDG_DATA_HOME", "HOME"), str(root))}
    command = [str(engine), "--headless", "--path", str(game)]
    options = dict(cwd=game, env=env, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    with (root / "probe.log").open("w+b") as log:
        subprocess.run(command + ["--editor", "--quit"], **options, check=True,
                       stdout=log, stderr=subprocess.STDOUT, timeout=90)
        peak = 0
        with subprocess.Popen(command + ["--script", "res://adaptive_probe.gd"], **options,
                              stdout=log, stderr=subprocess.STDOUT) as process:
            try:
                deadline = time.monotonic() + 180
                while process.poll() is None:
                    peak = max(peak, peak_rss(process.pid) or 0)
                    require(time.monotonic() < deadline, "Replay timeout")
                    time.sleep(0.015)
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait()
        log.seek(0)
        output = log.read().decode("utf8", "replace")
        require(process.returncode == 0 and "ERROR:" not in output, "Godot error " + output[-1200:])
    return {**read_json(game / "results.json"), "peakRssBytes": peak or None}


def replay(args, selected, tasks, profile, work):
    with tempfile.TemporaryDirectory(dir=work) as folder:
        root = Path(folder)
        game = root / "project"
        copy_addon(args.runtime, game)
        shutil.copyfile(HERE / "adaptive_probe.gd", game / "adaptive_probe.gd")
        (game / "project.godot").write_text(
            'config_version=5\n[application]\nconfig/name="AdaptiveProfile"\n'
            '[autoload]\nGameCueAI="*res://addons/gamecue_ai/client.gd"\n', encoding="utf8")
        dest = game / "gamecue"
        dest.mkdir()
        entries = []
        for i, model in enumerate(selected):
            target = dest / (f"peer{i}.gguf" if i else "intent.gguf")
            shutil.copyfile(model, target)
            require(digest(target) == profile["models"][i], "Encoder changed")
            entries.append({"file": target.name, "sha256": profile["models"][i], "bytes": target.stat().st_size})
        path = dest / "profile.json"
        save(path, profile)
        manifest = {"version": 1, "runtime": "llama.cpp", "storage": "packed", "intent": entries[0],
                    "threads": args.threads, "profile": {"bytes": path.stat().st_size, "sha256": digest(path),
                                                        "peers": entries[1:]}}
        save(dest / "bundle.json", manifest)
        jobs, truth = [], []
        for turn in range(args.repeat):
            for key, task in tasks.items():
                for case in task["splits"]["validation"]:
                    request = {**task["contexts"][case["language"]], "input": case["input"]}
                    jobs.append({"request": request, "control": task["kind"] == "control", "mode": args.mode})
                    truth.append((turn, key, case))
        save(game / "job.json", {"inputs": jobs, "budgetMs": args.budget_ms})
        result = probe(args.engine, game, root)
        rows = []
        for (turn, key, case), (chosen, reason, wall, worker, votes) in zip(truth, result.pop("results"), strict=True):
            task = tasks[key]
            if task["kind"] == "answer" and not chosen:
                chosen = task["keys"][0]
            require(chosen in task["keys"] and safe_outcome(reason, chosen, task["keys"][0], worker, votes),
                    "Unexpected response " + str(reason))
            rows.append({"task": key, "case": case["id"], "repeat": turn + 1, "control": task["kind"] == "control",
                         "fallback": task["keys"][0], "expected": case["expected"], "actual": chosen,
                         "reason": reason, "wallUs": wall, "workerUs": worker, "votes": votes})
        return {**result, "rows": rows, "manifest": manifest}


def spec_key(environment, tasks):
    # Never bind a tuning run to the test labels. Changing validation examples,
    # answer options, guards or language bindings invalidates the recording.
    return fingerprint([environment, {k: {**{n: t[n] for n in ("kind", "keys", "contexts", "guards")},
                                         "train": t["splits"]["train"], "validation": t["splits"]["validation"]}
                                      for k, t in tasks.items()}])


def summarize(candidate, tasks, repeat, budget_ms):
    """A case counts once. Any wrong active suggestion across repeats counts against the limit."""
    require(candidate["mode"] in ("fast", "auto", "parallel", "review") and
            type(candidate["mix"]) in (float, int) and 0 <= candidate["mix"] <= 0.5, "Invalid policy")
    observations = {}
    controls, mistakes, risky, unstable = set(), set(), set(), set()
    groups = {}
    latencies, worker, multivotes, failures, busy = [], [], 0, 0, 0
    rows = iter(candidate["rows"])
    expected = [(task_id, r) for task_id, task in tasks.items() for r in task["splits"]["validation"]]
    for turn in range(1, repeat + 1):
        for key, case in expected:
            r = next(rows, None)
            task, identity = tasks[key], (key, case["id"])
            require(r and (r["repeat"], r["task"], r["case"], r["expected"], r["fallback"], r["control"]) ==
                    (turn, key, case["id"], case["expected"], task["keys"][0], task["kind"] == "control")
                    and r["actual"] in task["keys"], "Unexpected validation replay or label")
            require(safe_outcome(r["reason"], r["actual"], r["fallback"], r["workerUs"], r["votes"]),
                    "Unsafe replay response")
            require(all(type(r[name]) is int and r[name] >= 0 for name in ("workerUs", "wallUs", "votes"))
                    and r["wallUs"] > 0 and r["votes"] <= len(candidate["models"]), "Invalid measurements")
            if r["control"]:
                controls.add(identity)
            if r["actual"] != case["expected"]:
                mistakes.add(identity)
                if r["control"] and r["actual"] != r["fallback"]:
                    risky.add(identity)
            if observations.setdefault(identity, r["actual"]) != r["actual"]:
                unstable.add(identity)
            latencies.append(r["wallUs"])
            busy += r["reason"] == "busy"
            failures += r["reason"] in ("budget", "timeout", "busy") or r["wallUs"] > budget_ms * 1000
            if r["workerUs"]:
                worker.append(r["workerUs"])
            multivotes += r["votes"] > 1
    require(next(rows, None) is None, "Unexpected extra responses")
    for key, case in expected:
        group = groups.setdefault(key, {}).setdefault(case["language"], {"n": 0, "correct": 0, "wrongActive": 0})
        group["n"] += 1
        group["correct"] += (key, case["id"]) not in mistakes
        group["wrongActive"] += (key, case["id"]) in risky
        group["reliability"] = round((group["correct"] + 1) / (group["n"] + 2), 6)
    frames = candidate["framesUs"]
    require(isinstance(frames, list) and len(frames) >= len(latencies)
            and all(type(t) is int and t > 0 for t in frames), "Incomplete frame measurements")
    require(type(candidate["startupUs"]) is int and candidate["startupUs"] > 0 and
            (candidate["peakRssBytes"] is None or
             type(candidate["peakRssBytes"]) is int and candidate["peakRssBytes"] > 0), "Invalid resource data")
    manifest = candidate["manifest"]
    files = [manifest["intent"], *manifest["profile"]["peers"]]
    require(1 <= len(files) <= 5 and [f["sha256"] for f in files] == candidate["models"]
            and len(set(candidate["models"])) == len(files)
            and all(re.fullmatch("[a-f0-9]{64}", x) for x in [*candidate["models"], manifest["profile"]["sha256"]])
            and type(manifest["threads"]) is int and 1 <= manifest["threads"] <= 8
            and all(type(f["bytes"]) is int and f["bytes"] > 0 for f in files), "Wrong model manifest")
    n = len(expected)
    return {"id": check_id(candidate["id"]), "mode": candidate["mode"], "mix": candidate["mix"],
            "threads": manifest["threads"], "models": candidate["models"],
            "profileSha256": manifest["profile"]["sha256"], "modelBytes": sum(f["bytes"] for f in files),
            "n": n, "correct": n - len(mistakes), "accuracy": (n - len(mistakes)) / n,
            "wrongActive": len(risky), "controls": len(controls),
            "wrongActiveRate": len(risky) / len(controls) if controls else None,
            "unstableCases": len(unstable), "samples": len(latencies), "multiVoteSamples": multivotes,
            "budgetMs": budget_ms, "deadlineMisses": failures, "wallP95Us": p95(latencies),
            **({"busy": busy} if busy else {}),
            "workerP95Us": p95(worker) if worker else None, "headlessFrameP95Us": p95(frames),
            "startupUs": candidate["startupUs"], "peakRssBytes": candidate["peakRssBytes"], "calibration": groups}


def recommend(args, recording, environment, tasks):
    require(recording["schema"] == 1 and recording["split"] == "validation"
            and recording["specSha256"] == spec_key(environment, tasks), "Wrong tuning data")
    require(type(recording["repeat"]) is int and 1 <= recording["repeat"] <= 10
            and type(recording["budgetMs"]) is int and 1 <= recording["budgetMs"] <= 2000, "Invalid replay settings")
    check_limits(args)
    rows = [summarize(c, tasks, recording["repeat"], recording["budgetMs"]) for c in recording["candidates"]]
    require(rows and len({r["id"] for r in rows}) == len(rows), "Missing or duplicate candidates")
    for row in rows:
        reject = []
        if row["accuracy"] < args.min_accuracy:
            reject.append("accuracy")
        if row["wrongActive"] > args.max_wrong_active:
            reject.append("wrongActive")
        if row["unstableCases"]:
            reject.append("unstable")
        if row["deadlineMisses"]:
            reject.append("deadline")
        if max(row["wallP95Us"], row["headlessFrameP95Us"]) * args.target_fps > 1_000_000:
            reject.append("frameBudget")
        if args.memory_mib is not None:
            if row["peakRssBytes"] is None:
                reject.append("missingPeakRss")
            elif row["peakRssBytes"] > args.memory_mib * 1024 ** 2:
                reject.append("peakRss")
        if args.max_load_ms is not None and row["startupUs"] > args.max_load_ms * 1000:
            reject.append("startup")
        row["rejected"] = reject
    viable = [row for row in rows if not row["rejected"]]
    winner = min(viable, key=lambda r: (r["wrongActive"], -r["correct"], r["modelBytes"],
                                        r["wallP95Us"], r["id"]), default=None)
    return {"schema": 1, "environment": environment, "measurementSha256": fingerprint(recording),
            "limits": {"targetFps": args.target_fps, "memoryMiB": args.memory_mib,
                       "maxLoadMs": args.max_load_ms, "minAccuracy": args.min_accuracy,
                       "maxWrongActive": args.max_wrong_active},
            "selected": dict(winner) if winner else None, "candidates": rows}


def check_limits(args):
    require(1 <= args.target_fps <= 1000 and 0 <= args.min_accuracy <= 1 and args.max_wrong_active >= 0
            and (args.memory_mib is None or args.memory_mib > 0)
            and (args.max_load_ms is None or args.max_load_ms > 0), "Invalid hard limit")


def settings(args):
    source = {}
    for key, name in args.model:
        require(check_id(key) not in source, "Duplicate model ID")
        source[key] = Path(name).resolve(strict=True)
    require(1 <= len(source) <= 12, "Supply 1–12 models")
    configs = args.candidate or [(key, "auto", "0.25", key) for key in source]
    require(len(configs) <= 32 and len({r[0] for r in configs}) == len(configs), "Too many or duplicate configurations")
    result = []
    for name, mode, weight, slots in configs:
        slots = slots.split(",")
        require(1 <= len(set(slots)) == len(slots) <= 5 and set(slots) <= set(source), "Bad model slots")
        require(mode in ("fast", "auto", "parallel", "review") and 0 <= float(weight) <= 0.5, "Bad policy")
        result.append((check_id(name), mode, float(weight), slots))
    return source, result


def measure(args, environment, tasks, output):
    require(args.engine and args.runtime, "Specify trusted local --engine and --runtime paths")
    require(1 <= args.budget_ms <= 2000, "Invalid inference budget")
    args.engine = args.engine.resolve(strict=True)
    if sys.platform == "win32":
        require(not args.engine.name.endswith("_console.exe"), "Use the main Godot executable to measure actual RSS")
    source, configs = settings(args)
    request = teacher_request(environment, tasks)
    soft = teacher_rows(request, read_json(args.teacher)) if args.teacher else None
    batch = vector_request(tasks)
    recording = {"schema": 1, "split": "validation", "specSha256": spec_key(environment, tasks),
                 "platform": platform.system(), "arch": platform.machine(), "logicalCpus": os.cpu_count(),
                 "engineSha256": digest(args.engine), "budgetMs": args.budget_ms, "repeat": args.repeat,
                 "teacher": fingerprint(soft) if soft else "neighbors", "candidates": []}
    profiles = {}
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        kit = Path(tmp) / "kit"
        copy_addon(args.runtime, kit)
        data, cache = {}, {}
        for key, path in source.items():
            samples = run(args.engine, kit, {"inputs": batch["inputs"], "threads": args.threads, "model": str(path)}, output)
            data[key] = {"schema": 1, "batchSha256": batch["batchSha256"], "modelSha256": digest(path),
                         "p95Us": max(1, p95([r[0] for r in samples])), "vectors": [r[1] for r in samples]}
        for name, mode, mix, slots in configs:
            for key in slots:
                if (key, mix) not in cache:
                    cache[key, mix] = fit_one(tasks, batch, data[key], soft, mix)
            profile = make_profile(tasks, environment, [cache[k, mix] for k in slots])
            args.mode = mode
            result = replay(args, [source[k] for k in slots], tasks, profile, output)
            recording["candidates"].append({**result, "id": name, "mode": mode, "mix": mix, "models": profile["models"]})
            profiles[name] = profile
    return recording, profiles


def command():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--spec", type=Path, required=True)
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--replay", type=Path, help="Rerank an existing validation recording without launching Godot")
    cli.add_argument("--engine", type=Path)
    cli.add_argument("--runtime", type=Path)
    cli.add_argument("--teacher", type=Path)
    cli.add_argument("--model", nargs=2, action="append", default=[], metavar=("ID", "GGUF"))
    cli.add_argument("--candidate", nargs=4, action="append", metavar=("ID", "MODE", "MIX", "SLOTS"))
    cli.add_argument("--threads", type=int, choices=range(1, 9))
    cli.add_argument("--repeat", type=int, choices=range(1, 11))
    cli.add_argument("--budget-ms", type=int)
    cli.add_argument("--target-fps", type=int, default=60)
    cli.add_argument("--memory-mib", type=int)
    cli.add_argument("--max-load-ms", type=int)
    cli.add_argument("--min-accuracy", type=float, default=0.75)
    cli.add_argument("--max-wrong-active", type=int, default=0)
    args = cli.parse_args()
    check_limits(args)
    environment, tasks = load_spec(args.spec.resolve())
    require(not args.out.exists(), "Use a new output directory")
    if args.replay:
        require(not any([args.engine, args.runtime, args.teacher, args.model, args.candidate,
                         args.threads, args.repeat]) and args.budget_ms is None,
                "Cannot change inference settings in an offline replay")
        recording, profiles = read_json(args.replay), {}
    else:
        args.threads = args.threads or 2
        args.repeat = args.repeat or 2
        args.budget_ms = 16 if args.budget_ms is None else args.budget_ms
        args.out.mkdir(parents=True)
        recording, profiles = measure(args, environment, tasks, args.out)
    report = recommend(args, recording, environment, tasks)
    if args.replay:
        args.out.mkdir(parents=True)
    else:
        save(args.out / "measurements.json", recording)
    selected = report["selected"]
    if profiles and selected:
        selected["profile"] = "profile.json"
        target = args.out / selected["profile"]
        save(target, profiles[selected["id"]])
        require(digest(target) == selected["profileSha256"], "Changed profile")
    save(args.out / "recommendation.json", report)
    return {"ok": True, "selected": selected["id"] if selected else None, "count": len(report["candidates"])}


if __name__ == "__main__":
    try:
        print(json.dumps(command()))
    except (KeyError, TypeError, ValueError, RuntimeError, OSError, IndexError, OverflowError, subprocess.SubprocessError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}))
        sys.exit(2)
