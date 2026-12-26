"""Exercise the live GesturePerformance integrations in disposable, offline projects."""
import argparse
import collections
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import statistics
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
BUILD = runpy.run_path(str(HERE / "sample/build.py"))


def run(root, *command, mono=None):
    env = dict(os.environ, TEMP=str(root), TMP=str(root), TMPDIR=str(root), HOME=str(root),
               USERPROFILE=str(root), APPDATA=str(root), LOCALAPPDATA=str(root),
               XDG_DATA_HOME=str(root / "user"), XDG_CONFIG_HOME=str(root / "config"),
               XDG_CACHE_HOME=str(root / "cache"), DOTNET_CLI_HOME=str(root),
               DOTNET_CLI_TELEMETRY_OPTOUT="1", NUGET_PACKAGES=str(root / "pkgs"),
               DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1",
               DOTNET_GENERATE_ASPNET_CERTIFICATE="false", DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false")
    if mono:
        env["MONO_PATH"] = str(mono)
    result = subprocess.run(command, cwd=root, env=env, stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=90,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    log = result.stdout.decode("utf-8-sig", "replace").replace("\r\n", "\n")
    if result.returncode or "ERROR:" in log or "leaked at exit" in log:
        raise RuntimeError(f"{Path(command[0]).name} failed\n{log[:3500]}")
    return log


def fixture(root):
    # The offer is the second catalog entry. Its weekly column must move with it.
    header = "GCHS1|7|small_nod,index_raise~GCM1|fen|leaf|ling"
    observation = "\nobserved|80|shop|lost_property|explain|emphatic|three_rings"
    receipt = "\nplayed|0|shop|lost_property|explain|emphatic|index_raise"
    trends = "~GCR1|fen|leaf|ling|small_nod,index_raise|explain/emphatic\n80\n0|0|0|1~0:index_raise"
    body = header + observation + receipt + trends
    sealed = body + "~" + hashlib.sha256(body.encode("ascii")).hexdigest()
    # A matching digest is insufficient. The receipt must agree with the weekly trend.
    inconsistent = body.replace("0|0|0|1~", "0|0|1|0~")
    (root / "invalid.gchs").write_text(inconsistent + "~" + hashlib.sha256(
        inconsistent.encode("ascii")).hexdigest(), encoding="ascii", newline="\n")
    return sealed


def verify_story(folder):
    """Opt-in only. Accept the original, pinned Windows CPU kit and its exact asset set."""
    def digest(path):
        with path.open("rb") as stream:
            return hashlib.file_digest(stream, "sha256").hexdigest()

    manifest = folder / "manifest.json"
    worker = "5762f14f6b56dea77043cc6dc40983cd87a1bbf78a5993b0fec6aae5b9096ef2"
    if (os.name != "nt" or str(folder).startswith("\\\\") or
            digest(manifest) != "1af40e8dd133bccdc8ac70c4604a5f67f63d109129d072499fa59939a0c8f8b7" or
            digest(folder / "StoryWorker.exe") != worker or
            (folder / "StoryWorker.sha256").read_text("ascii").strip() != worker or
            {p.name for p in folder.iterdir()} != {"StoryWorker.exe", "StoryWorker.sha256",
                                                    "manifest.json", "assets", "Licenses"}):
        raise ValueError("Expected the stock local Windows x64 GameCueStory directory")
    if {p.name: digest(p) for p in (folder / "assets").iterdir()} != json.loads(manifest.read_bytes())["assets"]:
        raise ValueError("Mismatched CPU assets")


def paired_summary(log, inputs):
    rows = list(csv.DictReader([s.removeprefix("STORY PAIR ") for s in log.splitlines()
                               if s.startswith("STORY PAIR ")], delimiter="\t"))
    labels = [(r["id"], r["expected"]) for r in csv.DictReader(inputs.splitlines(), delimiter="\t")]
    if len(rows) != 32 or collections.Counter(x[1] for x in labels) != {"index_raise": 8, "still": 8}:
        raise ValueError("Incomplete balanced check")
    offers = {}
    for mode in ("local", "review"):
        group = [r for r in rows if r["mode"] == mode]
        if [(r["id"], r["preferred"]) for r in group] != labels:
            raise ValueError("Unexpected case order")
        offers[mode] = [row["offer"] for row in group]
        for r in group:
            if (r["status"] == "still" and r["choice"] != "0" or
                    mode == "review" and r["pose"] != "still" and r["choice"] != "1" or
                    mode == "local" and r["choice"] != "-1"):
                raise ValueError("Unexpected vote " + str(r))
        still = sum(r["pose"] == "still" for r in group)
        false = sum(r["pose"] == "index_raise" and r["preferred"] == "still" for r in group)
        extra = sum(r["pose"] != "still" and r["preferred"] == "still" for r in group)
        missed = sum(r["pose"] != "index_raise" and r["preferred"] == "index_raise" for r in group)
        starts = [int(r["begin_us"]) for r in group]
        times = [int(r["reply_ms"]) for r in group if r["reply_ms"] != "-"]
        states = dict(sorted(collections.Counter(r["status"] for r in group).items()))
        print(f"STORY {mode} still={still}/16 false_lift={false}/8 extra={extra}/8 missed={missed}/8",
              f"begin_us_median_max={statistics.median(starts)}/{max(starts)}",
              f"replies={len(times)}", "reply_ms_median_max=" +
              (f"{statistics.median(times)}/{max(times)}" if times else "-"), f"states={states}")
    if offers["local"] != offers["review"]:
        raise ValueError("The two paths did not review the same proposals")


def godot(root, engine, dev, story=None):
    project = root / "chime"
    BUILD["build"](dev, project, "godot")
    for filename in ("performance_checks.gd", "chime_checks.gd"):
        (project / filename).write_bytes((HERE / "tests" / filename).read_bytes())
    (project / "invalid.gchs").write_bytes((root / "invalid.gchs").read_bytes())

    def launch(script, *extra):
        return run(root, engine, "--headless", "--path", project, "--log-file", root / (script + ".log"),
                   "--quit-after", "400", "--script", "res://" + script + ".gd", *extra)

    result = launch("performance_checks")
    if "CHIME PASS" not in launch("chime_checks"):
        raise ValueError("Chime checks did not finish")
    if story:
        folder = story.resolve(strict=True)
        verify_story(folder)
        cues = (HERE / "tests/cues.tsv").read_text(encoding="utf-8").rstrip() + "\n"
        if hashlib.sha256(cues.encode("utf-8")).hexdigest() != (
                "2a73c62619ee35b38cc893116202ffb556bd9a9bd2075940a2cbee69b4c5fb11"):
            raise ValueError("Expected the frozen 16 cues")
        (project / "cues.tsv").write_text(cues, encoding="utf-8", newline="\n")
        (project / "story_check.gd").write_bytes((HERE / "tests/story_check.gd").read_bytes())
        live = launch("story_check", "--", "--story=" + str(folder))
        if "STORY PASS" not in live:
            raise ValueError("CPU story check did not finish")
        print("\n".join(line for line in live.splitlines() if line.startswith("STORY ")))
        paired_summary(live, cues)
    return result


def csharp(root, host, exe, dev):
    project = root / "ferry"
    BUILD["build"](dev, project, "unity")
    runtime = project / "Runtime"
    driver = HERE / "tests/PerformanceChecks.cs"
    if host == "unity":
        data = (exe if exe.is_dir() else exe.parent) / "Data"
        net = data / "NetStandard"
        managed = data / "Managed/UnityEngine"

        def refs(files):
            return ["-r:" + str(path) for path in sorted(files)]

        cmd = [data / "NetCoreRuntime/dotnet.exe", data / "DotNetSdkRoslyn/csc.dll",
               "-nologo", "-noconfig", "-nostdlib", "-langversion:8.0", "-warnaserror+",
               "-define:UNITY_2022_3_OR_NEWER;UNITY_STANDALONE_WIN",
               "-r:" + str(net / "ref/2.1.0/netstandard.dll"),
               *refs((net / "compat/2.1.0/shims/netfx").glob("*.dll"))]
        run(root, *cmd, "-target:library", "-out:Performance.dll", *sorted(runtime.glob("*.cs")))
        cmd += ["-r:Performance.dll", *refs(managed.glob("UnityEngine*.dll"))]
        sample = sorted(project.glob("*.cs"))
        run(root, *cmd, "-target:library", "-out:Ferry.dll", *sample)
        run(root, *cmd, "-target:exe", "-out:Checks.exe", *sample, driver,
            HERE / "tests/FerryPerformanceChecks.cs", "-define:TEST_FERRY")
        return run(root, data / "MonoBleedingEdge/bin/mono.exe", "Checks.exe", mono=managed)
    (root / "NuGet.Config").write_text("<configuration><packageSources><clear/></packageSources></configuration>")
    props = """<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup>
<LangVersion>8.0</LangVersion><TargetFramework>{}</TargetFramework><Nullable>disable</Nullable>
<ImplicitUsings>disable</ImplicitUsings><TreatWarningsAsErrors>true</TreatWarningsAsErrors>
</PropertyGroup>{}</Project>"""
    (runtime / "Performance.csproj").write_text(props.format("netstandard2.1", ""))
    (root / driver.name).write_bytes(driver.read_bytes())
    (root / "Check.csproj").write_text(props.format("net10.0",
        '<PropertyGroup><OutputType>Exe</OutputType></PropertyGroup>'
        '<ItemGroup><Compile Remove="ferry/**/*.cs"/><ProjectReference Include="ferry/Runtime/Performance.csproj"/></ItemGroup>'))
    opts = ["-p:ImportDirectoryBuildProps=false", "-p:ImportDirectoryBuildTargets=false",
            "-p:UseSharedCompilation=false", "-p:NuGetAudit=false"]
    run(root, exe, "restore", "Check.csproj", "--configfile", "NuGet.Config", *opts)
    run(root, exe, "build", "Check.csproj", "--no-restore", "-c", "Release", *opts)
    return run(root, exe, "bin/Release/net10.0/Check.dll")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--developer", type=Path, default=HERE.parent)
    p.add_argument("--scratch", type=Path, required=True)
    p.add_argument("--engine", type=Path)
    p.add_argument("--editor", type=Path)
    p.add_argument("--dotnet", type=Path)
    p.add_argument("--story", type=Path, help="Optional stock Windows x64 GameCueStory folder for --engine")
    a = p.parse_args()
    if not any((a.engine, a.editor, a.dotnet)):
        p.error("supply --engine, --editor or --dotnet")
    if a.story and not a.engine:
        p.error("--story needs --engine")
    a.scratch.mkdir(exist_ok=True, parents=True)
    dev = a.developer.resolve(strict=True)
    traces = {}
    for host, tool in (("godot", a.engine), ("unity", a.editor), ("dotnet", a.dotnet)):
        if not tool:
            continue
        with tempfile.TemporaryDirectory(dir=a.scratch.resolve(), prefix="performance-") as temp:
            root = Path(temp)
            expected = fixture(root)
            exe = tool.resolve(strict=True)
            log = godot(root, exe, dev, a.story) if host == "godot" else csharp(root, host, exe, dev)
            if host == "unity" and "FERRY PASS" not in log:
                raise ValueError("Ferry checks did not finish")
            match = re.findall(r"^PERFORMANCE PASS (\d+) ([0-9,]+)$", log, re.MULTILINE)
            if len(match) != 1 or int(match[0][0]) < 100:
                raise ValueError(host + " did not finish all checks\n" + log[-1200:])
            if log.splitlines().count("checkpoint=" + expected.replace("\n", "^")) != 1:
                raise ValueError(host + " checkpoint mismatch")
            traces[host] = tuple(map(int, match[0][1].split(",")))
            print(host, match[0][0], "checks, exact GCHS1, weights (ppm)", traces[host])
    first = next(iter(traces.values()))
    if len(first) < 5 or any(len(t) != len(first) or any(abs(x-y) > 1 for x, y in zip(first, t))
                            for t in traces.values()):
        raise ValueError("motion mismatch across engines")


if __name__ == "__main__":
    main()
