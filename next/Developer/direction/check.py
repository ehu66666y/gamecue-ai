"""Cross-engine checks. Opt in to the pinned CPU run with --worker GameCueStory."""
import argparse
import itertools
import json
import os
import runpy
import shutil
import statistics
import subprocess
import tempfile
import time
from dataclasses import dataclass, replace
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
WEEKS = "weeks_same_beat_tone_weight"
SOURCES = ("StoryAdvisor", "GestureRecollection", "StoryWorker", "GesturePlayer",
           "GestureWeights", "LocalStoryWire", "GestureDirection")
PROMPT_SHA = "775d0e8adf2aa667bc7b61736bc13f3678e5bb0e2cd972f6973b3cce4d42b699"


def require(ok, why):
    if not ok:
        raise ValueError(why)


def run(root, args):
    env = dict(os.environ, TEMP=str(root), TMP=str(root), APPDATA=str(root),
               DOTNET_CLI_HOME=str(root), DOTNET_CLI_TELEMETRY_OPTOUT="1",
               DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1", DOTNET_GENERATE_ASPNET_CERTIFICATE="false",
               DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", NUGET_PACKAGES=str(root / "packages"))
    work = subprocess.run(args, cwd=root, env=env, timeout=120, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log = work.stdout.decode("utf8", "replace").lstrip("\ufeff")
    if work.returncode or "ERROR:" in log or "leaked at exit" in log:
        raise RuntimeError(log[-3000:])
    return log


def build(root, kit, engine, tool):
    gd = engine == "godot"
    folder = root / ("addons/gamecue_reader" if gd else "Runtime")
    folder.mkdir(parents=True)
    src = kit / ("Godot/addons/gamecue_reader" if gd else "CSharp/Runtime")
    for stem in SOURCES:
        name = ("".join("_" + c.lower() if c.isupper() else c for c in stem)[1:] + ".gd"
                if gd else stem + ".cs")
        source = HERE / "runtime" if stem == "GestureDirection" else src
        shutil.copyfile(source / name, folder / name)
    driver = "direction_checks.gd" if gd else "DirectionChecks.cs"
    shutil.copyfile(HERE / "tests" / driver, root / driver)
    if gd:
        (root / "project.godot").write_text('config_version=5\n[application]\nconfig/name="Direction"\n', "utf8")
        return [tool, "--headless", "--path", root, "--log-file", root / "engine.log",
                "--quit-after", "3", "--script", "res://" + driver, "--"]
    if engine == "unity_mono":
        data = (tool if tool.is_dir() else tool.parent) / "Data"
        net = data / "NetStandard"
        compiler = [data / "NetCoreRuntime/dotnet.exe", data / "DotNetSdkRoslyn/csc.dll",
                    "-nologo", "-noconfig", "-nostdlib", "-langversion:8.0", "-warnaserror+",
                    "-r:" + str(net / "ref/2.1.0/netstandard.dll")]
        compiler += ["-r:" + str(f) for f in sorted((net / "compat/2.1.0/shims/netfx").glob("*.dll"))]
        run(root, [*compiler, "-target:library", "-out:Story.dll", *sorted(folder.glob("*.cs"))])
        run(root, [*compiler, "-target:exe", "-out:Checks.exe", "-r:Story.dll", driver])
        return [data / "MonoBleedingEdge/bin/mono.exe", "Checks.exe"]
    (root / "NuGet.Config").write_text(
        "<configuration><packageSources><clear /></packageSources></configuration>", "utf8")
    project = """<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup>
<LangVersion>8.0</LangVersion><TargetFramework>{}</TargetFramework>
<ImplicitUsings>disable</ImplicitUsings><Nullable>disable</Nullable>
<TreatWarningsAsErrors>true</TreatWarningsAsErrors>
</PropertyGroup>{}</Project>"""
    (folder / "Story.csproj").write_text(project.format("netstandard2.1", ""), "utf8")
    (root / "Checks.csproj").write_text(project.format("net10.0",
        '<PropertyGroup><OutputType>Exe</OutputType></PropertyGroup>'
        '<ItemGroup><Compile Remove="Runtime/**/*.cs" />'
        '<ProjectReference Include="Runtime/Story.csproj" /></ItemGroup>'), "utf8")
    opts = ["-p:ImportDirectoryBuildProps=false", "-p:ImportDirectoryBuildTargets=false",
            "-p:UseSharedCompilation=false", "-p:NuGetAudit=false"]
    run(root, [tool, "restore", "Checks.csproj", "--configfile", "NuGet.Config", *opts])
    run(root, [tool, "build", "Checks.csproj", "--no-restore", "-c", "Release", *opts])
    return [tool, "bin/Release/net10.0/Checks.dll"]


@dataclass(frozen=True)
class Case:
    ids: tuple = ("z", "a", "B")
    traits: tuple = ("thoughtful",)
    context: tuple = ("room", "case", "explain", "firm")
    played: tuple = ()
    weeks: tuple | None = ("none", "z", "z", "B")
    repeat: bool = True
    scores: dict | None = None
    wire: str = '{"choice":1}'
    mode: str = "normal"
    expect: str = "visible"
    observation: str = ""

    def fields(self):
        memories = ["GCM1|world|slot|actor"]
        for i, name in enumerate(self.played):
            prior = self.context if self.mode!="different" else (*self.context[:2],"prior",self.context[3])
            memories.append("|".join(("played", str((len(self.played) - i) * 5000), *prior, name)))
        moment, trends = "", []
        if self.weeks is not None:
            moment = "/".join(self.context[-2:])
            trends = ["GCR1|world|slot|actor|" + ",".join(self.ids) + "|" + moment, "0"]
            if self.weeks:
                trends.append("1|" + "|".join(str(self.weeks.count(k)) for k in ("none", *self.ids)))
        scores = "-" if self.scores is None else ",".join(f"{k}:{n}" for k, n in self.scores.items())
        return [",".join(self.ids), moment, str(int(self.repeat)), ",".join(self.traits), *self.context,
                "~".join(memories), "~".join(trends), scores, self.wire, self.mode, self.observation]


def preference(tone):
    # Example host-side delivery feature. No scene, plot, beat, record ID or scoring key.
    accented = {"emphatic", "firm", "insistent", "urgent", "precise", "forceful", "commanding",
                "energetic", "excited", "stern", "assertive"}
    emphasis = 800 if tone in accented else 250
    return {key: 1000 - abs(emphasis - center)
            for key, center in (("index_raise", 800), ("small_nod", 250))}


def examples(kit):
    rows = {}
    for i, ids in enumerate(itertools.permutations(Case.ids)):
        for mode, scores in (("full", None), ("tie", {"a":100, "z":0, "B":100}), ("one", {"z":20})):
            rows[f"perm{i}-{mode}"] = Case(ids=ids, scores=scores, played=("a","B"), observation="clue")
    for mode, expected in (("deny","guarded"), ("other","interrupted"), ("plot","interrupted"),
                           ("revision","interrupted"), ("veto","interrupted"), ("pose","invalid"),
                           ("hidden","interrupted"), ("unseen","unseen"), ("late","late"), ("receipt_late","late"),
                           ("rollback","interrupted"), ("stopped","interrupted"),
                           ("cancel","interrupted"), ("wall","late"), ("clear","idle"),
                           ("corrupt","guarded")):
        rows[mode] = Case(mode=mode, expect=expected, wire="wait" if mode in ("wall","cancel") else Case.wire)
    for i, bad in enumerate(("", '{"choice":1,"choice":0}', '{"choice":2}', '{"choice":1.0}',
                             '{"choice":01}', '{"choice":1} ', '{"choice":-1}', "timeout", "<text>")):
        rows[f"invalid{i}"] = Case(scores={"B":100}, wire=bad, expect="invalid")
    for i, wrong in enumerate(({}, {"a":0}, {"a":-1}, {"a":1001}, {"x":100}, {"none":5})):
        rows[f"guard{i}"] = Case(scores=wrong,expect="guarded")
    rows["cooldown"] = Case(repeat=False, played=("B",), expect="guarded")
    rows["partial"] = Case(mode="different",repeat=False,played=("B",),scores={"B":900,"z":10})
    rows["blocked"] = Case(mode="different",repeat=False,played=("B",),scores={"B":900},expect="guarded")
    for mode in ("normal","witness"):
        rows[mode] = Case(wire='{"choice":0}', mode=mode, expect="still")
    full = tuple(chr(97+i)*32 for i in range(8))
    rows["max"] = Case(ids=full, weeks=full, played=full*2, context=full[:4],
                       traits=full, wire='{"choice":8}')
    for mode,scores in (("canonical",None),("preferred",{"index_raise":1000})):
        for name in ("empty","none","index_raise","small_nod"):
            rows[f"weekly-{mode}-{name}"]=Case(ids=("small_nod","index_raise"),
                weeks=() if name=="empty" else (name,)*24,scores=scores)
    # Published one-gesture recollection controls. Keep the two-gesture probes above as well.
    for beat,tone in (("explain","emphatic"), ("new_clue","excited")):
        for name,history in (("empty",()), ("none",("none",)*24), ("index_raise",("index_raise",)*24),
                             ("split",("index_raise","none")*12)):
            rows[f"weekly-{beat}-{name}"]=Case(ids=("index_raise",),traits=("expressive",),
                context=("shop","lost_property",beat,tone),weeks=history,scores={"index_raise":1000})
    # Strip reviewer-only fields before generating requests.
    for i, raw in enumerate(json.loads((kit/"beats.json").read_bytes())):
        ctx = tuple(raw[k] for k in ("scene","plot","beat","tone"))
        base = Case(ids=tuple(raw["choices"]), traits=tuple(raw["traits"]), context=ctx,
                    played=tuple(raw["played"]), weeks=None)
        for label, scores in (("canonical",None), ("preferred",preference(ctx[-1]))):
            for order in (0,1):
                ids = base.ids[::-1] if order else base.ids
                rows[f"public-{i}-{label}-{order}"] = replace(base, ids=ids, scores=scores)
    return rows


def verify(rows, lines, engine):
    require(len(lines) == len(rows)+1 and sha256(lines[0].encode()).hexdigest()==PROMPT_SHA,"instructions")
    prompts = {}
    for (key, case), line in zip(rows.items(), lines[1:]):
        state, gesture, raw, text, memory, trends = line.split("\t")
        # Godot's existing provider treats the literal "timeout" as transport failure.
        wanted = "late" if case.wire == "timeout" and engine == "godot" else case.expect
        require(state == wanted, f"{key}: expected {wanted}, got {state}")
        old, history = case.fields()[8:10]
        if text:
            expected = json.loads(raw)
            offered = sorted(expected["choices"])
            if case.scores is not None:
                offered = [max(offered, key=lambda name:case.scores.get(name,0))]
            expected["choices"] = offered
            expected["habits"].sort(key=lambda h:(h["id"]=="none",h["id"]))
            if case.weeks:
                expected[WEEKS] = {name:case.weeks.count(name)*7 for name in ("none", *offered)}
            require(text==json.dumps(expected,separators=(",",":")),key+" prompt")
            require(len(text.encode("ascii"))<=4096 and "world" not in text and "slot" not in text,key+" privacy")
            prompts[key] = raw,text
        else:
            require(state=="guarded" and not raw,key+" unexpectedly missing prompt")
        decision = ""
        if state=="visible":
            decision = offered[json.loads(case.wire)["choice"]-1]
            require(gesture==decision and memory.endswith("|"+decision),key+" gesture")
        if state=="still":
            require(not gesture and "~none|" in memory,key+" still")
            if case.mode=="witness":
                decision = "none"
        if state not in ("still","visible"):
            require(memory==old,key+" invalid memory")
        if history:
            header, _, *past = history.split("~")
            weekly = trends.split("~")
            require(weekly[0]==header,key+" save order")
            if case.mode=="clear":
                past=[]
            if decision:
                past.insert(0,"0|"+"|".join(str(int(k==decision)) for k in ("none",*case.ids)))
            require(weekly[2:]==past,key+" receipt")
        else:
            require(trends=="",key+" disabled trends")
    for name in ("full","tie","one"):
        require(len({prompts[f"perm{i}-{name}"][1] for i in range(6)})==1, "permutation drift")
    for key, pair in prompts.items():
        if key.startswith("public-") and key.endswith("-0"):
            require(pair[1]==prompts[key[:-1]+"1"][1],key+" order changed")
    return prompts


def probe(kit, worker, system, prompts):
    # launch() verifies manifest, native executable and every asset. No socket adapter is used.
    harness = runpy.run_path(str(HERE.parent/"round2/swap_check.py"))
    measured = {}
    job = 0
    with harness["launch"](worker) as ask:
        for label in ("original","canonical","preferred"):
            measured[label] = []
            for i in range(sum(k.startswith("public-") for k in prompts)//4):
                pair=[]
                for order in (0,1):
                    mode = "preferred" if label=="preferred" else "canonical"
                    text = prompts[f"public-{i}-{mode}-{order}"][int(label!="original")]
                    ids = ["still",*json.loads(text)["choices"]]
                    job += 1
                    started = time.perf_counter_ns()
                    answer = ask(job,system,text)
                    elapsed = (time.perf_counter_ns()-started)/1e6
                    pair.append(dict(decision=ids[json.loads(answer)["choice"]],ms=round(elapsed,2)))
                measured[label].append(pair)
        weekly = {}
        for key, (raw,text) in prompts.items():
            if key.startswith("weekly-"):
                ids = ["still",*json.loads(text)["choices"]]
                job += 1
                weekly[key] = ids[json.loads(ask(job,system,text))["choice"]]
                require(raw==prompts[key.rsplit("-",1)[0]+"-empty"][0],key+" mismatched recent context")
    # Review labels are consulted only after the worker has terminated.
    rubric=json.loads((kit/"beats.json").read_bytes())
    result = {"workerSha256":harness["PIN"],"manifestSha256":harness["WORKER_MANIFEST"],
              "model":harness["MODEL"],"calls":job,"cases":len(rubric),"weekly":weekly}
    for label, pairs in measured.items():
        totals=[sum(pair[j]["decision"] in row["accept"] for row,pair in zip(rubric,pairs)) for j in (0,1)]
        changes=[row["id"] for row,pair in zip(rubric,pairs) if pair[0]["decision"]!=pair[1]["decision"]]
        median=statistics.median(item["ms"] for pair in pairs for item in pair)
        result[label]=dict(matches=totals,changes=changes,medianMs=round(median,2),pairs=pairs)
        print(label,totals,"changes",changes,"median ms",round(median,2))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("kit","scratch","dotnet","engine","editor","worker","out"):
        parser.add_argument("--"+name,type=Path,required=name in ("kit","scratch"))
    args=parser.parse_args()
    if not (args.dotnet or args.engine or args.editor):
        parser.error("supply at least one of --dotnet, --engine or --editor")
    if args.out and args.out.exists():
        parser.error("use a fresh --out file")
    kit=args.kit.resolve(strict=True)
    args.scratch.mkdir(parents=True,exist_ok=True)
    rows=examples(kit)
    report={"casesPerHost":len(rows),"versions":{},"traceSha256":{},"providerTimeoutStatus":{}}
    report["sourceSha256"]={f.name:sha256(f.read_bytes()).hexdigest()
                            for f in [HERE/"check.py",*sorted((HERE/"runtime").glob("*.*")),
                                      *sorted((HERE/"tests").glob("*.*")),kit/"beats.json"]}
    traces=[]
    for label,tool in (("godot",args.engine),("dotnet",args.dotnet),("unity_mono",args.editor)):
        if not tool:
            continue
        with tempfile.TemporaryDirectory(dir=args.scratch,prefix="direction-") as directory:
            root=Path(directory).resolve()
            command=build(root,kit,label,tool.resolve(strict=True))
            data,output=root/"cases.tsv",root/"trace.tsv"
            data.write_text("".join("\t".join(c.fields())+"\n" for c in rows.values()),"ascii",newline="\n")
            log=run(root,[*command,data,output])
            require(log.splitlines().count("DIRECTION_OK")==1,log[-1500:])
            lines=output.read_text("ascii").splitlines()
            prompts=verify(rows,lines,label)
            digest=sha256("\n".join(lines).encode("ascii")).hexdigest()
            report["traceSha256"][label]=digest
            idx=1+next(i for i,row in enumerate(rows.values()) if row.wire=="timeout")
            status,rest=lines[idx].split("\t",1)
            report["providerTimeoutStatus"][label]=status
            traces.append(lines[:idx]+[rest]+lines[idx+1:])
            if label=="godot":
                version=next(s.split()[2] for s in log.splitlines() if s.startswith("Godot Engine "))
            else:
                version=run(root,[command[0],"--version"]).strip().splitlines()[0]
            report["versions"][label]=version
            print(label,version,len(rows),"checks",digest,flush=True)
    require(all(t==traces[0] for t in traces),"different engine traces beyond provider timeout status")
    if args.worker:
        report["cpu"]=probe(kit,args.worker.resolve(strict=True),lines[0],prompts)
    if args.out:
        with args.out.open("x",encoding="utf8",newline="\n") as f:
            json.dump(report,f,indent=2)
            f.write("\n")


if __name__=="__main__":
    main()
