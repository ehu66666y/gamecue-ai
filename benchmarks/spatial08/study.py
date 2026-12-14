"""Blind SceneReference replay. Capture and seal first. A separate explicit command can join an answer key."""

import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from audit import replay, score
from panel import check, digest, encode, exact, layout_pin, load, read_panel


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STAGING = ROOT / ".artifacts/spatial08"
CS = ROOT / "packages/com.lsm.gameai/Runtime"
GD = ROOT / "godot/addons/gamecue_ai"
MANAGED = ["ReviewTransport.cs", "ReviewProtocol.cs", "ReviewPlan.cs", "SceneReference.cs"]
GODOT = ["review_wire.gd", "review_plan.gd", "scene_reference.gd"]
PIN = {"SceneReference.cs": "B50C47331BBF1EC4D447F05811ED38B283B42282B1E9C57669858683A85B05C9",
       "scene_reference.gd": "00866E24350FEB2348C425D28218CC97846FBB2B27F1C130DBA4231F494FAB17"}


def sources():
    files = [HERE / p for p in ("study.py", "audit.py", "panel.py", "Program.cs", "probe.gd")]
    files += [CS / p for p in MANAGED] + [GD / p for p in GODOT]
    hashes = {p.name: digest(p.read_bytes().replace(b"\r\n", b"\n")) for p in files}
    check(all(hashes[k] == v for k, v in PIN.items()), "SceneReference must match 7a79619")
    return hashes


def write(path, value):
    with path.open("xb") as stream:
        stream.write(encode(value))


def invoke(command, work, env):
    run = subprocess.run(command, cwd=work, env=env, timeout=180, check=False, stdin=subprocess.DEVNULL,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    # A worker's diagnostics could contain untrusted terms. Never forward them to the terminal.
    check(not run.returncode and b"ERROR:" not in run.stdout, "Worker failed or rejected an observation")
    return run.stdout.decode("utf-8", errors="replace").strip()


def managed(work, payload):
    runtime = work / "runtime"
    runtime.mkdir(parents=True)
    for name in MANAGED:
        shutil.copyfile(CS / name, runtime / name)
    shutil.copyfile(HERE / "Program.cs", work / "Program.cs")
    props = ("<LangVersion>8.0</LangVersion><Nullable>disable</Nullable>"
             "<ImplicitUsings>disable</ImplicitUsings><TreatWarningsAsErrors>true</TreatWarningsAsErrors>")
    (runtime / "Sdk.csproj").write_text(
        '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>netstandard2.1</TargetFramework>'
        + props + "</PropertyGroup></Project>", encoding="utf-8")
    (work / "Local.csproj").write_text(
        '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net10.0</TargetFramework>'
        '<OutputType>Exe</OutputType><EnableDefaultCompileItems>false</EnableDefaultCompileItems>'
        + props + '</PropertyGroup><ItemGroup><Compile Include="Program.cs"/>'
        '<ProjectReference Include="runtime/Sdk.csproj"/></ItemGroup></Project>', encoding="utf-8")
    (work / "NuGet.Config").write_text(
        "<configuration><packageSources><clear /></packageSources></configuration>", encoding="utf-8")
    env = os.environ.copy()
    env.update(DOTNET_CLI_HOME=str(work / ".dotnet"), DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_NOLOGO="1",
               DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1", NUGET_PACKAGES=str(work / ".nuget"))
    version = invoke(["dotnet", "--version"], work, env)
    check(re.fullmatch(r"10\.\d+\.\d+", version), "Expected .NET 10 SDK")
    invoke(["dotnet", "build", "Local.csproj", "-c", "Release", "--configfile", "NuGet.Config",
            "--disable-build-servers", "-p:NuGetAudit=false", "-p:UseSharedCompilation=false"], work, env)
    (work / "tasks.json").write_bytes(payload)
    invoke(["dotnet", "bin/Release/net10.0/Local.dll"], work, env)
    return load((work / "dotnet.json").read_bytes()), version


def godot(work, payload, binary):
    addons = work / "addons/gamecue_ai"
    addons.mkdir(parents=True)
    for name in GODOT:
        shutil.copyfile(GD / name, addons / name)
    shutil.copyfile(HERE / "probe.gd", work / "probe.gd")
    (work / "project.godot").write_text("config_version=5\n", encoding="utf-8")
    (work / "tasks.json").write_bytes(payload)
    command = [str(binary.resolve()), "--headless", "--path", str(work),
               "--log-file", str(work / "worker.log"), "--quit-after", "3", "--script", "res://probe.gd"]
    output = invoke(command, work, os.environ.copy())
    version = re.search(r"Godot Engine v(4\.8[\w.]+)", output)
    check(version is not None, "Expected Godot 4.8")
    return load((work / "godot.json").read_bytes()), version.group(1)


def inputs(args):
    return read_panel(args.panel, args.layout, args.receipt, args.advice)


def describe(summary):
    print("Turns", summary["n"], "eligible", summary["eligible"])
    for name, data in summary["coverage"].items():
        print(name, "votes", data["votes"], "abstentions", data["abstained"],
              "p50/p95 us", *(f"{k} {v[name]['p50Us']}/{v[name]['p95Us']}" for k, v in summary["time"].items()))


def capture(args):
    check(not args.capture.exists(), "Capture needs a new directory")
    method = sources()
    panel = inputs(args)
    payload = encode(dict(tasks=panel.tasks, passes=args.passes))
    binary = args.godot or next((ROOT / ".artifacts/godot-4.8").glob("*console.exe"), None)
    check(binary is not None and binary.is_file(), "Supply an installed Godot 4.8 console with --godot")
    STAGING.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=STAGING) as temp:
        cs, sdk = managed(Path(temp) / "net", payload)
        gd, version = godot(Path(temp) / "gd", payload, binary)
    workers = dict(dotnet=cs, godot=gd)
    picks, summary, _ = replay(panel, workers, args.passes)
    check(method == sources() and inputs(args).hashes == panel.hashes, "Inputs changed during capture")
    raw = dict(schema="spatial08-v1", revision="7a79619", inputs=panel.hashes, sources=method,
               passes=args.passes, dotnet=sdk, godot=version, mapping=panel.mapping, workers=workers,
               policies=picks, summary=summary)
    args.capture.mkdir(parents=True, exist_ok=False)
    path = args.capture / "raw.json"
    write(path, raw)
    checksum = digest(path.read_bytes())
    write(args.capture / "seal.json", dict(rawSha256=checksum, sealed=datetime.now(timezone.utc).isoformat()))
    print("Sealed SHA-256", checksum)
    describe(summary)


def verify(args):
    folder = args.check or args.score
    seal = load((folder / "seal.json").read_bytes())
    exact(seal, "rawSha256 sealed")
    data = (folder / "raw.json").read_bytes()
    checksum = digest(data)
    check(seal["rawSha256"] == checksum and (not args.expected_sha or args.expected_sha.upper() == checksum),
          "Seal does not match predictions")
    raw = load(data)
    exact(raw, "schema revision inputs sources passes dotnet godot mapping workers policies summary")
    check(raw["schema"] == "spatial08-v1" and raw["revision"] == "7a79619" and raw["sources"] == sources(),
          "Method or SDK changed")
    panel = inputs(args)
    check(raw["inputs"] == panel.hashes and encode(raw["mapping"]) == encode(panel.mapping), "Input drift")
    picks, summary, evidence = replay(panel, raw["workers"], raw["passes"])
    check(encode(picks) == encode(raw["policies"]) and encode(summary) == encode(raw["summary"]),
          "Saved decisions or timing report cannot be reproduced")
    print("Verified SHA-256", checksum)
    describe(summary)
    if args.labels is None:
        return
    # A key can be opened only below this point. Capture never reaches this function.
    key = args.labels.read_bytes()
    result = score(panel, picks, evidence, load(key))
    result.update(schema="spatial08-score-v1", rawSha256=checksum, casesSha256=digest(key), capture=summary)
    report = folder / "report.json"
    if args.score and not report.exists():
        write(report, result)
    else:
        check(report.read_bytes() == encode(result), "Saved report differs from verified replay")
    for name, totals in result["all"].items():
        print(name, "exact", totals["exact"], "correct previews", totals["correct"],
              "wrong previews", totals["wrong"], "missed", totals["missed"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--pin-layout", type=Path, metavar="NEW_RECEIPT")
    action.add_argument("--capture", type=Path, metavar="NEW_DIR")
    action.add_argument("--check", type=Path, metavar="SEALED_DIR")
    action.add_argument("--score", type=Path, metavar="SEALED_DIR")
    parser.add_argument("--panel", type=Path, required=True, metavar="PUBLIC_DIR")
    parser.add_argument("--layout", type=Path, metavar="PUBLIC_LAYOUT")
    parser.add_argument("--receipt", type=Path, metavar="LAYOUT_RECEIPT")
    parser.add_argument("--advice", type=Path, metavar="ANONYMOUS_CAPTURE")
    parser.add_argument("--labels", type=Path, metavar="ANSWER_KEY")
    parser.add_argument("--expected-sha", metavar="RAW_SHA256")
    parser.add_argument("--passes", type=int, choices=range(2, 21), default=5)
    parser.add_argument("--godot", type=Path, metavar="GODOT_4_8")
    args = parser.parse_args()
    if args.pin_layout:
        check(args.layout and not any((args.receipt, args.advice, args.labels, args.expected_sha)),
              "Pinning accepts worlds and layout only")
        receipt = layout_pin((args.panel / "worlds.json").read_bytes(), args.layout.read_bytes())
        write(args.pin_layout, receipt)
        print("Layout SHA-256", receipt["layoutSha256"], "items", receipt["items"],
              "invalid coordinates", receipt["invalidCells"], "invalid features", receipt["invalidFeatures"])
    elif args.capture:
        check(not args.labels and not args.expected_sha, "Capture accepts public inputs only")
        capture(args)
    else:
        check(args.check or args.labels, "Scoring requires --labels")
        verify(args)


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, IndexError, TypeError, UnicodeError, subprocess.TimeoutExpired) as error:
        sys.exit("Invalid input or local worker failure (" + type(error).__name__ + ")")
    except ValueError as error:
        sys.exit(str(error))
