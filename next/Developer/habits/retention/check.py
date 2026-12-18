"""Synthetic game-thread tests. No trained assets, user saves, renderer or remote services."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
SOURCES = ("StoryAdvisor", "StoryWorker", "LocalStoryWire", "GesturePlayer", "GestureWeights",
           "GestureRecollection", "GestureDirection", "GestureHabits", "GestureRetention")
WEEK = 604800000
MEMORY = "GCM1|fen|leaf|keeper"
TRENDS = "GCR1|fen|leaf|keeper|nod,flash|"
PROFILE = "GCH1|1|1|flash,nod\nw:grant|0|640|900\n"


def digest(body):
    return hashlib.sha256(body.encode("utf8")).hexdigest()


def seal(body):
    return body + "~" + digest(body)


def episode(age, gesture, tone="soft"):
    kind = "none" if gesture == "none" else "played"
    return f"\n{kind}|{age}|hall|harbor|grant|{tone}|{gesture}"


def packet(n, ages, counts, receipts, moments="grant/soft"):
    recent = MEMORY + "".join(episode(*event) for event in ages)
    trends = TRENDS + moments + "\n" + counts if counts else ""
    played = ",".join(f"{age}:{gesture}" for age, gesture in receipts)
    return seal(f"GCHS1|{n}|nod,flash~{recent}~{trends}~{played}")


def history_fixtures(root):
    # Every payload has a valid digest and individually well-formed streams.
    rows = []

    def case(label, valid, recent, counts, receipts, moments="grant/soft"):
        assert bool(counts) == bool(moments)
        text = packet(27, recent, counts, receipts, moments)
        rows.append((label, str(int(valid)), moments, text.replace("\n", "^")))

    edge = [(80, "nod")]
    before = [(81, "nod")]
    case("current_week_first_ms", True, edge, "80\n0|0|1|0", edge)
    case("previous_week_last_ms", True, before, "80\n1|0|1|0", before)
    case("week_shift", False, before, "80\n0|0|1|0", before)
    case("missing_count", False, edge, "80", edge)
    case("wrong_gesture", False, edge, "80\n0|0|0|1", edge)
    case("duplicate_count", False, edge, "80\n0|0|2|0", edge)
    case("untracked", True, [(80, "nod", "other")], "80", edge)
    case("untracked_count", False, [(80, "nod", "other")], "80\n0|0|1|0", edge)
    moments = "grant/soft,grant/firm"
    recent = [(1800, "nod", "firm"), (0, "flash")]
    pair = [(1800, "nod"), (0, "flash")]
    case("two_moments", True, recent, "1799\n0|0|0|1\n3|0|1|0", pair, moments)
    case("wrong_moment", False, recent, "1799\n0|0|0|1\n2|0|1|0", pair, moments)
    quiet = [(5400, "none"), (3600, "nod"), (1800, "none"), (0, "flash")]
    case("witnessed_subset", True, quiet, "1799\n0|0|0|1\n1|1|1|0", quiet[1:])
    case("unwitnessed_count", False, quiet, "1799\n0|0|0|1\n1|2|1|0", quiet[1:])

    # An unwitnessed zero has no matching receipt but still imposes the 1800 ms gap.
    last = [(WEEK - 1, "none")]
    case("week_gap", True, last, "", [(WEEK + 1799, "nod")], "")
    case("week_gap_short", False, last, "", [(WEEK, "nod")], "")
    zeros = [(i * 1800, "none") for i in range(15, -1, -1)]
    case("decision_limit", True, zeros, "28800\n0|0|1|0", [(28800, "nod")])
    case("decision_gap_short", False, zeros, "28800\n0|0|1|0", [(27001, "nod")])
    case("older_wrong_id", False, zeros, "28800\n0|0|0|1", [(28800, "nod")])
    case("older_untracked", True, zeros, "28800", [(28800, "nod")])
    case("oldest_bucket", True, [], "80\n7|0|1|0", [(7 * WEEK + 80, "nod")])
    case("receipt_outlives_bucket", True, [], "80", [(7 * WEEK + 81, "nod")])
    case("expired_bucket", False, [], "80\n7|0|1|0", [(7 * WEEK + 81, "nod")])

    # The oldest receipt is 189000 ms old. The first evicted one can be 190800 ms old.
    ring = [(i * 3000, "nod" if i % 2 else "flash") for i in range(63, -1, -1)]
    case("ring_exact_gap", True, ring[-16:], "190800\n0|0|33|32", ring)
    case("ring_gap_short", False, ring[-16:], "190799\n0|0|33|32", ring)
    case("ring_two_extra", False, ring[-16:], "190800\n0|0|34|32", ring)
    case("ring_previous_week", True, ring[-16:], "190799\n0|0|32|32\n1|0|1|0", ring)
    case("ring_saturated", True, ring[-16:], "800000\n0|0|255|32", ring)

    (root / "history.tsv").write_text("\n".join("\t".join(row) for row in rows), "ascii", newline="\n")
    good = sum(row[1] == "1" for row in rows)
    return good, len(rows) - good


def fixtures(root):
    first = packet(27, [(0, "nod")], "80\n0|0|1|0", [(0, "nod")])
    body = first.rsplit("~", 1)[0]
    bad = [first[:-1], first + "x", first[:20], first.replace("nod", "new"), "x" * 16385]
    for old, new in [
        ("GCHS1", "GCHS2"), ("GCHS1|27", "GCHS1|28"), ("nod,flash", "flash,nod"),
        ("fen", "new"), ("GCM1|fen", "GCM1|new"), ("GCR1|fen", "GCR1|new"),
        ("leaf", "other"), ("keeper", "other"), ("grant/soft", "grant/cold"),
        ("GCM1", "GCM2"), ("GCR1", "GCR2"), ("80\n", "604800000\n"),
        ("0|0|1|0", "0|0|256|0"), ("0|0|1|0", "0|0|1|0\n0|0|1|0"),
        ("hall", "大厅"), ("hall", "ha\tll"), ("hall", "ha~ll"), ("played", "observed"),
        ("|nod~", "|flash~"), (episode(0, "nod"), episode(0, "nod") * 2),
    ]:
        bad.append(seal(body.replace(old, new)))
    for receipts in ["", "0:none", "0:absent", "0:flash", "0:nod,0:nod", "1799:nod,0:nod",
                     "0:nod,1:flash", "00:nod", "+0:nod", "-1:nod", "1:nod", "0:nod,",
                     "999999999999999999:nod", f"{8 * WEEK}:nod,0:nod",
                     ",".join(f"{WEEK + j * 3000}:nod" for j in range(64, 0, -1)) + ",0:nod"]:
        bad.append(seal(body.rsplit("~", 1)[0] + "~" + receipts))
    (root / "bad.txt").write_text("\n".join(s.replace("\n", "^") for s in bad), "utf8", newline="\n")
    (root / "profile.gch").write_text(PROFILE + digest(PROFILE) + "\n", "ascii", newline="\n")
    pair = [(1980, "nod"), (0, "flash")]
    ring = [(j * 3000, "nod" if j % 2 else "flash") for j in range(63, -1, -1)]
    return dict(first=first, next=packet(28, pair, "2060\n0|0|1|1", pair),
                quiet=packet(29, [(6000, "nod"), (2000, "none"), (0, "none")],
                             "6080\n0|1|1|0", [(6000, "nod"), (0, "none")]),
                bad=str(len(bad)), week=packet(27, [], "80\n1|0|1|0", [(WEEK, "nod")]),
                expired=packet(27, [], "80", []), ring=packet(30, ring[-16:], "", ring))


def run(root, *cmd):
    env = dict(os.environ, TEMP=str(root), TMP=str(root), APPDATA=str(root), LOCALAPPDATA=str(root),
               DOTNET_CLI_HOME=str(root), DOTNET_CLI_TELEMETRY_OPTOUT="1", NUGET_PACKAGES=str(root / "pkgs"),
               DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1", DOTNET_GENERATE_ASPNET_CERTIFICATE="false",
               DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false")
    proc = subprocess.run(cmd, cwd=root, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          stdin=subprocess.DEVNULL, timeout=100)
    log = proc.stdout.decode("utf8", "replace").lstrip("\ufeff")
    if proc.returncode or "ERROR:" in log or "leaked at exit" in log:
        raise RuntimeError(log[:3000])
    return log


def probe(root, host, tool, kit):
    gd = host == "godot"
    sources = {"GestureRetention": HERE / "runtime", "GestureHabits": HERE.parent / "runtime",
               "GestureDirection": HERE.parents[1] / "direction/runtime"}
    folder = root if gd else root / "Runtime"
    folder.mkdir(exist_ok=True)
    sdk = kit / ("Godot/addons/gamecue_reader" if gd else "CSharp/Runtime")
    for stem in SOURCES:
        name = re.sub(r"(?<!^)([A-Z])", r"_\1", stem).lower() + ".gd" if gd else stem + ".cs"
        shutil.copyfile(sources.get(stem, sdk) / name, folder / name)
    driver = "retention_checks.gd" if gd else "RetentionChecks.cs"
    shutil.copyfile(HERE / "tests" / driver, root / driver)
    if gd:
        (root / "project.godot").write_text('config_version=5\n[application]\nconfig/name="Retention"\n')
        return run(root, tool, "--headless", "--path", root, "--log-file", root / "godot.log",
                   "--quit-after", "3", "--script", "res://" + driver)
    if host == "unity":
        data = (tool if tool.is_dir() else tool.parent) / "Data"
        net = data / "NetStandard"
        compile_cs = [data / "NetCoreRuntime/dotnet.exe", data / "DotNetSdkRoslyn/csc.dll",
                      "-nologo", "-noconfig", "-nostdlib", "-langversion:8.0", "-warnaserror+",
                      "-r:" + str(net / "ref/2.1.0/netstandard.dll")]
        compile_cs += ["-r:" + str(p) for p in sorted((net / "compat/2.1.0/shims/netfx").glob("*.dll"))]
        run(root, *compile_cs, "-target:library", "-out:Story.dll", *sorted(folder.glob("*.cs")))
        run(root, *compile_cs, "-target:exe", "-out:Test.exe", "-r:Story.dll", driver)
        return run(root, data / "MonoBleedingEdge/bin/mono.exe", "Test.exe")
    (root / "NuGet.Config").write_text("<configuration><packageSources><clear/></packageSources></configuration>")
    project = """<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup>
<LangVersion>8.0</LangVersion><TargetFramework>{}</TargetFramework>
<ImplicitUsings>disable</ImplicitUsings><Nullable>disable</Nullable>
<TreatWarningsAsErrors>true</TreatWarningsAsErrors></PropertyGroup>{}</Project>"""
    (folder / "Story.csproj").write_text(project.format("netstandard2.1", ""))
    (root / "Test.csproj").write_text(project.format("net10.0",
        '<PropertyGroup><OutputType>Exe</OutputType></PropertyGroup>'
        '<ItemGroup><Compile Remove="Runtime/**/*.cs"/><ProjectReference Include="Runtime/Story.csproj"/></ItemGroup>'))
    opts = ["-p:ImportDirectoryBuildProps=false", "-p:ImportDirectoryBuildTargets=false",
            "-p:UseSharedCompilation=false", "-p:NuGetAudit=false"]
    run(root, tool, "restore", "Test.csproj", "--configfile", "NuGet.Config", *opts)
    run(root, tool, "build", "Test.csproj", "--no-restore", "-c", "Release", *opts)
    return run(root, tool, "bin/Release/net10.0/Test.dll")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--kit", type=Path, required=True)
    p.add_argument("--scratch", type=Path, required=True)
    p.add_argument("--engine", type=Path)
    p.add_argument("--editor", type=Path)
    p.add_argument("--dotnet", type=Path)
    a = p.parse_args()
    if not any((a.engine, a.editor, a.dotnet)):
        p.error("supply --engine, --editor or --dotnet")
    a.scratch.mkdir(exist_ok=True, parents=True)
    for host, path in (("godot", a.engine), ("dotnet", a.dotnet), ("unity", a.editor)):
        if not path:
            continue
        with tempfile.TemporaryDirectory(dir=a.scratch.resolve(), prefix="retention-") as tmp:
            root = Path(tmp)
            expected = fixtures(root)
            good, bad = history_fixtures(root)
            log = probe(root, host, path.resolve(strict=True), a.kit.resolve(strict=True))
            rows = [s.split("=", 1) for s in log.splitlines() if s.partition("=")[0] in expected]
            actual = {k: v.replace("^", "\n") for k, v in rows}
            if len(rows) != len(expected) or actual != expected:
                raise ValueError(host + " failed: " + ", ".join(k for k in expected if expected[k] != actual.get(k)))
            if log.splitlines().count(f"history={good}/{bad}") != 1:
                raise ValueError(host + " did not check all history fixtures")
            print(host, "6 exact snapshots,", actual["bad"], "invalid saves rejected,", digest("".join(actual.values())))
            print(host, "history:", good, "round trips,", bad, "inconsistent saves rejected")


if __name__ == "__main__":
    main()
