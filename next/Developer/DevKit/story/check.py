"""Replay identical lifecycle and hostile-input tests across Godot, Unity Mono and .NET."""
import argparse
from base64 import b64decode, b64encode
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
FRAME = ("classroom", "proof_ready", "explain_key_point", "firm")
IDS = ("index_raise", "small_nod")
HEADER = "GCM1|world7|slot3|teacher"
YES, NO = '{"choice":1}', '{"choice":0}'


def encode(text):
    return b64encode(("." + text).encode()).decode()


def compact(value):
    return json.dumps(value, separators=(",", ":"))


def history(rows, time, catalog=IDS):
    # Input rows are oldest first, just like the independent save fixture.
    recent = [dict(kind=k, id=i, scene=f[0], plot=f[1], beat=f[2], tone=f[3], age_s=(time-t)//1000)
              for t, k, i, f in reversed(rows[-6:])]
    habits = []
    for ident in (*catalog, "none"):
        votes = [3600000000 // (3600000 + time - t)
                 for t, k, i, _ in rows if k != "observed" and i == ident]
        habits.append(dict(id=ident, count=len(votes), weight=sum(votes)))
    return dict(recent=recent, habits=habits)


def prompt(frame, traits, choices, memory):
    return compact(dict(v=1, traits=traits, choices=choices, **memory,
                        scene=frame[0], plot=frame[1], beat=frame[2], tone=frame[3]))


def save(rows, time, header=HEADER):
    return header + "".join("\n" + "|".join((k, str(time-t), *f, i)) for t, k, i, f in rows)


def scenarios():
    checks = []

    def call(name, *args, who="A", want=1):
        checks.append(("\t".join(map(str, (name, who, *args))), None if want is None else str(want)))

    def new(*, who="A", actor="teacher", ids=IDS, repeat=0, traits=(), want=1):
        call("new", "world7", "slot3", actor, ",".join(ids), repeat, ",".join(traits), who=who, want=want)

    def frame(t, f=FRAME, speaking=1, paused=0, prep=0, **kw):
        call("update", t, *f, speaking, paused, prep, **kw)

    def ask(t, ttl=3500, ticket="T", **kw):
        call("request", ticket, t, ttl, **kw)

    def reply(t, wire=YES, allow=1, ticket="T", want="", **kw):
        call("resolve", ticket, t, encode(wire), allow, want=want, **kw)

    # Preview during preparation, confirm visibility, change scene, deliberately abstain, reload.
    traits = ("emphasizes_with_index",)
    new(traits=traits)
    call("instructions", want=None)
    ask(0, want=0)
    call("observe", 0, "pupil_confused", want=0)
    frame(100, speaking=0, prep=1)
    call("observe", 100, "pupil_confused")
    call("observe", 100, "private words", want=0)
    ask(1100)
    call("generation", "T")
    call("expires", "T", want=4600)
    rows = [(100, "observed", "pupil_confused", FRAME)]
    call("prompt", "T", want=prompt(FRAME, traits, IDS, history(rows, 1100)))
    call("mutate", "T", want="")
    frame(3000)
    call("pending", "T", 3000)
    ask(3000, ticket="busy", want=0)
    reply(3100, ' \t{ \n"choice"\r:1 } ', want=IDS[0])
    reply(3100, NO)
    call("export", want=save(rows, 3100))
    call("report", "T", 3110, 1)
    call("report", "T", 3110, 1, want=0)
    rows.append((3110, "played", IDS[0], FRAME))
    next_frame = ("study", "proof_seen", "greet", "warm")
    frame(3310, next_frame)
    ask(4909, want=0)
    ask(4910)
    call("prompt", "T", want=prompt(next_frame, traits, [IDS[1]], history(rows, 4910)))
    reply(4910, NO)
    call("report", "T", 4910, 1, want=0)
    rows.append((4910, "none", "none", next_frame))
    saved = save(rows, 4910)
    call("export", want=saved)
    ask(6710, want=0)
    call("import", 0, encode(saved))
    call("export", want=saved)
    ask(0, want=0)
    frame(0)
    ask(0, want=0)
    ask(18000)
    frame(3600000)
    call("summary", want=compact(history(rows, 3604910)))
    frame(604800000)
    call("export", want=HEADER)

    # Veto, early stop, missing receipt, opt-in repeats and visibility after the reply deadline.
    new(repeat=1)
    frame(0)
    ask(0, 0, want=0)
    ask(0, 15001, want=0)
    ask(0, 1)
    reply(1)
    ask(499, want=0)
    ask(500)
    reply(500, NO, 0)
    reply(500)
    ask(1000)
    reply(1000, want=IDS[0])
    call("report", "T", 1000, 0)
    call("report", "T", 1000, 1, want=0)
    ask(1500)
    reply(1500, want=IDS[0])
    ask(3100, ticket="busy", want=0)
    call("report", "T", 3500, 1, want=0)
    call("export", want=HEADER)
    ask(3500, 1)
    reply(3500, want=IDS[0])
    call("report", "T", 3510, 1)
    ask(5309, want=0)
    ask(5310)
    reply(5310, want=IDS[0])
    call("interrupt", want="")
    call("report", "T", 5310, 1, want=0)
    ask(8000, want=0)
    frame(8000, speaking=0, prep=1)
    ask(8000)
    reply(8000)
    frame(8000)
    call("pending", "T", 8000, want=0)
    frame(9000, speaking=0)
    call("observe", 9000, "pupil_listens")
    ask(9000, want=0)

    # A foreign or retired handle cannot advance or roll back a live actor's clock.
    new()
    new(who="B", actor="pupil")
    frame(10)
    frame(10, who="B")
    ask(10)
    ask(10, ticket="other", who="B")
    for key in ("T", "other"):
        call("generation", key)
    call("pending", "other", 0, want=0)
    reply(0, ticket="other")
    call("pending", "T", 20)
    reply(20, ticket="other", who="B", want=IDS[0])
    call("report", "T", 0, 1, who="B", want=0)
    call("report", "other", 21, 1, who="B")
    call("import", 0, encode(HEADER.replace("teacher", "pupil")), want=0)
    frame(50, want=0)
    call("clear", 0)
    frame(0)
    ask(0, ticket="fresh")
    call("pending", "T", 50000, want=0)
    call("pending", "fresh", 0)
    call("pending", "fresh", -1, want=0)
    call("pending", "fresh", 1, want=0)
    frame(50, want=0)
    call("clear", 0)

    # Invalidate during inference and again between resolution and a playback receipt.
    for phase in (0, 1):
        for change in range(12):
            new()
            frame(10)
            ask(10)
            if phase:
                reply(10, want=IDS[0])
            if change < 4:
                f = list(FRAME)
                f[change] = "changed"
                frame(11, f)
            elif change == 4:
                frame(11, speaking=0)
            elif change == 5:
                frame(11, paused=1)
            elif change == 6:
                call("observe", 11, "new_information")
            elif change == 7:
                call("interrupt", want="")
            elif change == 8:
                call("import", 0, encode(HEADER))
            elif change == 9:
                call("import", 0, encode("GCM0"), want=0)
            elif change == 10:
                frame(9, want=0)
            else:
                frame(11, (*FRAME[:3], "raw text"), want=0)
            call("pending", "T", 20, want=0)
            reply(20)
            # A marker can supersede unanswered advice, but cannot undo an actual gesture.
            call("report", "T", 20, 1, want=int(phase == 1 and change == 6))

    new()
    frame(0)
    malformed = ["", "1", "[]", "{}", '{"choice":3}', '{"choice":9}', '{"choice":01}', '{"choice":1.0}',
                 '{"choice":-0}', '{"choice":1e0}', '{"choice":true}', '{"choice":"1"}',
                 '{"choice":1,"choice":0}', '{"choice":1,"pose":{}}', '{"action":"move"}',
                 '{"Choice":1}', '{"cho\\u0069ce":1}', '{"cho ice":1}', '{"choice":1,}', YES + NO,
                 "json " + YES, YES + "!", " " * 64 + YES, '{"choice":١}', '{"choice":１}']
    malformed.extend(YES[:i] + "x" + YES[i:] for i in range(len(YES)+1))
    for i, bad in enumerate(malformed):
        now = i * 500
        ask(now)
        reply(now, bad)
        call("pending", "T", now, want=0)
        reply(now)
        call("export", want=HEADER)

    line = "\nobserved|10|s|p|b|t|hello"
    invalid = ["", "GCM2|world7|slot3|teacher", "GCM1|other|slot3|teacher", "GCM1|world7|slot4|teacher"]
    invalid.extend(HEADER + x for x in [
        "\n", line*17, "\nplayed|5|s|p|b|t|small_nod"*17, line + line.replace("10", "11"),
        line.replace("10", "-1"), line.replace("10", "010"), line.replace("10", "604800000"),
        line.replace("hello", "x y"), line + "|", line.replace("observed", "none"),
        line.replace("observed", "played"), line.replace("observed", "invented"), "x"*8193])
    for bad in invalid:
        call("clear", 0)
        frame(0)
        call("observe", 0, "keep")
        ask(0)
        call("import", 0, encode(bad), want=0)
        call("pending", "T", 1, want=0)
        call("export", want=save([(0, "observed", "keep", FRAME)], 0))
        frame(1, want=0)

    for ids in ([], ["none"], ["a", "a"], ["raw words"], ["a"*33], list("abcdefghi")):
        new(ids=ids, want=0)
    new(actor="", want=0)
    new(traits=["quoted\"string"], want=0)
    new(ids=[IDS[0]])
    frame(0)
    ask(0)
    reply(0, want=IDS[0])
    call("report", "T", 0, 1)
    for i in range(40):
        call("observe", i, "event_" + str(i))
    frame(2000, next_frame)
    ask(17999, want=0)
    ask(18000)

    # The largest catalog, long markers and enough observations and decisions to force eviction.
    stem = "a" * 30
    ids = [stem + "x" + str(i) for i in range(8)]
    new(ids=ids, repeat=1, traits=ids)
    rows = []
    for i in range(24):
        now = i * 2000
        tag = stem + f"{i:02}"
        f = (tag,) * 4
        frame(now, f)
        call("observe", now, tag)
        rows = (rows + [(now, "observed", tag, f)])[-32:]
        ask(now, 15000)
        call("prompt", "T", want=prompt(f, ids, ids, history(rows, now, ids)))
        choice = i % 9
        ident = ids[choice-1] if choice else ""
        reply(now, compact({"choice": choice}), want=ident)
        call("report", "T", now, 1, want=int(bool(choice)))
        rows = (rows + [(now, "played" if choice else "none", ident or "none", f)])[-32:]
    saved = save(rows, now)
    call("export", want=saved)
    call("import", 0, encode(saved))
    call("export", want=saved)
    call("summary", want=compact(history(rows, now, ids)))
    return checks


def run(command, root):
    env = dict(os.environ, TEMP=str(root), TMP=str(root), APPDATA=str(root),
               DOTNET_CLI_HOME=str(root), DOTNET_CLI_TELEMETRY_OPTOUT="1",
               DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1", DOTNET_GENERATE_ASPNET_CERTIFICATE="false",
               DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", NUGET_PACKAGES=str(root/"packages"))
    result = subprocess.run(command, cwd=root, env=env, timeout=120,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log = result.stdout.decode("utf8", "replace").lstrip("\ufeff")
    if result.returncode or "ERROR:" in log or "leaked at exit" in log:
        raise RuntimeError(log[-3000:])
    return log


def compile_cs(host, tool, root, source):
    (root/"Runtime").mkdir()
    shutil.copyfile(source, root/"Runtime"/source.name)
    shutil.copyfile(HERE/"tests/StoryChecks.cs", root/"StoryChecks.cs")
    if host == "unity_mono":
        data = (tool if tool.is_dir() else tool.parent)/"Data"
        net = data/"NetStandard"
        compiler = [data/"NetCoreRuntime/dotnet.exe", data/"DotNetSdkRoslyn/csc.dll",
                    "-nologo", "-noconfig", "-nostdlib", "-langversion:8.0", "-warnaserror+",
                    "-r:"+str(net/"ref/2.1.0/netstandard.dll")]
        compiler += ["-r:"+str(f) for f in sorted((net/"compat/2.1.0/shims/netfx").glob("*.dll"))]
        run([*compiler, "-target:library", "-out:Story.dll", "Runtime/StoryAdvisor.cs"], root)
        run([*compiler, "-target:exe", "-out:Checks.exe", "-r:Story.dll", "StoryChecks.cs"], root)
        return [data/"MonoBleedingEdge/bin/mono.exe", "Checks.exe"]
    (root/"NuGet.Config").write_text(
        "<configuration><packageSources><clear /></packageSources></configuration>", "utf8")
    project = """<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup>
<LangVersion>8.0</LangVersion><TargetFramework>{}</TargetFramework>
<ImplicitUsings>disable</ImplicitUsings><Nullable>disable</Nullable>
<TreatWarningsAsErrors>true</TreatWarningsAsErrors>
</PropertyGroup>{}</Project>"""
    (root/"Runtime/Story.csproj").write_text(project.format("netstandard2.1", ""), "utf8")
    (root/"Checks.csproj").write_text(project.format("net10.0",
        '<PropertyGroup><OutputType>Exe</OutputType></PropertyGroup>'
        '<ItemGroup><Compile Remove="Runtime/**/*.cs" />'
        '<ProjectReference Include="Runtime/Story.csproj" /></ItemGroup>'), "utf8")
    opts = ["-p:ImportDirectoryBuildProps=false", "-p:ImportDirectoryBuildTargets=false",
            "-p:UseSharedCompilation=false", "-p:NuGetAudit=false"]
    run([tool, "restore", "Checks.csproj", "--configfile", "NuGet.Config", *opts], root)
    run([tool, "build", "Checks.csproj", "--no-restore", "-c", "Release", *opts], root)
    return [tool, "bin/Release/net10.0/Checks.dll"]


def verify(host, tool, scratch, source, checks):
    with TemporaryDirectory(dir=scratch, prefix="gamecue-story-") as tmp:
        root = Path(tmp).resolve()
        if host == "godot":
            (root/"addons/gamecue_reader").mkdir(parents=True)
            shutil.copyfile(source, root/"addons/gamecue_reader"/source.name)
            shutil.copyfile(HERE/"tests/story_checks.gd", root/"story_checks.gd")
            (root/"project.godot").write_text('config_version=5\n[application]\nconfig/name="Story"\n', "utf8")
            command = [tool, "--headless", "--path", root, "--log-file", root/"engine.log",
                       "--quit-after", "3", "--script", "res://story_checks.gd", "--"]
        else:
            command = compile_cs(host, tool, root, source)
        calls, results = root/"calls.tsv", root/"results.txt"
        calls.write_text("".join(row+"\n" for row, _ in checks), "utf8", newline="\n")
        log = run([*command, calls, results], root)
        lines = results.read_text("utf8").splitlines()
        marker = f"STORY_OK {len(checks)}"
        if len(lines) != len(checks) or log.splitlines().count(marker) != 1:
            raise RuntimeError("Incomplete run\n" + log[-1200:])
        for i, (line, (call, expected)) in enumerate(zip(lines, checks), 1):
            data = b64decode(line, validate=True).decode()
            if not data.startswith(".") or (expected is not None and data != "." + expected):
                raise ValueError(f"{host} row {i} {call[:90]} expected {str(expected)[:300]} got {data[1:301]}")
            if call.startswith("prompt\t") and len(data[1:].encode()) > 4096:
                raise ValueError("Prompt exceeded 4096 bytes")
            if call.startswith("export\t") and len(data[1:].encode()) > 8192:
                raise ValueError("Save exceeded 8192 bytes")
        digest = sha256("\n".join(lines).encode()).hexdigest()
        print(host, marker, digest)
        return digest


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("engine", "editor", "dotnet", "scratch", "kit", "out"):
        p.add_argument("--"+name, type=Path)
    args = p.parse_args()
    if not (args.engine or args.editor or args.dotnet):
        p.error("supply at least one of --engine, --editor or --dotnet")
    if args.out and args.out.exists():
        p.error("choose an unused output")
    if args.scratch:
        args.scratch.mkdir(exist_ok=True, parents=True)
    checks = scenarios()
    kit = args.kit or HERE.parent
    local = not args.kit and (HERE/"runtime").is_dir()
    cs = (HERE/"runtime" if local else kit/"CSharp/Runtime")/"StoryAdvisor.cs"
    gd = (HERE/"runtime" if local else kit/"Godot/addons/gamecue_reader")/"story_advisor.gd"
    hosts = {}
    for label, tool, source in (("godot", args.engine, gd), ("unity_mono", args.editor, cs),
                                ("dotnet", args.dotnet, cs)):
        if tool:
            hosts[label] = verify(label, tool.resolve(strict=True), args.scratch, source, checks)
    if len(set(hosts.values())) != 1:
        raise RuntimeError("Cross-host trace mismatch")
    if args.out:
        with args.out.open("x", encoding="utf8", newline="\n") as f:
            json.dump({"calls":len(checks), "sha256":hosts}, f, indent=2)
            f.write("\n")


if __name__ == "__main__":
    main()
