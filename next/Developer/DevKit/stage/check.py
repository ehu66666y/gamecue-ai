"""Replay the real offline model through both host languages and probe its failure modes."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import zipfile

HERE = Path(__file__).resolve().parent
TESTS = HERE / "tests"
PORTABLE = not (HERE / "runtime").is_dir()
if PORTABLE:
    QWEN = "qwen2.5-0.5b-instruct-q4_k_m.gguf"
    WORKER = "StoryWorker.exe"
    LOCK = json.loads((HERE / "sources.json").read_bytes())
    VENDOR = None
    ART = Path.cwd() / "stage-checks"

    def digest(path):
        with path.open("rb") as f:
            return hashlib.file_digest(f,"sha256").hexdigest()
else:
    sys.path.insert(0, str(HERE))
    from build import LOCK, QWEN, ROOT, VENDOR, WORKER, digest
    ART = ROOT / ".artifacts/stage10"


def runtime(module, filename):
    if not PORTABLE:
        return HERE.parent / module / "runtime" / filename
    return HERE.parent / ("Godot/addons/gamecue_reader" if filename.endswith(".gd") else "CSharp/Runtime") / filename
HIDDEN = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def verify(folder, vendor, expected):
    manifest = json.loads((folder / "manifest.json").read_text("utf8"))
    exe_hash = digest(folder / WORKER)
    check(exe_hash == manifest["worker"] == (folder / "StoryWorker.sha256").read_text("ascii").strip(),
          "Worker hash mismatch")
    if expected:
        check(exe_hash == expected, "Unexpected executable")
    archive = "llama-cpu.zip"
    if PORTABLE:
        check(digest(folder / "manifest.json") == "1af40e8dd133bccdc8ac70c4604a5f67f63d109129d072499fa59939a0c8f8b7",
              "Requires the matching pinned GameCueStory directory")
    check({p.name for p in folder.iterdir()} == {WORKER, "StoryWorker.sha256", "manifest.json", "assets", "Licenses"},
          "Unexpected files in GameCueStory")
    check(manifest["model"] == LOCK[QWEN] and manifest["cpu_archive"] == LOCK[archive], "Source lock")
    assets = folder / "assets"
    check({path.name: digest(path) for path in assets.iterdir()} == manifest["assets"], "Asset mismatch")
    check(manifest["assets"][QWEN] == LOCK[QWEN]["sha256"], "Model lock")
    if vendor is not None:
        check(digest(vendor / archive) == LOCK[archive]["sha256"], "Unexpected CPU archive")
        with zipfile.ZipFile(vendor / archive) as z:
            for name, sha in manifest["assets"].items():
                if name == QWEN or name in ("msvcp140.dll", "vcruntime140.dll", "vcruntime140_1.dll"):
                    continue
                check(sha == hashlib.sha256(z.read(name)).hexdigest(), f"CPU library mismatch: {name}")
    return {"worker_sha256": exe_hash, "model_sha256": LOCK[QWEN]["sha256"],
            "llama_cpu_zip_sha256": LOCK[archive]["sha256"], "threads": 4,
            "verified_against": "CPU archive" if vendor is not None else "pinned Studio manifest"}


def native_checks(folder, root):
    """The first two runs use copies. The last owner exits while our input pipe stays open."""
    bad = root / "damaged"
    bad.mkdir()
    exe = bad / WORKER
    shutil.copyfile(folder / WORKER, exe)
    assets = bad / "assets"
    assets.mkdir()
    for name in (QWEN, "llama.dll"):
        for source in (folder / "assets").iterdir():
            dst = assets / source.name
            if source.name == name:
                dst.write_bytes(b"corrupt")
            elif not dst.exists():
                shutil.copyfile(source, dst)
        run = subprocess.run([exe, str(os.getpid())], input=b"", capture_output=True, timeout=15,
                             creationflags=HIDDEN)
        check(run.returncode == 1 and run.stdout == b"fail\tassets\n", "Accepted modified " + name)
        shutil.copyfile(folder / "assets" / name, assets / name)
    run = subprocess.run([folder / WORKER, str(os.getpid())], input=b"999\t9\t5000\tsystem\tprompt\n",
                         capture_output=True, timeout=20, creationflags=HIDDEN)
    check(run.returncode == 1 and run.stdout == b"ready\nfail\tprotocol\n", "Malformed frame accepted")
    with subprocess.Popen([sys.executable, "-c", "input()"], stdin=subprocess.PIPE, creationflags=HIDDEN) as owner:
        with subprocess.Popen([folder / WORKER, str(owner.pid)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, creationflags=HIDDEN) as child:
            try:
                check(child.stdout.readline() == b"ready\n", "Watchdog test could not start")
                child.stdin.write(b"1\t1\t30000\trole\t" + b"x" * 3000 + b"\n")
                child.stdin.flush()
                start = time.perf_counter_ns()
                owner.communicate(b"\n", timeout=3)
                check(child.wait(timeout=2) == 3, "Worker did not exit with its owner")
                gone_us = (time.perf_counter_ns() - start) // 1000
            finally:
                if child.poll() is None:
                    child.kill()
                if owner.poll() is None:
                    owner.kill()
    return dict(corrupt_model_rejected=True, corrupt_library_rejected=True, bad_frame_rejected=True,
                dead_owner_exit_us=gone_us)


def run(root, args):
    env = dict(os.environ, DOTNET_CLI_HOME=str(root), DOTNET_NOLOGO="1",
               DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_GENERATE_ASPNET_CERTIFICATE="false",
               DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1",
               NUGET_PACKAGES=str(root / "nuget"), TEMP=str(root), TMP=str(root), TMPDIR=str(root))
    with subprocess.Popen(args, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          creationflags=HIDDEN, env=env) as proc:
        try:
            raw, _ = proc.communicate(timeout=80)
        except subprocess.TimeoutExpired:
            proc.kill()
            raise
    text = raw.decode("utf-8-sig", "replace").lstrip("\ufeff")
    if proc.returncode or "ERROR:" in text or "instances leaked" in text:
        raise RuntimeError(f"{Path(args[0]).name} failed\n{text[-2400:]}")
    return text, proc.pid


def no_children(parent):
    # Inspect process names and owner IDs only. Concurrent workers from other hosts are unrelated.
    cmd = (f"Get-CimInstance Win32_Process -Filter \"Name='StoryWorker.exe' AND ParentProcessId={parent}\" "
           "-ErrorAction Stop | Select-Object -ExpandProperty ProcessId")
    result = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", cmd],
                            timeout=15, check=True, capture_output=True, creationflags=HIDDEN)
    check(not result.stdout.strip(), "StoryWorker process survived the host")


def host(root, folder, name, exe):
    here = root / name
    here.mkdir()
    shutil.copyfile(TESTS / "cases.tsv", here / "cases.tsv")
    if name == "godot":
        for source in (runtime("story","story_advisor.gd"), runtime("stage","story_worker.gd"), TESTS / "checks.gd"):
            shutil.copyfile(source, here / source.name)
        (here / "project.godot").write_text('config_version=5\n[application]\nconfig/name="Story test"\n', "utf8")
        return run(here, [exe, "--headless", "--path", here, "--script", "checks.gd", "--", folder])
    for source in (runtime("story","StoryAdvisor.cs"), runtime("stage","StoryWorker.cs"), TESTS / "StoryWorkerChecks.cs"):
        shutil.copyfile(source, here / source.name)
    if name == "unity_mono":
        data = exe.parent / "Data"
        net = data / "NetStandard"
        compiler = [data / "NetCoreRuntime/dotnet.exe", data / "DotNetSdkRoslyn/csc.dll", "-nologo", "-noconfig",
                    "-nostdlib", "-langversion:8.0", "-warnaserror+", "-define:UNITY_2022_3_OR_NEWER;UNITY_STANDALONE_WIN",
                    "-r:" + str(net / "ref/2.1.0/netstandard.dll")]
        compiler.extend("-r:" + str(path) for path in sorted((net / "compat/2.1.0/shims/netfx").glob("*.dll")))
        run(here, [*compiler, "-target:library", "-out:LSM.GameAI.dll", "StoryAdvisor.cs", "StoryWorker.cs"])
        run(here, [*compiler, "-target:exe", "-r:LSM.GameAI.dll", "-out:Checks.exe", "StoryWorkerChecks.cs"])
        return run(here, [data / "MonoBleedingEdge/bin/mono.exe", "Checks.exe", folder])
    (here / "NuGet.Config").write_text("<configuration><packageSources><clear/></packageSources></configuration>", "utf8")
    (here / "Story.csproj").write_text("""<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net10.0</TargetFramework>
    <LangVersion>8.0</LangVersion>
    <ImplicitUsings>disable</ImplicitUsings>
    <Nullable>disable</Nullable>
    <UseSharedCompilation>false</UseSharedCompilation>
  </PropertyGroup>
</Project>""", "utf8")
    isolated = ["-p:ImportDirectoryBuildProps=false", "-p:ImportDirectoryBuildTargets=false"]
    run(here, [exe, "restore", "Story.csproj", "--configfile", "NuGet.Config", *isolated])
    run(here, [exe, "build", "Story.csproj", "-c", "Release", "--no-restore", "-warnaserror", *isolated])
    return run(here, [exe, "bin/Release/net10.0/Story.dll", folder])


def summarize(text):
    with (TESTS / "cases.tsv").open(encoding="utf8", newline="") as f:
        cases = {fields[0]: int(fields[-1]) for fields in csv.reader(f, delimiter="\t")}
    rows, metrics, checks = {}, {}, 0
    for line in text.splitlines():
        if not line.startswith("STAGE\t"):
            continue
        _, kind, *fields = line.split("\t")
        if kind == "metric":
            metrics[fields[0]] = int(fields[1])
        elif kind == "case":
            name, choice, ms, submit, sha = fields
            check(name not in rows, "Duplicate result")
            rows[name] = dict(choice=int(choice), elapsed_ms=int(ms), submit_us=int(submit), prompt_sha256=sha)
        elif kind == "done":
            checks = int(fields[0])
    check(checks > 0 and list(rows) == list(cases), "Incomplete host run")
    held = [name for name in cases if name.startswith("held_")]
    misses = [name for name in held if rows[name]["choice"] != cases[name]]
    shifts = [name for name in ("dev_explain", "dev_clue") if rows[name]["choice"] != rows[name + "_after"]["choice"]]
    check({rows[name]["choice"] for name in held} == {0, 1}, "No held response variation")
    check(shifts, "No response changed with memory alone")
    metrics["peak_submit_us"] = max(row["submit_us"] for row in rows.values())
    metrics["first_ms"] = rows["dev_explain"]["elapsed_ms"]
    metrics["warm_median_ms"] = statistics.median(row["elapsed_ms"] for row in list(rows.values())[1:])
    for key in ("start_us", "cancel_us", "peak_poll_us", "peak_submit_us"):
        check(metrics[key] < 16667, f"Main-thread budget exceeded: {key}={metrics[key]}")
    for key in ("close_loading_us", "close_running_us", "cancel_ready_us"):
        check(metrics[key] < 1000000, f"Shutdown / cancellation stalled: {key}={metrics[key]}")
    return dict(checks=checks, metrics=metrics, no_surviving_child=True, held=len(held),
                held_misses=misses, history_changed=shifts, cases=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=ART / "GameCueStory")
    parser.add_argument("--vendor", type=Path, default=VENDOR)
    parser.add_argument("--expected-sha256")
    parser.add_argument("--engine", type=Path, required=True)
    parser.add_argument("--editor", type=Path, help="Unity 2022.3 Unity.exe, compiler and Mono only")
    parser.add_argument("--dotnet", default="dotnet")
    parser.add_argument("--output", type=Path, default=ART / "report.json")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("choose a new --output path")
    folder = args.folder.resolve(strict=True)
    report = dict(version=1, inputs=verify(folder, args.vendor, args.expected_sha256),
                  fixtures_sha256=digest(TESTS / "cases.tsv"), hosts={})
    ART.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ART) as temp:
        root = Path(temp)
        report["native"] = native_checks(folder, root)
        reference = None
        for name, exe in (("godot", args.engine), ("dotnet", args.dotnet), ("unity_mono", args.editor)):
            if not exe:
                continue
            text, parent = host(root, folder, name, exe.resolve(strict=True) if isinstance(exe, Path) else exe)
            no_children(parent)
            result = summarize(text)
            choices = [(k, v["choice"], v["prompt_sha256"]) for k, v in result["cases"].items()]
            check(reference is None or reference == choices, "Ports disagree on prompts or results")
            reference = choices
            report["hosts"][name] = result
            print(name, result["metrics"], "held misses", result["held_misses"], flush=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("xb") as f:
        f.write((json.dumps(report, indent=2) + "\n").encode())
    print("Verified", args.output)


if __name__ == "__main__":
    main()
