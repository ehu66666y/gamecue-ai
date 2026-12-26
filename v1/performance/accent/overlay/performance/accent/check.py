"""Check both Accent projections offline. Windows uses a local protocol fixture, no model."""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
WEEKS = "weeks_same_beat_tone_weight"


def vectors():
    # Independent, synthetic wire cases. These are transport tests, not decisions or labels.
    def habit(name, count=0, weight=0):
        return dict(id=name, count=count, weight=weight)

    def episode(kind, name, age):
        return dict(kind=kind, id=name, age_s=age, scene="s", plot="p", beat="b", tone="t")

    def encode(row):
        return json.dumps(row, ensure_ascii=True, separators=(",", ":"))

    p = dict(v=1, scene="roof", plot="wind_rises", beat="look_up", tone="Quiet-2.0",
             choices=["palm_out"], traits=[], recent=[], habits=[habit("none"), habit("palm_out")])
    plain = "Gesture: palm out. Scene: roof. wind rises. Speaking: look up. Tone: Quiet-2.0."
    a = dict(p, traits=["__fast__talker", "patient"], recent=[
        episode("observed", "silver__bell", 8), episode("played", "hand_wave", 28),
        episode("observed", "blue_flag", 32), episode("none", "none", 53)],
        habits=[habit("hand_wave", 7, 520), habit("none", 2, 1200), habit("palm_out", 1, 17)],
        **{WEEKS: {"none": 42, "palm_out": 11}})
    long = "k" * 31
    ids = [long + str(i) for i in range(8)]
    m = dict(p, scene=ids[0], plot=ids[1], beat=ids[2], tone=ids[3], traits=ids, choices=[ids[-1]],
             recent=[dict(episode("played", name, 604800), scene=ids[0], plot=ids[1],
                          beat=ids[2], tone=ids[3]) for name in ids[:6]],
             habits=[habit(name, 16, 16000) for name in ["none"] + ids],
             **{WEEKS: {"none": 9180, ids[-1]: 9180}})
    maximum = ("Actor: " + ", ".join(ids) + ". Recent: " +
               ", ".join("played " + i + " 604800s ago" for i in ids[:6]) +
               f". Repeated {ids[-1]} 16 times. Habit: 9180. Gesture: {ids[-1]}. "
               f"Scene: {ids[0]}. {ids[1]}. Speaking: {ids[2]}. Tone: {ids[3]}.")
    many = dict(p, choices=["palm_out", "wave"], habits=p["habits"] + [habit("wave")])
    rows = []

    def case(data, expected="-", count=1, instructions="story", action="vote"):
        prompt = encode(data) if isinstance(data, dict) else data
        if not 0 < len(prompt) <= 4096 or not prompt.isascii():
            raise ValueError("Bad test vector")
        rows.append("\t".join((str(count), instructions, prompt, expected, action)))

    case(p, plain)
    case(a, "Actor: fast talker, patient. Recent: played hand wave 28s ago, none none 53s ago. "
         "Repeated palm out 1 times. Habit: 11. Gesture: palm out. Scene: roof. wind rises. "
         "silver bell, blue flag. Speaking: look up. Tone: Quiet-2.0.")
    case(dict(p, **{WEEKS: {"none": 5, "palm_out": 0}}), plain)
    case(encode(m).ljust(4096), maximum)
    case(many, count=2)
    case(many, count=2, instructions="custom")
    case(dict(p, choices=ids, habits=m["habits"]), count=8)
    case(many)  # Misreported count.
    case(p, instructions="custom")
    case(dict(p, choices=[]))
    case(dict(p, choices=["none"]))
    case(dict(p, tone="t" * 33))
    case(dict(p, traits=["same", "same"]))
    case(dict(p, habits=[habit("none")]))
    case(dict(p, habits=[habit("none"), habit("palm_out", 17)]))
    case(dict(p, recent=[episode("played", "x", 604801)]))
    case(dict(p, **{WEEKS: {"none": 1, "palm_out": 9181}}))
    case(dict(p, message="extra"))
    case('{"v":1,' + encode(p)[1:])
    case(encode(p).replace("look_up", r"look\u005fup"))
    case("{")
    case("{}")
    case(p, plain, action="cancel")
    case(p, plain, action="timeout")
    case(p, plain)  # Recovery after rejection, cancellation and timeout.
    return "\n".join(rows) + "\n"


def context_vectors():
    """Explicit expected text shared by the parser, the .NET pipe and the Godot pipe."""
    rows = []
    style = {"": "", "+": " This moment calls for a clear, emphatic delivery.",
             "-": " The speaker needs quiet restraint here, without emphasis."}

    def seen(name, age=0, scene="roof", plot="pause"):
        return dict(kind="observed", id=name, age_s=age, scene=scene, plot=plot, beat="watch", tone="plain")

    def line(expected, tone="calm", plot="pause", recent=(), present="", action="vote", corrupt=False):
        data = dict(v=1, scene="roof", plot=plot, beat="look_up", tone=tone, choices=["palm_out"],
                    traits=[], recent=list(recent), habits=[dict(id=s, count=0, weight=0) for s in ("none","palm_out")])
        if corrupt:
            data["scope"] = "extra"
        text = json.dumps(data, ensure_ascii=True, separators=(",", ":"))
        prefix = "Gesture: palm out. Scene: roof. " + plot + ". "
        sample = prefix + (present + ". " if present else "") + "Speaking: look up. Tone: " + tone + "."
        rows.append("\t".join(("1", "story", text, "-" if corrupt else sample + style[expected], action)))

    line("-")
    line("+", plot="deal")
    line("-", tone="subdued", plot="deal")
    line("+", tone="bright", plot="funeral")
    line("-", tone="plain", plot="funeral")
    line("", tone="plain")
    line("", tone="unlisted")
    line("+", recent=[seen("alert", 5)], present="alert")
    line("-", recent=[seen("alert", 6)])
    line("-", recent=[seen("alert", scene="cave")])
    line("-", recent=[seen("alert", plot="deal")])
    line("-", tone="bold", recent=[seen("grief")], present="grief")
    line("-", tone="bold", recent=[seen("grief"), seen("alert")], present="grief, alert")
    line("-", tone="bold", recent=[seen("alert"), seen("grief")], present="alert, grief")
    line("-", plot="deal", recent=[seen("grief", plot="deal")], present="grief")
    line("+", recent=[seen("grief", 2), seen("alert", 1)], present="alert")
    line("+", recent=[seen("alert", 1), seen("grief", 2)], present="alert")
    line("-", recent=[seen("alert", 2), seen("wind", 1)], present="wind")
    line("-", recent=[seen("alert", 2), seen("fog", 1)], present="fog")
    line("+", recent=[seen("alert", 1), seen("alert", 1)], present="alert")
    line("+", recent=[seen("grief", 2), seen("alert", 2), seen("alert", 1)], present="alert")
    line("", corrupt=True)
    line("+", plot="deal", action="cancel")
    line("+", plot="deal", action="timeout")
    line("-")
    return "\n".join(rows) + "\n"


def change_vectors():
    """The older event is intentionally absent from the projected text."""
    rows = []
    style = {"": "", "+": " This moment calls for a clear, emphatic delivery.",
             "-": " The speaker needs quiet restraint here, without emphasis."}

    def seen(name, age=0, scene="roof", plot="before", tone="plain", beat="watch"):
        return dict(kind="observed", id=name, age_s=age, scene=scene, plot=plot, beat=beat, tone=tone)

    def line(want, *recent, tone="plain", plot="before", visible="dust"):
        data = dict(v=1, scene="roof", plot=plot, beat="watch", tone=tone, choices=["palm_out"],
                    traits=[], recent=list(recent), habits=[dict(id=s, count=0, weight=0) for s in ("none","palm_out")])
        payload = json.dumps(data, ensure_ascii=True, separators=(",", ":"))
        shown = ("Gesture: palm out. Scene: roof. " + plot + ". " + (visible + ". " if visible else "") +
                 "Speaking: watch. Tone: " + tone + "." + style[want])
        rows.append("\t".join(("1", "story", payload, shown, "vote")))

    latest, prior = seen("dust"), seen("ash", 2)
    line("", visible="")
    line("", latest)
    line("+", latest, prior)
    line("-", latest, seen("fire", 2))
    line("", latest, seen("fade", 2))                 # 29 is below the 30-unit floor
    line("+", latest, seen("ash", 60))                # inclusive horizon
    line("", latest, seen("ash", 61))
    line("", latest, seen("ash", 2, scene="pier"))
    line("", latest, seen("ash", 2, beat="toast"))
    line("", latest, seen("stranger", 1), prior)      # missing newest key shadows an older match
    line("", latest, seen("dust", 1), prior)
    line("", latest, seen("ash", 1, beat="toast"), prior)
    line("", latest, seen("ash", 1, scene="bay"), prior)
    line("", latest, prior, seen("fire", 2))          # same-second historical tie
    line("", latest, latest, prior)                   # same-second current tie
    line("", latest, prior, seen("ash", 1))           # unordered
    line("", latest, prior, seen("ash", 3), seen("ash", 1))
    line("+", latest, prior, seen("fire", 3))        # never include the third observation
    line("", seen("dust", 1), prior)
    line("", seen("dust", tone="cool"), prior)       # event belongs to another delivery
    line("", seen("dust", beat="toast"), prior)
    line("", seen("dust", plot="after"), prior, visible="")
    line("", seen("dust", scene="pier"), prior, visible="")
    line("", latest, seen("ash", 2, tone="missing"))
    line("", latest, seen("ash", 2, plot="missing"))
    line("+", latest, seen("dust", 2, plot="after"))
    line("-", latest, seen("dust", 2, plot="call"))
    line("+", latest, seen("dust", 2, tone="dull"))
    line("-", latest, seen("dust", 2, tone="bold"))
    line("", latest, seen("ash", 2, tone="bold"))    # voice and witness pull apart
    line("+", latest, seen("ash", 2, plot="after", tone="dull"))
    line("-", seen("dust", tone="cool"), seen("ash", 1, tone="bold"), tone="cool")
    line("+", seen("dust", tone="cool"), seen("ash", 1, tone="cool"), tone="cool")
    line("-", seen("dust", tone="cool"), seen("dust", 1, tone="dull"), tone="cool")
    line("+", seen("alert"), seen("peak", 1), visible="alert")
    line("-", seen("alert", plot="loss"), seen("ash", 1, plot="loss"), visible="alert", plot="loss")
    return "\n".join(rows) + "\n"


def run(root, *args):
    env = dict(os.environ, TMP=str(root), TEMP=str(root), TMPDIR=str(root), HOME=str(root),
               USERPROFILE=str(root), APPDATA=str(root), LOCALAPPDATA=str(root),
               XDG_DATA_HOME=str(root), XDG_CACHE_HOME=str(root), XDG_CONFIG_HOME=str(root),
               NUGET_PACKAGES=str(root / "packages"), DOTNET_CLI_HOME=str(root),
               DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1",
               DOTNET_GENERATE_ASPNET_CERTIFICATE="false", DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false")
    result = subprocess.run(args, cwd=root, env=env, stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=80,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    log = result.stdout.decode("utf-8-sig", "replace")
    if result.returncode or "ERROR:" in log or "leaked at exit" in log:
        raise RuntimeError(log[-3200:])
    return log


def compile_project(root, sdk):
    (root / "NuGet.Config").write_text("<configuration><packageSources><clear/></packageSources></configuration>")
    (root / "StoryWorker.csproj").write_text("""<Project Sdk="Microsoft.NET.Sdk">
<PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net10.0</TargetFramework>
<LangVersion>8.0</LangVersion><ImplicitUsings>disable</ImplicitUsings><Nullable>disable</Nullable>
<TreatWarningsAsErrors>true</TreatWarningsAsErrors></PropertyGroup></Project>""")
    opts = ["-p:ImportDirectoryBuildProps=false", "-p:ImportDirectoryBuildTargets=false",
            "-p:UseSharedCompilation=false", "-p:NuGetAudit=false"]
    run(root, sdk, "restore", "StoryWorker.csproj", "--configfile", "NuGet.Config", *opts)
    run(root, sdk, "build", "StoryWorker.csproj", "-c", "Release", "--no-restore", *opts)
    return root / "bin/Release/net10.0"


def dotnet(root, sdk, dev):
    runtime = dev / "DevKit/CSharp/Runtime"
    for script in ("LocalStoryWire.cs", "StoryWorker.cs", "StoryAdvisor.cs"):
        shutil.copyfile(runtime / script, root / script)
    shutil.copyfile(HERE / "AccentChecks.cs", root / "AccentChecks.cs")
    output = compile_project(root, sdk)
    if os.name == "nt":
        for mode in ("accent", "standard", "directed", "context", "change"):
            shutil.copytree(output, root / mode)
            shutil.copyfile(root / (mode + ".tsv" if mode in ("context", "change") else "vectors.tsv"), root / mode / "vectors.tsv")
    return run(root, sdk, output / "StoryWorker.dll")


def godot(root, exe, dev):
    runtime = dev / "DevKit/Godot/addons/gamecue_reader"
    for script in ("story_worker.gd", "local_story_wire.gd", "story_advisor.gd"):
        shutil.copyfile(runtime / script, root / script)
    shutil.copyfile(HERE / "accent_checks.gd", root / "accent_checks.gd")
    (root / "project.godot").write_text('config_version=5\n[application]\nconfig/name="Accent"\n')
    return run(root, exe, "--headless", "--path", root, "--log-file", root / "checks.log",
               "--script", "res://accent_checks.gd")


def cue_checks(root, tool, dev, gd):
    # Keep the three-file transport check independent of the performance controller.
    root.mkdir()
    sdk = dev / "DevKit" / ("Godot/addons/gamecue_reader" if gd else "CSharp/Runtime")
    sources = {name: sdk for name in ("StoryAdvisor", "StoryWorker", "LocalStoryWire", "GesturePlayer",
                                     "GestureWeights", "GestureRecollection")}
    for stem, module in (("GestureDirection", "direction"), ("GestureTendency", "tendency"),
                         ("GestureHabits", "habits"), ("GestureRetention", "habits/retention"),
                         ("GesturePerformance", "performance")):
        sources[stem] = dev / module / "runtime"
    for stem, folder in sources.items():
        name = re.sub(r"(?<!^)([A-Z])", r"_\1", stem).lower() + ".gd" if gd else stem + ".cs"
        shutil.copyfile(folder / name, root / name)
    shutil.copyfile(dev / "habits/studio/studio.gch", root / "studio.gch")
    if gd:
        shutil.copyfile(HERE / "cue_checks.gd", root / "cue_checks.gd")
        (root / "project.godot").write_text('config_version=5\n[application]\nconfig/name="Cue"\n')
        log = run(root, tool, "--headless", "--path", root, "--log-file", root / "checks.log",
                  "--script", "res://cue_checks.gd")
    else:
        shutil.copyfile(HERE / "CueChecks.cs", root / "CueChecks.cs")
        log = run(root, tool, compile_project(root, tool) / "StoryWorker.dll")
    match = re.findall(r"^CUE PASS ([0-9a-f]{64})\r*$", log, re.MULTILINE)
    if len(match) != 1:
        raise ValueError(log[-1800:])
    return match[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--developer", type=Path, default=HERE.parents[1])
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--dotnet", type=Path, required=True)
    parser.add_argument("--engine", type=Path)
    args = parser.parse_args()
    args.scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="accent-", dir=args.scratch.resolve()) as temp:
        root = Path(temp)
        data = vectors()
        (root / "vectors.tsv").write_text(data, encoding="ascii", newline="\n")
        extra = context_vectors()
        (root / "context.tsv").write_text(extra, encoding="ascii", newline="\n")
        change = change_vectors()
        (root / "change.tsv").write_text(change, encoding="ascii", newline="\n")
        receipts = set()
        for run_host, tool in ((dotnet, args.dotnet), (godot, args.engine)):
            if tool:
                exe = tool.resolve(strict=True)
                dev = args.developer.resolve(strict=True)
                log = run_host(root, exe, dev)
                expected = f"ACCENT PASS {len(data.splitlines())} pipe={int(os.name == 'nt')}"
                if log.splitlines().count(expected) != 1:
                    raise ValueError(log[-1800:])
                print(run_host.__name__, expected, "context", len(extra.splitlines()),
                      "change", len(change.splitlines()))
                receipt = cue_checks(root / ("cue-" + run_host.__name__), exe, dev, run_host is godot)
                receipts.add(receipt)
                print(run_host.__name__, "CUE PASS", receipt)
        if len(receipts) != 1:
            raise ValueError("BeginCue visible receipts differ between hosts")


if __name__ == "__main__":
    main()
