"""Test the component you are replacing, without retraining any weights."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

HERE = Path(__file__).resolve().parent
MODEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9_./:+-]{0,95}\Z")
PROBES = {
    "motion": ("GestureWeights", "GesturePlayer"),
    "story": ("LocalStory", "LocalStoryWire", "StoryWorker", "StoryAdvisor"),
}
PROJECT = """<Project Sdk="Microsoft.NET.Sdk">
<PropertyGroup>
  <TargetFramework>net10.0</TargetFramework><OutputType>Exe</OutputType>
  <UseSharedCompilation>false</UseSharedCompilation><NuGetAudit>false</NuGetAudit>
</PropertyGroup>
</Project>
"""


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def run(cmd, work, *, step, timeout=90, failure=False):
    # Limit access to inherited credentials, startup hooks and user build settings.
    env = {k:os.environ[k] for k in ("SystemRoot","PATH","COMSPEC","PATHEXT","OS","WINDIR",
           "ProgramFiles","ProgramFiles(x86)","ProgramW6432","PROCESSOR_ARCHITECTURE","DOTNET_ROOT")
           if k in os.environ}
    env.update(dict.fromkeys(("TMP","TEMP","TMPDIR","APPDATA","LOCALAPPDATA","HOME","USERPROFILE",
                              "DOTNET_CLI_HOME","XDG_DATA_HOME","XDG_CACHE_HOME"),str(work)))
    env.update(DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_NOLOGO="1", DOTNET_GENERATE_ASPNET_CERTIFICATE="false",
               DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1", DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false",
               NUGET_PACKAGES=str(work/"nuget"), NUGET_CERT_REVOCATION_MODE="offline",
               ImportDirectoryBuildProps="false", ImportDirectoryBuildTargets="false", UseSharedCompilation="false")
    try:
        result = subprocess.run(cmd, cwd=work, timeout=timeout, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env)
    except subprocess.TimeoutExpired:
        raise ValueError(f"{step} timed out after {timeout}s") from None
    if result.returncode and not (failure and result.returncode==2):
        # Never echo a subprocess log or request body into a shareable report.
        code = re.search(rb"\b(?:NETSDK|MSB|NU|CS)[0-9]{4}\b",result.stdout)
        suffix = " "+code[0].decode("ascii") if code else ""
        raise ValueError(f"{step} failed (exit {result.returncode}{suffix})")
    return result


def checked_source(manifest, name):
    data = (HERE/name).read_bytes()
    if digest(data)!=manifest.get(name):
        raise ValueError("Restore the original kit file "+name)
    return data


def stage_replay(manifest, role, kit):
    # Read only the inputs used by the selected replay. Do not import a stray
    # dialogue/__init__.py or copy unlisted sources from a developer's checkout.
    if role=="story":
        names = ["local_story/check.py", "local_story/LocalStoryChecks.cs"]
        names.extend("CSharp/Runtime/"+s+".cs" for s in (*PROBES["story"], "GestureRecollection"))
    else:
        names = ["turns/sequences.py", "dialogue/follow.py", "dialogue/follow.cs.inc",
                 "dialogue/follow.gd.inc", "dialogue/playtest/collection.json", "run.py",
                 "probes/Probe.csproj", "probes/NuGet.Config", "probes/reader.cs", "probes/reader.gd",
                 "CSharp/Resources/GameCueLab.bytes"]
        names.extend(s for s in manifest if re.fullmatch(r"CSharp/Runtime/[A-Za-z0-9_.-]+\.cs",s))
    for name in names:
        target = kit/name
        target.parent.mkdir(parents=True,exist_ok=True)
        with target.open("xb") as output:
            output.write(checked_source(manifest,name))
    (kit/"SHA256SUMS.txt").write_text("".join(f"{manifest[s]}  {s}\n" for s in names), "utf8", newline="\n")


def compiled(a, work, report, manifest):
    # Build only these known, distributed files. Never include local .cs, project
    # overrides, MSBuild targets or a user-supplied executable in the compilation.
    sources = [("CSharp/Runtime/"+s+".cs", s+".cs") for s in PROBES[a.role]]
    sources.append(("swap/"+a.role.title()+"Probe.cs.txt", "Probe.cs"))
    hashes = report["sources"] = {}
    for name, target in sources:
        data = checked_source(manifest,name)
        hashes[name] = digest(data)
        (work/target).write_bytes(data)
    inputs = []
    if a.role=="motion":
        report.update(origin="provided" if a.weights is not None else "embedded",scope="motion curves only")
        if a.weights is not None:
            with a.weights.open("rb") as stream:
                profile=stream.read(142)
            if len(profile)!=141 or profile[:8]!=b"GCG1\x06\x08\x05\x40" or \
               hashlib.sha256(profile[:-32]).digest()!=profile[-32:] or 128 in profile[8:-32]:
                raise ValueError("Invalid GCG1 profile or checksum")
            (work/"custom.bytes").write_bytes(profile)
            report["sha256"]=digest(profile)
    else:
        inputs=[str(a.port),a.model,str(a.timeout_ms)]
        report.update(origin="explicit loopback",port=a.port,model=a.model,requestsAtMost=3,
                      scope="endpoint protocol and deadlines only", qualityScored=False,
                      modelWeightsVerified=False)
    (work/"Test.csproj").write_text(PROJECT,"utf8")
    (work/"NuGet.Config").write_text("<configuration><packageSources><clear/></packageSources></configuration>","utf8")
    args=["-p:ImportDirectoryBuildProps=false","-p:ImportDirectoryBuildTargets=false"]
    host=shutil.which("dotnet")
    if not host:
        raise ValueError("Install or select the .NET 10 SDK before this check.")
    run([host,"restore","Test.csproj","--configfile","NuGet.Config",*args],work,step=".NET 10 SDK restore")
    run([host,"build","Test.csproj","-c","Release","--no-restore","-warnaserror",*args],work,step=".NET build")
    proc=run([host,"bin/Release/net10.0/Test.dll",*inputs],work,failure=True,step=a.role+" probe")
    result=json.loads(proc.stdout)
    if result["passed"]!=(proc.returncode==0):
        raise ValueError("Inconsistent exit status")
    if a.role=="motion" and a.weights is not None and report["sha256"]!=result["sha256"]:
        raise ValueError("The probe did not load the supplied motion profile")
    report.update(result)


def cli():
    p=argparse.ArgumentParser(description=__doc__)
    roles=p.add_subparsers(dest="role",required=True)
    for role,help_text in (("story","test a fixture, or use --port and --model for a live endpoint"),
                           ("motion","test the embedded profile or supply --weights"),
                           ("reader","replay development cases on the bundled reader only")):
        opt=roles.add_parser(role,help=help_text,description=help_text)
        opt.add_argument("--out",type=Path,required=True,help="new JSON file")
        if role=="motion":
            opt.add_argument("--weights",type=Path,help="one local GCG1 .bytes profile")
        if role=="story":
            opt.add_argument("--port",type=int,help="explicitly probe 127.0.0.1 on this port")
            opt.add_argument("--model",help="local model ID, required with --port")
            opt.add_argument("--timeout-ms",type=int,help="per request at the selected endpoint, default 3500")
    a=p.parse_args()
    if a.role=="story":
        if (a.model is None)!=(a.port is None):
            p.error("specify both --model and --port or neither")
        if a.model is not None and (not MODEL.fullmatch(a.model) or any(s in a.model for s in (":/","//",".."))
                                    or not 1<=a.port<=65535):
            p.error("invalid model ID or loopback port")
        if a.timeout_ms is not None and (a.port is None or not 1<=a.timeout_ms<=15000):
            p.error("--timeout-ms requires a provider and a value in 1..15000")
        if a.timeout_ms is None:
            a.timeout_ms=3500
    if a.out.exists() or not a.out.parent.is_dir():
        p.error("choose a new output file in an existing directory")
    stats={"format":"gamecue-swap-v1","role":a.role,"host":"dotnet","passed":False,"engineRun":False}
    start=time.monotonic()
    try:
        raw_manifest=(HERE/"SHA256SUMS.txt").read_bytes()
        stats["kitManifestSha256"]=digest(raw_manifest)
        manifest=dict(line.split("  ",1)[::-1] for line in raw_manifest.decode().splitlines())
        checked_source(manifest,"check_swap.py")
        with TemporaryDirectory(prefix="gamecue-swap-") as raw:
            tmp=Path(raw)
            kit=tmp/"kit"
            if a.role=="story" and a.port is None:
                stats.update(origin="loopback fixture only",inference=False,qualityScored=False,
                             scope="local protocol fixture only")
                tool=shutil.which("dotnet")
                if not tool:
                    raise ValueError("This check needs the .NET 10 SDK.")
                stage_replay(manifest,a.role,kit)
                path=tmp/"protocol.json"
                run([sys.executable,"-I","-B","-S",kit/"local_story/check.py",
                     "--kit",kit,"--dotnet",tool,"--out",path],tmp,step="LocalStory fixture")
                checks=json.loads(path.read_bytes())
                stats.update(checks=checks["runtimes"]["dotnet"], passed=True)
            elif a.role=="reader":
                stats.update(origin="development replay",scope="bundled reader on development cases only")
                stage_replay(manifest,a.role,kit)
                path=tmp/"sequences.json"
                run([sys.executable,"-I","-B","-S",kit/"turns/sequences.py",
                     "--kit",kit,"--out",path],tmp,step="Bundled reader replay")
                checks=json.loads(path.read_bytes())
                stats.update(payload=checks["payload"],episodes=checks["unique"],
                             checks=checks["hosts"]["dotnet"],passed=True)
            else:
                compiled(a,tmp,stats,manifest)
    except (ValueError, OSError, KeyError, subprocess.SubprocessError) as error:
        stats.update(passed=False,error=str(error))
    stats["wallSeconds"]=round(time.monotonic()-start,3)
    if a.role=="story" and a.port and stats["passed"]:
        choices = [r["choice"] for r in stats["decisions"]]
        stats["allStill"] = all(c=="still" for c in choices)
        print("Responses", ", ".join(choices), "(three synthetic cues, unscored)")
    if a.role=="motion" and a.weights and stats["passed"]:
        print("Samples differing from embedded:",stats["changedSamples"],"of",stats["samples"])
        if stats["sameAsEmbedded"]:
            print("The supplied profile is identical to the embedded profile.")
        elif not stats["changedSamples"]:
            print("Different profile bytes, identical output on these inputs.")
    with a.out.open("x",encoding="utf8",newline="\n") as fp:
        json.dump(stats,fp,ensure_ascii=False,indent=2,sort_keys=True)
        fp.write("\n")
    print(a.role, "pass" if stats["passed"] else "fail", stats.get("scope",""), stats.get("error",""), a.out)
    return 0 if stats["passed"] else 1


if __name__=="__main__":
    sys.exit(cli())
