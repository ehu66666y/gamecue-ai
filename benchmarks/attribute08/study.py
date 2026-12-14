"""Freeze the attribute-evidence comparison, seal paired predictions, then score off-line."""

import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
SPATIAL = HERE.parent / "spatial08"
STAGING = HERE.parents[1] / ".artifacts/attribute08"
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE), str(SPATIAL), str(HERE.parent)]

from spatial08 import study as shared
from panel import check, digest, encode, exact, load
from compare import ARMS, CONTROLS, METHODS, PRIMARY, SNAPSHOTS, replay, scoped, score, trials


CS = [*shared.MANAGED, "AttributeEvidence.cs"]
GD = [*shared.GODOT, "attribute_evidence.gd"]


def sources():
    files = [HERE / f for f in ("study.py", "compare.py", "Program.cs", "probe.gd")]
    files += [SPATIAL / f for f in ("panel.py", "audit.py", "study.py")]
    files += [shared.CS / f for f in CS] + [shared.GD / f for f in GD]
    hashes = {p.relative_to(shared.ROOT).as_posix(): digest(p.read_bytes().replace(b"\r\n", b"\n")) for p in files}
    check(all(hashes[p.relative_to(shared.ROOT).as_posix()] == shared.PIN[p.name]
              for p in files if p.name in shared.PIN), "Unexpected SceneReference implementation")
    return hashes


def prepare(args, passes):
    check(type(passes) is int and 2 <= passes <= 20, "Timing passes")
    panel = scoped(shared.inputs(args))
    mapping, tasks = trials(panel)
    payload = encode(dict(tasks=tasks, passes=passes))
    policy = dict(schema="attribute08-policy-v1", sources=sources(), inputs=panel.hashes,
                  payloadSha256=digest(payload), mappingSha256=digest(encode(mapping)), passes=passes,
                  arms=ARMS, methods=METHODS, primary=PRIMARY, controls=CONTROLS, snapshots=SNAPSHOTS,
                  host="preserve_outside_projected_scope", quorum=1, attributeFamily="scene_reference",
                  attributeFloor=10000, attributeMargin=10000,
                  bgeFloor=7200, bgeMargin=500, disagreement="veto", doubleAbstention="preserve_host",
                  selection="no_fit_no_post_label_thresholds")
    if args.policy:
        check(args.policy.read_bytes() == encode(policy), "Frozen input or method does not match")
    return panel, mapping, payload, policy


def managed(work, payload):
    runtime = work / "runtime"
    runtime.mkdir(parents=True)
    for name in CS:
        shutil.copyfile(shared.CS / name, runtime / name)
    shutil.copyfile(HERE / "Program.cs", work / "Program.cs")
    props = ("<LangVersion>8.0</LangVersion><Nullable>disable</Nullable>"
             "<ImplicitUsings>disable</ImplicitUsings><TreatWarningsAsErrors>true</TreatWarningsAsErrors>")
    (runtime / "Sdk.csproj").write_text(
        '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>netstandard2.1</TargetFramework>'
        + props + "</PropertyGroup></Project>", encoding="utf-8")
    (work / "Probe.csproj").write_text(
        '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net10.0</TargetFramework>'
        '<OutputType>Exe</OutputType><EnableDefaultCompileItems>false</EnableDefaultCompileItems>'
        + props + '</PropertyGroup><ItemGroup><Compile Include="Program.cs"/>'
        '<ProjectReference Include="runtime/Sdk.csproj"/></ItemGroup></Project>', encoding="utf-8")
    (work / "NuGet.Config").write_text(
        "<configuration><packageSources><clear /></packageSources></configuration>", encoding="utf-8")
    env = os.environ.copy()
    env.update(DOTNET_CLI_HOME=str(work / ".dotnet"), DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_NOLOGO="1",
               DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1", NUGET_PACKAGES=str(work / ".nuget"))
    version = shared.invoke(["dotnet", "--version"], work, env)
    check(re.fullmatch(r"10\.\d+\.\d+", version), "Expected .NET 10 SDK")
    shared.invoke(["dotnet", "build", "Probe.csproj", "-c", "Release", "--configfile", "NuGet.Config",
                   "--disable-build-servers", "-p:NuGetAudit=false", "-p:UseSharedCompilation=false"], work, env)
    (work / "tasks.json").write_bytes(payload)
    shared.invoke(["dotnet", "bin/Release/net10.0/Probe.dll"], work, env)
    return load((work / "dotnet.json").read_bytes()), version


def godot(work, payload, binary):
    addons = work / "addons/gamecue_ai"
    addons.mkdir(parents=True)
    for name in GD:
        shutil.copyfile(shared.GD / name, addons / name)
    shutil.copyfile(HERE / "probe.gd", work / "probe.gd")
    (work / "project.godot").write_text("config_version=5\n", encoding="utf-8")
    (work / "tasks.json").write_bytes(payload)
    command = [str(binary.resolve()), "--headless", "--path", str(work),
               "--log-file", str(work / "worker.log"), "--quit-after", "3", "--script", "res://probe.gd"]
    output = shared.invoke(command, work, os.environ.copy())
    version = re.search(r"Godot Engine v(4\.8[\w.]+)", output)
    check(version is not None, "Expected Godot 4.8")
    return load((work / "godot.json").read_bytes()), version.group(1)


def freeze_or_capture(args):
    passes = args.passes if args.passes is not None else load(args.policy.read_bytes())["passes"] if args.policy else 5
    panel, mapping, payload, policy = prepare(args, passes)
    fingerprint = digest(encode(policy))
    if args.freeze:
        shared.write(args.freeze, policy)
        print("Frozen policy SHA-256", fingerprint)
        return
    binary = args.godot or next((shared.ROOT / ".artifacts/godot-4.8").glob("*console.exe"), None)
    check(binary and binary.is_file(), "Provide an installed Godot 4.8 console with --godot")
    check(not args.capture.exists(), "Capture needs a new directory")
    args.capture.mkdir(parents=True, exist_ok=False)
    policy_file = args.capture / "policy.json"
    shared.write(policy_file, policy)
    print("Precommitted policy SHA-256", fingerprint, flush=True)
    STAGING.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=STAGING) as stage:
        net, sdk = managed(Path(stage) / "net", payload)
        gd, version = godot(Path(stage) / "godot", payload, binary)
    workers = dict(dotnet=net, godot=gd)
    picks, summary, _ = replay(panel, workers, passes)
    check(encode(prepare(args, passes)[-1]) == encode(policy) == policy_file.read_bytes(),
          "Inputs, implementation or policy changed during capture")
    raw = dict(schema="attribute08-v1", policySha256=fingerprint, mapping=mapping, dotnet=sdk, godot=version,
               workers=workers, policies=picks, summary=summary)
    raw_file = args.capture / "raw.json"
    shared.write(raw_file, raw)
    checksum = digest(raw_file.read_bytes())
    shared.write(args.capture / "seal.json", dict(policySha256=fingerprint, rawSha256=checksum,
                                                   sealed=datetime.now(timezone.utc).isoformat()))
    print("Sealed SHA-256", checksum)
    shared.describe(summary)
    print("Paired outcomes", summary["pairs"])


def verify(args):
    folder = args.check or args.score
    seal = load((folder / "seal.json").read_bytes())
    exact(seal, "policySha256 rawSha256 sealed")
    raw_data = (folder / "raw.json").read_bytes()
    policy_data = (folder / "policy.json").read_bytes()
    checksum = digest(raw_data)
    fingerprint = digest(policy_data)
    check(seal["rawSha256"] == checksum and seal["policySha256"] == fingerprint and
          (not args.expected_sha or args.expected_sha.upper() == checksum), "Prediction or policy seal mismatch")
    raw = load(raw_data)
    exact(raw, "schema policySha256 mapping dotnet godot workers policies summary")
    check(raw["schema"] == "attribute08-v1" and raw["policySha256"] == fingerprint, "Incorrect policy binding")
    passes = load(policy_data)["passes"]
    check(args.passes is None or args.passes == passes, "Changed timing passes")
    panel, mapping, _, policy = prepare(args, passes)
    check(policy_data == encode(policy) and encode(mapping) == encode(raw["mapping"]), "Frozen conditions changed")
    picks, summary, evidence = replay(panel, raw["workers"], passes)
    check(encode(picks) == encode(raw["policies"]) and encode(summary) == encode(raw["summary"]),
          "Decision or timing replay mismatch")
    print("Verified SHA-256", checksum)
    shared.describe(summary)
    if args.labels is None:
        return
    # No key access until every prediction, control, ballot and hash above has been verified.
    key = args.labels.read_bytes()
    result = score(panel, picks, evidence, load(key))
    result.update(schema="attribute08-score-v1", rawSha256=checksum, policySha256=fingerprint,
                  casesSha256=digest(key), capture=summary)
    report = folder / "report.json"
    if args.score and not report.exists():
        shared.write(report, result)
    else:
        check(report.read_bytes() == encode(result), "Saved score differs from independent replay")
    for method in METHODS:
        row = result["all"][method]
        print(method, "exact", row["exact"], "correct previews", row["correct"],
              "wrong", row["wrong"], "missed", row["missed"], "eligible declines", row["declined"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--freeze", type=Path, metavar="NEW_POLICY_JSON")
    action.add_argument("--capture", type=Path, metavar="NEW_DIR")
    action.add_argument("--check", type=Path, metavar="SEALED_DIR")
    action.add_argument("--score", type=Path, metavar="SEALED_DIR")
    parser.add_argument("--panel", type=Path, required=True, metavar="PROJECTED_DIR")
    parser.add_argument("--layout", type=Path, required=True, metavar="PUBLIC_LAYOUT")
    parser.add_argument("--receipt", type=Path, required=True, metavar="LAYOUT_RECEIPT")
    parser.add_argument("--advice", type=Path, required=True, metavar="ANONYMOUS_CAPTURE")
    parser.add_argument("--policy", type=Path, metavar="FROZEN_POLICY_JSON")
    parser.add_argument("--labels", type=Path, metavar="ANSWER_KEY")
    parser.add_argument("--expected-sha", metavar="RAW_SHA256")
    parser.add_argument("--passes", type=int, choices=range(2, 21))
    parser.add_argument("--godot", type=Path, metavar="GODOT_4_8")
    args = parser.parse_args()
    if args.freeze or args.capture:
        check(not args.labels and not args.expected_sha and not (args.freeze and args.policy),
              "Freeze and capture accept only pre-score inputs")
        freeze_or_capture(args)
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
