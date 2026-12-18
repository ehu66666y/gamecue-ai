"""Replay developer-authored examples locally. No actions are confirmed or applied."""
import argparse
from collections import Counter
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROUTES = {"preview", "clarify", "cancel", "none"}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def load(path):
    return json.loads(path.read_text("utf-8-sig"))


def plain(text):
    return (isinstance(text,str) and text.strip() and
            all(ord(c) >= 32 and not 127 <= ord(c) < 160 and ord(c) not in (0x2028,0x2029)
                and not 0xe000 <= ord(c) <= 0xe002 for c in text))


def validate_catalog(scene):
    """Reject invalid alias lists at preparation time, before launching any host."""
    def literal(text):
        return (plain(text) and text == text.strip() and len(text.encode("utf-16-le")) <= 128
                and not any(s in text for s in ("<", ">", "\x60\x60\x60", "\ue003"))
                and not any(0x202a <= ord(c) <= 0x202e or 0x2066 <= ord(c) <= 0x2069 for c in text))
    verbs = scene["verbs"]
    name = scene["id"]
    require(len(verbs) <= 128, f"{name} has more than 128 actions")
    for verb, words in verbs.items():
        require(isinstance(verb, str) and 1 <= len(verb) <= 64 and verb.isascii() and
                all(c.isalnum() or c in "_.-" for c in verb), f"invalid action id in {name}")
        require(isinstance(words, list) and 1 <= len(words) <= 64,
                f"{name}/{verb} requires 1..64 aliases")
        for i,word in enumerate(words):
            require(literal(word), f"invalid {name}/{verb} alias at index {i} (max 64 UTF-16 units)")
    labels = scene.get("addresses", [])
    require(isinstance(labels, list) and len(labels) <= 16 and all(literal(x) for x in labels),
            f"invalid addresses in {name} (up to 16 literal aliases)")


def dataset(data):
    """Construct the exact transfer driver format, keeping all answers outside it."""
    scenes = {}
    for source in data["worlds"]:
        key = source["id"]
        require(plain(key) and key not in scenes,"unique scene id")
        require(plain(source["actor"]) and isinstance(source["verbs"],dict) and source["verbs"],"actor and verbs")
        validate_catalog(source)
        current = {k:source[k] for k in ("id","actor","verbs")}
        current.update(addresses=source.get("addresses",[]), items=[])
        if "public_nouns" in source:
            terms = source["public_nouns"]
            require(isinstance(terms,list) and 0<len(terms)<=4096 and all(plain(t) for t in terms),
                    "empty or invalid public vocabulary")
            current["public_nouns"]=terms
        ids=set()
        require(isinstance(source["items"],list) and len(source["items"])<=128, "observe at most 128 objects")
        for item in source["items"]:
            require(plain(item["id"]) and item["id"] not in ids and plain(item["label"]), "id, label")
            ids.add(item["id"])
            require(isinstance(item["verbs"],list) and item["verbs"] and
                    all(v in source["verbs"] for v in item["verbs"]), "unsupported item verb")
            names = item.get("names",[])
            require(isinstance(names,list) and len(names)<=16 and all(plain(t) for t in names),
                    "up to 16 aliases per item, in addition to label")
            generation = item.get("generation",1)
            require(type(generation) is int and 0<generation<2**53,"bad generation")
            obj = {k:item[k] for k in ("id","label","verbs")}
            obj.update(names=names,generation=generation,tags=item.get("tags",[]))
            for k in ("distance","player_distance","horizontal","alignment"):
                number = item[k]
                require(type(number) in (float,int) and math.isfinite(number) and abs(number)<1e20,"bad "+k)
                obj[k]=number
            require(min(obj["distance"],obj["player_distance"])>=0 and abs(obj["alignment"])<=1,"out of range")
            current["items"].append(obj)
        scenes[key]=current
    turns,expected=[],[]
    for j,case in enumerate(data["cases"],1):
        require(isinstance(case,list) and len(case) in (4,7,8) and all(type(x) is str for x in case),
                f"case {j} needs 4, 7 or 8 strings")
        world,lang,line,prior=case[:4]
        require(world in scenes and plain(line) and len(line.encode("utf-16-le"))<=512,f"bad case {j}")
        require(not prior or prior in scenes[world]["verbs"], f"unknown offered verb at {j}")
        turns.append(case[:4])
        want=case[4:7]
        if want:
            route,verb,target=want
            eligible = {(v,t["id"]) for t in scenes[world]["items"] for v in t["verbs"]}
            require(route in ROUTES and ((verb,target) in eligible if route=="preview" else not verb and not target),
                    f"invalid key at {j}")
        expected.append(want)
    require(turns and len(turns)<=50000, "use 1 to 50000 turns per run")
    return {"worlds":list(scenes.values()),"turns":turns},expected


def engine_run(cmd, folder, marker=""):
    proc = subprocess.run(cmd,cwd=folder,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                          timeout=300,env={**os.environ,"DOTNET_CLI_TELEMETRY_OPTOUT":"1"})
    text = proc.stdout.decode("utf8","replace")
    if proc.returncode or "ERROR:" in text or marker not in text:
        raise RuntimeError(f"{Path(cmd[0]).name} failed\n"+text[-2000:])


def compile_mono(editor,folder,source):
    data=editor.resolve(strict=True).parent/"Data"
    net=data/"NetStandard"
    compiler=[data/"NetCoreRuntime/dotnet.exe",data/"DotNetSdkRoslyn/csc.dll","-nologo","-noconfig",
              "-nostdlib","-langversion:8.0","-warnaserror+","-define:UNITY_2022_3_OR_NEWER;UNITY_STANDALONE_WIN",
              "-r:"+str(net/"ref/2.1.0/netstandard.dll")]
    compiler.extend("-r:"+str(f) for f in sorted((net/"compat/2.1.0/shims/netfx").glob("*.dll")))
    engine_run([*compiler,"-target:library","-out:Runtime.dll",*sorted(Path("Runtime")/f.name for f in (folder/"Runtime").glob("*.cs"))],folder)
    engine_run([*compiler,"-target:exe","-r:Runtime.dll","-out:Probe.exe",source],folder)
    return [data/"MonoBleedingEdge/bin/mono.exe",folder/"Probe.exe"]


def launch(host, payload, engine=None, editor=None, test="reader"):
    with TemporaryDirectory(prefix="gamecue-check-") as tmp:
        game=Path(tmp)
        if host=="godot":
            shutil.copytree(HERE/"Godot",game,dirs_exist_ok=True)
            driver=test+".gd"
            shutil.copyfile(HERE/"probes"/driver,game/driver)
            (game/"project.godot").write_text('config_version=5\n[application]\nconfig/name="GameCue Lab"\n',encoding="utf8")
            command=[engine.resolve(strict=True),"--headless","--path",game,
                     "--log-file",game/"test.log","--script","res://"+driver]
        else:
            shutil.copytree(HERE/"CSharp"/"Runtime",game/"Runtime")
            shutil.copyfile(HERE/"CSharp/Resources/GameCueLab.bytes",game/"speech.bin")
            driver=test+".cs"
            shutil.copyfile(HERE/"probes"/driver,game/driver)
            if host=="unity":
                command=compile_mono(editor,game,driver)
            else:
                for f in ("NuGet.Config","Probe.csproj"):
                    shutil.copyfile(HERE/"probes"/f,game/f)
                engine_run(["dotnet","restore","Probe.csproj","--configfile","NuGet.Config"],game)
                engine_run(["dotnet","build","Probe.csproj","--no-restore","-c","Release"],game)
                command=["dotnet",game/"bin/Release/net10.0/Probe.dll"]
        (game/"input.json").write_text(json.dumps(payload,ensure_ascii=False,allow_nan=False),encoding="utf8")
        if test!="reader":
            marker={"references":"REFERENCE 174 ","glossary":"GLOSSARY 163 2","spaces":"SPACING 17","receipts":"RECEIPTS 269 15 9 3"}[test]
            engine_run(command,game,marker)
            print(host,marker)
            return
        engine_run(command,game,"GAMECUE_TRANSFER07 ")
        results=load(game/(host+".json"))
        require(results.get("host")==host, "runtime identity mismatch")
        require(len(results["rows"])==len(payload["turns"]) and results["frequency"]>0,"incomplete run")
        permits = {w["id"]:{(verb,item["id"]) for item in w["items"] for verb in item["verbs"]}
                   for w in payload["worlds"]}
        for i,(row,turn) in enumerate(zip(results["rows"],payload["turns"],strict=True),1):
            require(row["input"]==turn and row["tick"]==i and row["ticks"]>=0,"mismatched request")
            preview=row["route"]=="preview"
            require(row["hasToken"]==row["canConfirm"]==preview,"token mismatch")
            pair=(row["verb"],row["target"])
            require(pair in permits[turn[0]] if preview else pair==("",""),"target outside the permitted frame")
            del row["input"]  # Keep the prompt out of the report.
        return results


def metrics(trace, expected):
    rows=trace["rows"]
    histogram=Counter()
    for i,(row,want) in enumerate(zip(rows,expected,strict=True),1):
        if not want:
            continue
        got=[row["route"],row["verb"],row["target"]]
        histogram["scored"]+=1
        histogram["exact"]+=int(want==got)
        if want[0]=="preview":
            histogram["intended"]+=1
            histogram["rightPreview"]+=int(want==got)
            histogram["wrongTargetOrVerb"]+=int(got[0]=="preview" and got!=want)
        else:
            histogram["notAnAction"]+=1
            histogram["falsePreview"]+=int(got[0]=="preview")
        if want[0]=="cancel":
            histogram["stops"]+=1
            histogram["missedStop"]+=int(got[0]!="cancel")
    micros=sorted(r["ticks"]*1e6/trace["frequency"] for r in rows)
    return {**histogram,"rows":len(rows),
            "setupUs":round(trace["setupTicks"]*1e6/trace["frequency"],3),
            "prewarmUs":round(trace["warmTicks"]*1e6/trace["frequency"],3),
            "firstUs":round(rows[0]["ticks"]*1e6/trace["frequency"],3),
            "us":{f"p{q}":round(micros[(q*len(rows)+99)//100-1],3) for q in (50,95,99)}}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--scene",type=Path,default=HERE/"lesson.json")
    p.add_argument("--engine",type=Path,help="Godot 4.8 executable")
    p.add_argument("--editor",type=Path,help="Unity 2022.3 compiler and Mono only")
    p.add_argument("--skip-dotnet",action="store_true")
    p.add_argument("--prewarm",action="store_true",help="Rehearse with a private, synthetic actor during setup")
    p.add_argument("--no-glossary",action="store_true")
    p.add_argument("--text",help="One unscored line. Use --world or the first scene.")
    p.add_argument("--world")
    p.add_argument("--offer",default="")
    p.add_argument("--report",type=Path,help="New JSON file, includes suggested IDs but no utterances")
    p.add_argument("--check",action="store_true",help="Also run lifecycle tests and fail on labeled misses")
    args=p.parse_args()
    hosts=([] if args.skip_dotnet else ["dotnet"])+(["godot"] if args.engine else [])+(["unity"] if args.editor else [])
    require(hosts,"pick a host")
    data=load(args.scene)
    if args.text is not None:
        data["cases"]=[[args.world or data["worlds"][0]["id"],"local",args.text,args.offer]]
    if args.no_glossary:
        for world in data["worlds"]:
            world.pop("public_nouns",None)
    payload,expected=dataset(data)
    payload["prewarm"]=args.prewarm
    out={}
    previous=None
    failed=False
    for host in hosts:
        trace=launch(host,payload,args.engine,args.editor)
        summary=metrics(trace,expected)
        decisions=[[r[k] for k in ("route","verb","target","hasToken","canConfirm")] for r in trace["rows"]]
        if previous is None:
            previous=decisions
        summary["decisionDifferences"]=sum(a!=b for a,b in zip(decisions,previous,strict=True))
        out[host]={"metrics":summary,"trace":trace}
        print(host,json.dumps(summary,sort_keys=True))
        for i,(r,want) in enumerate(zip(trace["rows"],expected),1):
            if i<=20 or (want and decisions[i-1][:3]!=want):
                print(f'{i:4} {r["route"]:8} {r["verb"]} {r["target"]} ({r["reason"]})',
                      "" if not want or decisions[i-1][:3]==want else "expected "+" ".join(want))
        if args.check:
            for name in ("spaces","glossary","receipts","references"):
                launch(host,{},args.engine,args.editor,name)
            failed |= summary.get("exact",0)!=summary.get("scored",0) or summary["decisionDifferences"]!=0
    if args.report:
        with args.report.open("x",encoding="utf8") as f:
            json.dump(out,f,ensure_ascii=False,allow_nan=False,indent=2)
            f.write("\n")
    return 1 if failed else 0


if __name__=="__main__":
    sys.exit(main())
