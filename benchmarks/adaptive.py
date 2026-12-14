"""Paired Rain House evaluation. No answer keys in Godot. Existing records are immutable."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile

from field import BASE, HERE, ROOT, MODELS, PREVIEWS, ASIDES, NAMES, digest, latency, read, put, require
from holdout07.build import probes, verified

DEST = HERE / "results/2026-12-14-adaptive"
TIERS = ("offline", "intent", "generate")
ADAPTERS = ("legacy", "adaptive")
EXT = "975d0731d45abe95ad483b57672366fce8e8d686d35d4adb51b82ecf691d793f"
PROTOCOL = HERE / "holdout07/lock.json"
SMOKE = [["zh", "拿把伸手就够得着的", "cabin"], ["en", "Easiest to reach", "loft"],
         ["zh", "停下", "loft"], ["zh", "红的，不对，改成蓝的", "cabin"],
         ["en", "what's for breakfast", "cabin"], ["en", "closest to me", "loft"],
         ["zh", "递给我离它近的那一把", "cabin"], ["en", "I used to carry the red one", "loft"]]
COLUMNS = ["actual", "wallUs", "source", "worker", "retained", "executed",
           "returnUs", "setupUs", "encoderUs", "decoderUs", "reason"]


def sources():
    paths = [HERE/"adaptive.py", HERE/"field.py", HERE/"holdout07/build.py", PROTOCOL]
    paths += [ROOT/"godot"/name for name in ("demo/adaptive_session.gd", "tests/adaptive_field.gd",
              "addons/gamecue_ai/adaptive.gd", "addons/gamecue_ai/adaptive_review.gd")]
    # The preceding protocol pins the legacy adapter, data, dependencies and scene.
    paths += [ROOT/name for name in read(BASE/"environment.json")["files"] if name.startswith("godot/")]
    return {p.relative_to(ROOT).as_posix():digest(p) for p in sorted(paths)}


def timing(rows, col):
    return latency([[None, r[col]] for r in rows if r[col] >= 0])


def report(cases, groups, rows):
    require(len(rows) == len(cases), "Missing results")
    for r in rows:
        require(len(r) == len(COLUMNS) and r[0] in NAMES | {"timeout"}
                and all(type(r[i]) is bool for i in (3, 4, 5))
                and all(type(r[i]) is int and r[i] >= (-1 if i >= 8 else 0) for i in (1, 6, 7, 8, 9))
                and r[6] <= r[1] and isinstance(r[2], str) and isinstance(r[10], str), "Invalid observation")
    def subset(test):
        pairs = [(c[2], r) for c, g, r in zip(cases, groups, rows) if test(c, g, r)]
        return {"n":len(pairs), "correct":sum(y == r[0] for y, r in pairs),
                "wrongPreview":sum(y != r[0] and r[0] in PREVIEWS for y, r in pairs),
                "executed":sum(r[5] for _, r in pairs), "wallUs":latency([r for _, r in pairs])}
    parts = {"all":lambda c,g,r:True, "zh":lambda c,g,r:c[0]=="zh", "en":lambda c,g,r:c[0]=="en",
             "compound":lambda c,g,r:g["compound"], "action":lambda c,g,r:c[2] in PREVIEWS,
             "stop":lambda c,g,r:c[2]=="cancel", "aside":lambda c,g,r:c[2] in ASIDES,
             "clarify":lambda c,g,r:c[2]=="clarify", "narrative":lambda c,g,r:c[2]=="none",
             "worker":lambda c,g,r:r[3], "inline":lambda c,g,r:not r[3]}
    out = {k:subset(f) for k, f in parts.items()}
    out["families"] = {k:subset(lambda c,g,r:g["family"]==k) for k in sorted({g["family"] for g in groups})}
    out["retainedAsides"] = sum(c[2] in ASIDES and r[4] for c,r in zip(cases,rows))
    out["previewCount"] = sum(r[0] in PREVIEWS for r in rows)
    out["timeout"] = sum(r[0]=="timeout" for r in rows)
    out["errors"] = dict(sorted(Counter(c[2]+" -> "+r[0] for c,r in zip(cases, rows) if c[2]!=r[0]).items()))
    out["setupUs"], out["returnUs"] = timing(rows,7), timing(rows,6)
    out["encoderUs"], out["decoderUs"] = timing(rows,8), timing(rows,9)
    return out


def launch(engine, project, env, args):
    result = subprocess.run([engine,"--headless","--path",project,*args], env=env, cwd=project,
                            timeout=600, capture_output=True, encoding="utf8", errors="replace",
                            creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    log = result.stdout + result.stderr
    require(result.returncode==0 and "ERROR:" not in log, log[:480]+log[-960:])
    return log


def capture(engine, kit, target, smoke):
    engine, kit = engine.resolve(strict=True), kit.resolve(strict=True)
    ref = read(BASE/"environment.json")
    require(digest(engine)==ref["engine"], "Different Godot build")
    native = Path("addons/gamecue_ai/native")
    manifest = read(kit/"gamecue/bundle.json")
    manifest["threads"] = 4
    require(manifest==ref["models"], "Unexpected runtime settings")
    for k in MODELS:
        require(manifest[k]["file"]==k+".gguf" and
                digest(kit/"gamecue"/(k+".gguf"))==MODELS[k]==manifest[k]["sha256"], k)
    libs = {p.name:digest(p) for p in (kit/native).glob("*.dll")}
    require(libs==ref["native"] and digest(kit/native/"gamecue.gdextension")==EXT, "Different native runtime")
    target.mkdir(parents=True, exist_ok=False)
    meta = {"engine":ref["engine"], "platform":platform.platform(), "cpu":platform.processor(),
            "logical":os.cpu_count(), "models":manifest, "native":libs, "extension":EXT, "fpsCap":60,
            "columns":COLUMNS, "smoke":smoke, "files":sources(), "order":[tier+"-"+a for i,tier in enumerate(TIERS)
                    for a in (ADAPTERS if i%2==0 else ADAPTERS[::-1])]}
    put(target/"metadata.json", meta)
    batch = SMOKE if smoke else probes()
    for i, tier in enumerate(TIERS):
        with tempfile.TemporaryDirectory() as temp:
            project = Path(temp)/"room"
            shutil.copytree(ROOT/"godot",project,ignore=shutil.ignore_patterns(".godot","gamecue","native"))
            source = Path(temp)/"input.json"
            put(source,batch)
            env = dict(os.environ,APPDATA=temp,LOCALAPPDATA=temp,HOME=temp,GAMECUE_FIELD_INPUT=str(source),
                       GODOT_SILENCE_ROOT_WARNING="1")
            if tier!="offline":
                (project/native).mkdir()
                for name in list(libs)+["gamecue.gdextension"]:
                    shutil.copyfile(kit/native/name, project/native/name)
                (project/"gamecue").mkdir()
                model = dict(manifest)
                if tier=="intent":
                    del model["generate"]
                for key in MODELS.keys() & model.keys():
                    shutil.copyfile(kit/"gamecue"/(key+".gguf"),project/"gamecue"/(key+".gguf"))
                put(project/"gamecue/bundle.json",model)
            launch(engine,project,env,["--editor","--quit"])
            if smoke:
                opts = ["--","--check-cabin"]
                if tier!="offline":
                    opts += ["--with-encoder"]
                if tier=="generate":
                    opts += ["--with-reader"]
                print(launch(engine,project,env,opts)[-300:])
            for adapter in (ADAPTERS if i%2==0 else ADAPTERS[::-1]):
                args = ["--max-fps","60","--script","res://tests/adaptive_field.gd"]
                if adapter=="legacy":
                    args.extend(["--","--legacy"])
                log = launch(engine,project,env,args)
                data = json.loads(log.split("GAMECUE_ADAPTIVE ",1)[1].splitlines()[0])
                name = tier+"-"+adapter
                require(data["tier"]==tier and len(data["rows"])==len(batch),name)
                path = target/(name+".json")
                with path.open("x",encoding="utf8",newline="\n") as f:
                    json.dump(data,f,ensure_ascii=False,separators=(",",":"))
                    f.write("\n")
                print("Recorded",name, data["rows"] if smoke else "",flush=True)
    require(meta["files"]==sources(),"Source changed during replay")
    if not smoke:
        put(target/"summary.json",summarize(target))
        check(target)


def summarize(folder):
    cases, groups = verified()
    meta = read(folder/"metadata.json")
    ref = read(BASE/"environment.json")
    require(meta["files"]==sources() and meta["columns"]==COLUMNS and not meta["smoke"]
            and all(meta[key]==ref[key] for key in ["engine","models","native"])
            and meta["fpsCap"]==60 and meta["extension"]==EXT, "Configuration changed")
    output = {"metadataSha256":digest(folder/"metadata.json"), "runs":{}, "paired":{}}
    for tier in TIERS:
        answers = []
        for adapter in ADAPTERS:
            name = tier+"-"+adapter
            path = folder/(name+".json")
            raw = read(path)
            require(raw["tier"]==tier,name)
            stats = report(cases,groups,raw["rows"])
            stats["sha256"] = digest(path)
            output["runs"][name] = stats
            answers.append([c[2]==r[0] for c,r in zip(cases,raw["rows"])])
        output["paired"][tier] = dict(sorted(Counter(
            ("both" if x else "gained") if y else ("lost" if x else "neither")
            for x,y in zip(*answers)).items()))
    return output


def check(folder):
    stats = summarize(folder)
    require(stats==read(folder/"summary.json"),"Result drift")
    for name, r in stats["runs"].items():
        print(name, r["all"], "action",r["action"]["correct"], "stop",r["stop"]["correct"],
              "compound",r["compound"]["correct"], "worker",r["worker"]["n"])
        require(not r["all"]["executed"],"Unconfirmed execution")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check",action="store_true")
    mode.add_argument("--smoke",action="store_true")
    mode.add_argument("--capture",action="store_true")
    ap.add_argument("--out",type=Path)
    ap.add_argument("--engine",type=Path)
    ap.add_argument("--kit",type=Path)
    args = ap.parse_args()
    if args.check:
        check(args.out or DEST)
    else:
        if not (args.engine and args.kit and args.out):
            ap.error("Capture needs --engine, --kit and a new --out directory")
        capture(args.engine,args.kit,args.out,args.smoke)
