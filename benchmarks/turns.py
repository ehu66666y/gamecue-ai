"""Replay authored dialogue and grounded references in Godot. No downloads or services."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import statistics
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BASE = HERE / "results/2026-12-13-turns"
ASIDES = {"breakfast", "hello", "joke", "forecast", "unknown"}


def read(path):
    return json.loads(path.read_text("utf-8"))


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def latency(values):
    return {"n": len(values), "medianUs": statistics.median(values),
            "p95Us": sorted(values)[math.ceil(len(values)*0.95)-1]} if values else {"n": 0}


def score(report, cases):
    rows = report["rows"]
    require(len(rows) == len(cases), "Missing results")
    misses, side, wrong, fired = [], [], [], []
    for i, (prompt, row) in enumerate(zip(cases, rows, strict=True), 1):
        require(type(row["us"]) is int and row["us"] >= 0, "Invalid latency")
        if prompt[2] != row["actual"]:
            misses.append(i)
            if row["state"] == "preview":
                wrong.append(i)
        if row["effects"] or row["state"] == "running":
            fired.append(i)
        if prompt[2] in ASIDES:
            side.append(i)
    return {"n": len(rows), "matched": len(rows)-len(misses), "missedRows": misses,
            "wrongPreviews": wrong, "effects": fired, "asides": len(side),
            "asideMisses": [i for i in side if i in misses],
            "promptLost": [i for i in side if not rows[i-1]["same"] or rows[i-1]["state"] != "clarify"],
            "fast": latency([r["us"] for r in rows if not r["worker"] and r["provider"] not in ("model","rejected","timeout")]),
            "retrieval": latency([r["us"] for r in rows if r["provider"] in ("model","rejected","timeout")]),
            "reviewsUs": [r["us"] for r in rows if r["worker"]]}


def summarize():
    original = read(HERE / "turns-inputs.json")
    new = read(HERE / "turns-followup.json")
    summary = {}
    for name in ("first","reused","followup"):
        summary[name] = score(read(BASE / (name + ".json")), new if name == "followup" else original)
    for name in ("five-way","binary"):
        rows = read(BASE / (name + ".json"))["rows"]
        cases = read(HERE / "reader-inputs.json")
        require(len(rows) == 4*len(cases) == 80, "Expected an ABBA replay")
        ids = read(BASE/"five-way-config.json" if name=="five-way" else ROOT/"godot/data/relations.json")["ids"]
        for i, row in enumerate(rows):
            require(row["reuse"] == (20 <= i < 60) and 0 <= row["cached"] < row["tokens"], "Cache protocol")
            require(row["reuse"] or not row["cached"], "Cache leakage")
            require(len(row["scores"]) == len(ids) and ids[row["scores"].index(max(row["scores"]))] == row["id"], "Invalid scores")
        summary[name] = {"off":latency([r["us"] for r in rows if not r["reuse"]]),
                         "on":latency([r["us"] for r in rows if r["reuse"]]),
                         "coldUs":rows[20]["us"], "hits":sum(r["cached"]>0 for r in rows),
                         "changedVsFirst": [i+1 for i,r in enumerate(rows) if r["id"] != rows[i%20]["id"]]}
    runs = read(BASE / "budgets.json")
    for path, sha in runs["files"].items():
        require(digest(ROOT / path) == sha, "Re-measure changed source " + path)
    for cores in [1,2,4]:
        row = runs["limits"][str(cores)]
        job = row["job"]
        require(job["affinityMask"].bit_count() == cores and job["jobAffinityMask"] == job["affinityMask"]
                and job["cpuRate"] == int(10000*cores/job["logicalCpus"]), "CPU cap mismatch")
        summary["cpu"+str(cores)] = score(row["data"],new)
        warm = runs["warmed"][str(cores)]
        require(warm["job"]["affinityMask"] == job["affinityMask"] and warm["job"]["cpuRate"] == job["cpuRate"]
                and warm["data"]["warmUs"] > 0, "Prewarm conditions changed")
        summary["warm"+str(cores)] = dict(score(warm["data"],new),warmUs=warm["data"]["warmUs"])
    for name, cases in (("offline", new), ("updated", new), ("repeat", original)):
        summary[name] = score(runs[name],cases)
    return summary


def capture(engine, kit, target):
    from win_budget import run
    engine, kit = engine.resolve(strict=True), kit.resolve(strict=True)
    require(not target.exists(), "Use a new output path")
    files = ["godot/data/relations.json","godot/data/side_dialogue.json","godot/demo/room_turns.gd",
             "godot/tests/turns_probe.gd","godot/tests/read_probe.gd","native/runtime.cpp",
             "benchmarks/turns-inputs.json","benchmarks/turns-followup.json","benchmarks/reader-inputs.json"]
    files += ["godot/addons/gamecue_ai/"+f+".gd" for f in ["local_reader","side_dialogue","spatial_choice"]]
    data = {"files": {f:digest(ROOT/f) for f in files}, "engine":digest(engine), "limits":{}, "warmed":{}}
    with tempfile.TemporaryDirectory() as temp:
        project = Path(temp)/"room"
        shutil.copytree(ROOT/"godot",project,ignore=shutil.ignore_patterns(".godot","gamecue","native"))
        env = dict(os.environ, APPDATA=temp, LOCALAPPDATA=temp, HOME=temp,
                   GAMECUE_TURN_CASES=str(HERE/"turns-followup.json"), GAMECUE_READER_CASES=str(HERE/"reader-inputs.json"))
        cmd = [str(engine),"--headless","--path",str(project)]

        def launch(args, cores=0, marker="GAMECUE_TURNS "):
            if cores:
                proc, job = run(cmd+args, cwd=project, env=env, cores=cores)
            else:
                proc = subprocess.run(cmd+args,cwd=project,env=env,timeout=120,encoding="utf-8",
                                      errors="replace",capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
            log = proc.stdout + proc.stderr
            require(proc.returncode == 0 and "ERROR:" not in log and marker in log, log[-1000:])
            if marker:
                value = json.loads(log.split(marker,1)[1].splitlines()[0])
                return {"job":job,"data":value} if cores else value

        probe = ["--script","res://tests/turns_probe.gd"]
        launch(["--editor","--quit"],marker="")
        data["offline"] = launch(probe)
        native = project / "addons/gamecue_ai/native"
        shutil.copytree(kit/"addons/gamecue_ai/native",native)
        data["runtime"] = digest(native/"gamecue.dll")
        bundle = project/"gamecue/bundle.json"
        bundle.parent.mkdir()
        manifest = read(kit/"gamecue/bundle.json")
        for key in ["intent","generate"]:
            filename = key + ".gguf"
            src = kit/"gamecue"/filename
            require(manifest[key]["file"] == filename and manifest[key]["sha256"] == digest(src), "Unexpected GGUF")
            shutil.copyfile(src,bundle.parent/filename)
        manifest["threads"] = 4
        bundle.write_text(json.dumps(manifest),encoding="utf-8")
        data["models"] = manifest
        launch(["--editor","--quit"],marker="")
        data["updated"] = launch(probe)
        env["GAMECUE_TURN_CASES"] = str(HERE/"turns-inputs.json")
        data["repeat"] = launch(probe)
        env["GAMECUE_TURN_CASES"] = str(HERE/"turns-followup.json")
        for cores in [1,2,4]:
            bundle.write_text(json.dumps(dict(manifest,threads=cores)),encoding="utf-8")
            result = launch(["--max-fps","60",*probe],cores)
            require(result["data"]["tier"] == "generate","Expected live decoder")
            data["limits"][str(cores)] = result
            warm = launch(["--max-fps","60",*probe,"--","--prewarm"],cores)
            data["warmed"][str(cores)] = warm
            print(cores, "prefill", warm["data"]["warmUs"], score(warm["data"],read(HERE/"turns-followup.json")),flush=True)
            print(cores, score(result["data"],read(HERE/"turns-followup.json")),flush=True)
        bundle.write_text(json.dumps(manifest),encoding="utf-8")
        data["reader"] = launch(["--script","res://tests/read_probe.gd"],marker="GAMECUE_READER ")
    target.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--engine",type=Path)
    p.add_argument("--kit",type=Path)
    p.add_argument("--output",type=Path)
    p.add_argument("--check",action="store_true")
    args = p.parse_args()
    if args.check:
        result = summarize()
        require(result == read(BASE/"summary.json"),"Stale report")
        print("Verified 0.6 dialogue, CPU budgets and KV comparison.")
    elif args.engine and args.kit and args.output:
        capture(args.engine,args.kit,args.output)
    else:
        p.error("Supply --check or --engine, --kit and --output")
