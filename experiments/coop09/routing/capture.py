"""Answer-free capture. The holdout mode reads only masked.json and worlds.json."""
import argparse
import csv
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DRIVERS = ROOT/"benchmarks/drivers07"
ART = ROOT/".artifacts/coop09-router"
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(HERE.parent))
from fit import CORPORA
from lanes import render
from replay import SDK, run, unity_commands

FIELDS = ("tick","route","verb","target","reason","hasToken","canConfirm","ticks")
LOCK = HERE/"holdout/lock.json"


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text("utf-8-sig"))


def encode(data):
    return (json.dumps(data,ensure_ascii=False,separators=(",",":"),sort_keys=True,allow_nan=False)+"\n").encode()


def write(path, data):
    with path.open("xb") as sink:
        sink.write(encode(data))


def corpus(source):
    # For independent hosts the dispatcher sees no label, group, frequency or judge metadata.
    if source is not None:
        return read(source/"worlds.json"), read(source/"masked.json")
    worlds, turns = [], []
    for i,name in enumerate(CORPORA):
        new = read(ROOT/"benchmarks"/name/"worlds.json")
        for w in new:
            w["id"] = f"{i}."+w["id"]
        for c in read(ROOT/"benchmarks"/name/"cases.json"):
            turns.append([f"{i}."+c[0],*c[1:4]])
        worlds.extend(new)
    return worlds,turns


def payload(worlds, turns, withdraw):
    check(len({w["id"] for w in worlds})==len(worlds) and len(worlds)>0,"world keys")
    check(all(len(t)==4 and all(isinstance(k,str) for k in t) for t in turns),"masked rows")
    data = {"worlds":list(worlds),"turns":list(turns)}
    if withdraw:
        for j in range(max(len(w["items"]) for w in worlds)):
            present = set()
            prefix = f"{j}_"
            for w in worlds:
                rows = w["items"]
                check(len({r["id"] for r in rows})==len(rows), "one row per object")
                if j >= len(rows):
                    continue
                present.add(w["id"])
                data["worlds"].append({**w, "id":prefix+w["id"],"items":rows[:j]+rows[j+1:]})
            data["turns"].extend([[prefix+t[0],*t[1:]] for t in turns if t[0] in present])
    return data


def driver(kind, model):
    gd = kind=="godot"
    path = DRIVERS/("transfer_replay.gd" if gd else "TransferReplay.cs")
    source = path.read_text("utf8")
    if not model:
        return source
    # Keep the timer boundaries, row serializer and frame creation identical to v0.8.
    changes = [
        ("addons/gamecue_ai/live_commands.gd","speech_reader.gd"),
        ("var slots := {}", """var model := Commands.Head.new()
\tif not model.load_bytes(FileAccess.get_file_as_bytes("res://speech.bin")):
\t\tpush_error("Invalid head")
\t\tquit(2)
\t\treturn
\tvar slots := {}"""),
        ("Commands.new()", "Commands.new(model)"),
    ] if gd else [
        ("using LSM.GameAI;", "using LSM.GameAI;\nusing LSM.GameAI.Cooperation;"),
        ("public Slot(World world)", "public Slot(World world, SpeechHead model)"),
        ("LiveCommands Commands;", "SpeechReader Commands;"),
        ("new LiveCommands(new InteractionSession(1)", "new SpeechReader(model, new InteractionSession(1)"),
        ("long setup = Stopwatch.GetTimestamp();",
         'long setup = Stopwatch.GetTimestamp();\n        var model = new SpeechHead(File.ReadAllBytes("speech.bin"));'),
        ("new Slot(world)", "new Slot(world, model)"),
        ("LiveCommands commands =", "SpeechReader commands ="),
        ("ScopedTurn reply =", "SpeechReader.Result reply ="),
    ]
    for old,new in changes:
        check(source.count(old)==1,"v0.8 driver signature changed")
        source = source.replace(old,new)
    return source


def prepare(work, engine, editor, binary, inputs, hosts, arms):
    jobs = {}
    if "unity" in hosts:
        compiler,mono = unity_commands(editor)
    for opt in (False,True):
        libs = work/("fast" if opt else "original")
        shutil.copytree(SDK,libs/"sdk")
        if opt:
            (libs/"sdk/CommandLanguage.cs").write_bytes(render(True).encode())
        for f in HERE.glob("Speech*.cs"):
            shutil.copyfile(f,libs/f.name)
        if "unity" in hosts:
            run([*compiler,"-target:library","-out:LSM.GameAI.dll",*sorted((libs/"sdk").rglob("*.cs"))],libs)
            run([*compiler,"-target:library","-out:Routing.dll","-r:LSM.GameAI.dll",*sorted(libs.glob("Speech*.cs"))],libs)
        (libs/"Reader.csproj").write_text(
            '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>netstandard2.1</TargetFramework>'
            '<LangVersion>8.0</LangVersion><Nullable>disable</Nullable><ImplicitUsings>disable</ImplicitUsings>'
            '</PropertyGroup></Project>',encoding="utf8")
    for arm in arms:
        libs = work/("original" if arm=="default" else "fast")
        for kind in hosts:
            where = work/(kind+"-"+arm)
            where.mkdir()
            model = arm == "pair"
            (where/"input.json").write_bytes(inputs)
            if model:
                shutil.copyfile(binary,where/"speech.bin")
            source = driver(kind,model)
            if kind=="godot":
                (where/"project.godot").write_bytes(b'config_version=5\n[application]\nconfig/name="Speech"\n')
                shutil.copytree(ROOT/"godot/addons/gamecue_ai",where/"addons/gamecue_ai")
                if arm!="default":
                    (where/"addons/gamecue_ai/command_language.gd").write_bytes(render(False).encode())
                (where/"main.gd").write_bytes(source.encode())
                if model:
                    for f in HERE.glob("speech_*.gd"):
                        shutil.copyfile(f,where/f.name)
                cmd = [engine.resolve(),"--headless","--path",where,"--script","res://main.gd"]
            else:
                (where/"TransferReplay.cs").write_bytes(source.encode())
                if kind=="unity":
                    for lib in ("LSM.GameAI.dll","Routing.dll"):
                        shutil.copyfile(libs/lib,where/lib)
                    run([*compiler,"-target:exe","-r:LSM.GameAI.dll","-r:Routing.dll","-out:transfer.exe","TransferReplay.cs"],where)
                    cmd = [mono,where/"transfer.exe"]
                else:
                    project = escape(str(libs/"Reader.csproj"))
                    (where/"transfer.csproj").write_text(
                        '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net10.0</TargetFramework>'
                        '<OutputType>Exe</OutputType><LangVersion>8.0</LangVersion><Nullable>disable</Nullable>'
                        '<ImplicitUsings>disable</ImplicitUsings></PropertyGroup><ItemGroup>'
                        f'<ProjectReference Include="{project}"/></ItemGroup></Project>',encoding="utf8")
                    run(["dotnet","restore","transfer.csproj","--configfile",ROOT/"NuGet.Config"],where)
                    run(["dotnet","build","transfer.csproj","--no-restore","-c","Release"],where)
                    cmd = ["dotnet",where/"bin/Release/net10.0/transfer.dll"]
            jobs[kind,arm] = where,cmd,sha256(source.encode()).hexdigest()
    return jobs


def record(where,cmd,out,kind,turns):
    run(cmd,where,"GAMECUE_TRANSFER07 ")
    raw = read(where/("godot.json" if kind=="godot" else "unity.json"))
    check(raw["frequency"]>0 and len(raw["rows"])==len(turns),"missing output")
    with out.open("x",encoding="utf8",newline="") as f:
        sink = csv.writer(f,lineterminator="\n")
        sink.writerow(FIELDS)
        for i,(row,turn) in enumerate(zip(raw["rows"],turns),1):
            check(row["input"]==turn and i==row["tick"] and row["ticks"]>=0,"unpaired trace")
            check(row["hasToken"]==row["canConfirm"]==(row["route"]=="preview"),"receipt mismatch")
            sink.writerow([int(row[n]) if type(row[n]) is bool else row[n] for n in FIELDS])
    return {"sha256":digest(out),"frequency":raw["frequency"],"setupTicks":raw["setupTicks"],"rows":len(turns)}


def sources():
    files = {HERE/"capture.py", HERE/"fit.py", HERE/"signals.json", HERE/"emit.py", HERE.parent/"replay.py",
             HERE/"lanes.py",ROOT/"tools/gamecue_fit/command_grammar.py",ROOT/"tools/gamecue_fit/scene_prefilter.py",
             DRIVERS/"transfer_replay.gd",DRIVERS/"TransferReplay.cs", *HERE.glob("Speech*.cs"), *HERE.glob("speech_*.gd"),
             *SDK.rglob("*.cs"), *(ROOT/"godot/addons/gamecue_ai").rglob("*.gd")}
    files.update(ROOT/"benchmarks"/d/n for d in CORPORA for n in ("worlds.json","cases.json"))
    return {**{p.relative_to(ROOT).as_posix():sha256(p.read_text("utf-8").encode()).hexdigest() for p in sorted(files)},
            **{name:sha256(render(cs).encode()).hexdigest() for cs,name in ((True,"generated.cs"),(False,"generated.gd"))}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine",type=Path)
    parser.add_argument("--editor",type=Path)
    parser.add_argument("--binary",type=Path,default=ART/"speech.bin")
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--holdout",type=Path,help="Already committed masked.json + worlds.json, no labels")
    parser.add_argument("--withdraw",action="store_true",help="Also omit each visible item in turn")
    parser.add_argument("--skip-baseline",action="store_true",help="Development only")
    opt = parser.parse_args()
    hosts = ["dotnet"]
    if opt.engine:
        hosts.append("godot")
    if opt.editor:
        hosts.append("unity")
    arms = ["pair"] if opt.skip_baseline else ["default","indexed","pair"]
    head = digest(opt.binary)
    frozen = sources()
    locked = read(LOCK)
    if opt.holdout:
        check(not opt.skip_baseline and opt.withdraw,"holdout needs baseline and omissions")
        check(head == locked["modelDigest"], "model changed")
        check(sha256(encode(frozen)).hexdigest()==locked["sourceDigest"],"reader changed")
        for name in ("masked.json","worlds.json"):
            check(digest(opt.holdout/name)==locked[name],"input commitment")
    worlds,turns = corpus(opt.holdout)
    data = payload(worlds,turns,opt.withdraw)
    if opt.holdout:
        check(len(turns)==256 and len(worlds)==4 and all(len(w["items"])==6 for w in worlds),"wrong study")
    inputs = encode(data)
    opt.out.mkdir(exist_ok=False,parents=True)
    ART.mkdir(exist_ok=True,parents=True)
    log = {"sourceDigest":sha256(encode(frozen)).hexdigest(),"modelDigest":head,
           "inputDigest":sha256(inputs).hexdigest(),"source":"held_out" if opt.holdout else "development",
           "primary":len(turns),"total":len(data["turns"]),"started":datetime.now(timezone.utc).isoformat(),
           "platform":platform.system()+" "+platform.release()+" "+platform.machine(),
           "runtime":run(["dotnet","--version"]).strip(),"python":platform.python_version(),"runs":{}}
    if opt.engine:
        log["godot"] = run([opt.engine.resolve(),"--version"]).strip()
    if opt.editor:
        _,mono = unity_commands(opt.editor)
        log["mono"] = run([mono,"--version"]).splitlines()[0]
        log["monoFile"] = digest(mono)
        log["unityCompiler"] = digest(opt.editor.resolve().parent/"Data/DotNetSdkRoslyn/csc.dll")
    with TemporaryDirectory(dir=ART) as folder:
        jobs = prepare(Path(folder),opt.engine,opt.editor,opt.binary,inputs,hosts,arms)
        for (kind,arm),(where,cmd,codehash) in jobs.items():
            name = f"{kind}-{arm}.csv"
            stats = record(where,cmd,opt.out/name,kind,data["turns"])
            log["runs"][name] = {**stats,"driver":codehash}
            print(name,stats["rows"],stats["sha256"],flush=True)
    check(frozen==sources() and head==digest(opt.binary),"sources changed during capture")
    log["sealed"] = datetime.now(timezone.utc).isoformat()
    write(opt.out/"capture.json",log)
    print("CAPTURE_SEAL",digest(opt.out/"capture.json"))


if __name__=="__main__":
    main()
