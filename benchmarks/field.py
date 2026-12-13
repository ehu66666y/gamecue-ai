"""Sealed Rain House follow-ups. Expected labels never enter the Godot project."""
import argparse
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BASE = HERE / "results/2026-12-13-field"
LOCK = HERE / "field.lock.json"
PREVIEWS = {"red", "blue", "exit", "wood"}
ASIDES = {"breakfast", "forecast", "joke", "hello", "unknown"}
NAMES = PREVIEWS | ASIDES | {"cancel", "none", "clarify"}
MODELS = {"intent":"5a88d266870fbd27c6f329df60de80e2d4cf3bbd5e6f080bd5c1b2e5abb12039",
          "generate":"74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(file):
    with file.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def read(file):
    return json.loads(file.read_text(encoding="utf-8"))


def put(file, data):
    with file.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def inputs(file):
    lock = read(LOCK)
    require(digest(file) == lock["acceptedSha256"], "Different input seal")
    rows = read(file)
    require(len(rows) == lock["rows"] and Counter(c[0] for c in rows) == {"zh":78, "en":32}, "Count mismatch")
    require(all(c[2] in NAMES and c[3] in ("loft", "cabin") for c in rows), "Invalid labels or layouts")
    return rows


def capture(engine, kit, source, target, smoke):
    require(not target.exists(), "Use a new destination")
    kit, engine = kit.resolve(strict=True), engine.resolve(strict=True)
    lock = read(LOCK)
    probes = [["zh","蓝色","cabin"],["en","stop","loft"],["en","what's for breakfast","cabin"],
              ["zh","拿把伸手就够得着的","cabin"],["en","the one by your side","loft"],
              ["zh","去门口","cabin"],["en","Light the stove","loft"]] if smoke else [
                  [lang, text, layout] for lang, text, _, layout in inputs(source)]
    target.mkdir(parents=True)
    if not smoke:
        shutil.copyfile(source, target / "accepted.json")
    native = Path("addons/gamecue_ai/native")
    manifest = read(kit / "gamecue/bundle.json")
    manifest["threads"] = 4
    for k in MODELS:
        require(manifest[k]["file"] == k+".gguf" and
                digest(kit / "gamecue" / (k+".gguf")) == MODELS[k] == manifest[k]["sha256"], k)
    paths = [ROOT/"godot"/f for f in ("project.godot","tests/field.gd","demo/room_turns.gd",
             "demo/companion_session.gd","demo/cabin_world.gd","demo/room_history.gd")]
    paths += list((ROOT/"godot/data").glob("*.json"))
    paths += [p for p in (ROOT/"godot/addons/gamecue_ai").glob("*.gd")
              if p.stem not in {"behavior_heads","cuepack","cuepack_schema","nav_approach_3d","crowd"}]
    meta = {"engine":digest(engine),"platform":platform.platform(),"processor":platform.processor(),
            "logical":os.cpu_count(),"models":manifest,"smoke":smoke,
            "native":{p.name:digest(p) for p in (kit/native).glob("*.dll")},
            "files":{p.relative_to(ROOT).as_posix():digest(p) for p in sorted(paths+[LOCK,Path(__file__).resolve()])}}
    put(target/"environment.json",meta)
    # No score or utterance output during measurement. Each process writes an immutable run.
    for tier in lock["tiers"]:
        with tempfile.TemporaryDirectory() as temp:
            project = Path(temp)/"room"
            shutil.copytree(ROOT/"godot",project,ignore=shutil.ignore_patterns(".godot","gamecue","native"))
            batch = Path(temp)/"batch.json"
            put(batch, probes)
            env = dict(os.environ,APPDATA=temp,LOCALAPPDATA=temp,HOME=temp,
                       GAMECUE_FIELD_INPUT=str(batch),GODOT_SILENCE_ROOT_WARNING="1")
            if tier != "offline":
                shutil.copytree(kit/native,project/native)
                (project/"gamecue").mkdir()
                model = dict(manifest)
                if tier == "intent":
                    del model["generate"]
                for k in MODELS:
                    if k in model:
                        shutil.copyfile(kit/"gamecue"/(k+".gguf"),project/"gamecue"/(k+".gguf"))
                put(project/"gamecue/bundle.json", model)

            def launch(args):
                cmd = [str(engine),"--headless","--path",str(project)]+args
                proc = subprocess.run(cmd,cwd=project,env=env,timeout=180,capture_output=True,encoding="utf-8",
                                      errors="replace",creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
                log = proc.stdout + proc.stderr
                require(proc.returncode == 0 and "ERROR:" not in log, log[-1400:])
                return log

            launch(["--editor","--quit"])
            for trial in range(1,2 if smoke else lock["repetitions"]+1):
                for adapter in ("candidate","baseline"):
                    args = ["--max-fps","60","--script","res://tests/field.gd"]
                    if adapter == "baseline":
                        args.extend(["--","--baseline"])
                    log = launch(args)
                    result = json.loads(log.split("GAMECUE_FIELD ",1)[1].splitlines()[0])
                    name = f"{tier}-{adapter}-{trial}"
                    put(target/(name+".json"),result)
                    require(len(result["rows"]) == len(probes) and result["tier"] == tier, name)
                    print("Recorded",name,flush=True)


def latency(rows):
    us = sorted(r[1] for r in rows)
    if not us:
        return {"n":0}
    return {"n":len(us), **{f"p{p}":us[math.ceil(p*len(us)/100)-1] for p in (50,95,99)}, "max":us[-1]}


def score(cases, rows):
    require(len(cases)==len(rows), "Truncated trial")
    out = Counter()
    for (_,_,expected,_), (actual,us,_,worker,same,started,moved,effect) in zip(cases,rows):
        require(actual in NAMES|{"timeout"} and type(us) is int and us>=0 and
                all(type(b) is bool for b in (worker,same,started,moved,effect)), "Malformed outcome")
        wrong = expected!=actual
        out.update(n=1,correct=int(not wrong),wrongPreview=int(wrong and actual in PREVIEWS),
                   missedPreview=int(expected in PREVIEWS and actual not in PREVIEWS),
                   lostOffer=int(expected in ASIDES and not same),started=int(started),moved=int(moved),
                   effect=int(effect),worker=int(worker),timeout=int(actual=="timeout"))
    return dict(out)


def summarize(target):
    cases = inputs(target/"accepted.json")
    meta = read(target/"environment.json")
    require(not meta["smoke"] and meta["models"]["threads"]==4, "Not a production run")
    for k, h in MODELS.items():
        require(meta["models"][k]["sha256"]==h, "Model drift")
    for path,h in meta["files"].items():
        require(digest(ROOT/path)==h, "Measured source changed: "+path)
    result = {}
    for tier in read(LOCK)["tiers"]:
        for adapter in ["candidate","baseline"]:
            name = tier+"-"+adapter
            runs = [read(target/f"{name}-{i}.json") for i in (1,2,3)]
            require(all(r["tier"]==tier for r in runs), "Tier mismatch")
            first = runs[0]["rows"]
            pooled = [row for r in runs for row in r["rows"]]
            def part(index, key):
                pairs = [(c,r) for c,r in zip(cases,first) if c[index]==key]
                return score([p[0] for p in pairs],[p[1] for p in pairs])
            result[name] = {"first":score(cases,first),"trials":[score(cases,r["rows"]) for r in runs],
                "changed":sum(len({r["rows"][i][0] for r in runs})>1 for i in range(len(cases))),
                "byLanguage":{k:part(0,k) for k in ("zh","en")},
                "byLabel":{k:part(2,k) for k in sorted(NAMES)},
                "misses":[i+1 for i,(c,r) in enumerate(zip(cases,first)) if c[2]!=r[0]],
                "firstUs":latency(first),"allUs":latency(pooled),
                "readerUs":latency([r for r in pooled if r[3]]),"otherUs":latency([r for r in pooled if not r[3]]),
                "prefillUs":[r["prefillUs"] for r in runs],"startupUs":[r["startupUs"] for r in runs]}
    return result


if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--engine",type=Path)
    p.add_argument("--kit",type=Path)
    p.add_argument("--input",type=Path,default=BASE/"accepted.json")
    p.add_argument("--out",type=Path)
    p.add_argument("--check",action="store_true")
    p.add_argument("--smoke",action="store_true")
    args = p.parse_args()
    if args.check:
        target = args.out or BASE
        require(read(target/"summary.json")==summarize(target),"Summary drift")
        print("Field scores and hashes verified.")
    else:
        if not (args.engine and args.kit and args.out):
            p.error("Supply --engine --kit --out for capture")
        capture(args.engine,args.kit,args.input,args.out,args.smoke)
        if not args.smoke:
            put(args.out/"summary.json",summarize(args.out))
