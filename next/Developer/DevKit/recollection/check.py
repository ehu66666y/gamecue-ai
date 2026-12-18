"""Replay authored recollection receipts offline. A native worker is a separate opt-in."""
import argparse
import json
import os
import shutil
import subprocess
import sys
import threading
from base64 import b64decode
from hashlib import file_digest, sha256
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "tests"))
from scenarios import STRESS, scenarios

WORKER = "5762f14f6b56dea77043cc6dc40983cd87a1bbf78a5993b0fec6aae5b9096ef2"
MODEL = "qwen2.5-0.5b-instruct-q4_k_m.gguf"


def digest(path):
    with path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def environment(root):
    return dict(os.environ, TEMP=str(root), TMP=str(root), APPDATA=str(root),
                DOTNET_CLI_HOME=str(root), DOTNET_CLI_TELEMETRY_OPTOUT="1",
                DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1", DOTNET_GENERATE_ASPNET_CERTIFICATE="false",
                DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", NUGET_PACKAGES=str(root / "packages"))


def run(root, command):
    result = subprocess.run(command, cwd=root, env=environment(root), timeout=120,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log = result.stdout.decode("utf8", "replace").lstrip("\ufeff")
    if result.returncode or "ERROR:" in log or "leaked at exit" in log:
        raise RuntimeError(log[-3200:])
    return log


def build(root, host, tool, sources):
    gd = host == "godot"
    folder = root / ("addons/gamecue_reader" if gd else "Runtime")
    folder.mkdir(parents=True)
    for source in sources:
        shutil.copyfile(source, folder / source.name)
    script = "recollection_checks.gd" if gd else "RecollectionChecks.cs"
    shutil.copyfile(HERE / "tests" / script, root / script)
    if gd:
        (root / "project.godot").write_text('config_version=5\n[application]\nconfig/name="Recollection"\n', "utf8")
        return [tool, "--headless", "--path", root, "--log-file", root / "engine.log",
                "--quit-after", "3", "--script", "res://" + script, "--"]
    if host == "unity_mono":
        data = (tool if tool.is_dir() else tool.parent) / "Data"
        net = data / "NetStandard"
        compiler = [data / "NetCoreRuntime/dotnet.exe", data / "DotNetSdkRoslyn/csc.dll",
                    "-nologo", "-noconfig", "-nostdlib", "-langversion:8.0", "-warnaserror+",
                    "-r:" + str(net / "ref/2.1.0/netstandard.dll")]
        compiler += ["-r:" + str(f) for f in sorted((net / "compat/2.1.0/shims/netfx").glob("*.dll"))]
        run(root, [*compiler, "-target:library", "-out:Story.dll", *sorted(folder.glob("*.cs"))])
        run(root, [*compiler, "-target:exe", "-out:Checks.exe", "-r:Story.dll", script])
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


def verify(root, host, tool, sources, calls, probes):
    command = build(root, host, tool, sources)
    script, results = root / "calls.tsv", root / "results.txt"
    script.write_text("".join(row + "\n" for row, _ in calls), "utf8", newline="\n")
    log = run(root, [*command, script, results])
    lines = results.read_text("utf8").splitlines()
    marker = f"RECOLLECTION_OK {len(calls)}"
    if len(lines) != len(calls) or log.splitlines().count(marker) != 1:
        raise RuntimeError("Incomplete run\n" + log[-1200:])
    decoded = []
    sizes = {"prompt":0, "trends":0}
    for i, (line, (call, expected)) in enumerate(zip(lines, calls), 1):
        value = b64decode(line, validate=True).decode()
        if isinstance(expected, tuple):
            expected = decoded[expected[1]]
        if not value.startswith(".") or (expected is not None and value[1:] != expected):
            raise ValueError(f"{host} row {i} {call[:90]} expected {str(expected)[:240]} got {value[1:241]}")
        decoded.append(value[1:])
        key = call.split("\t", 1)[0]
        if key in sizes:
            size = len(value[1:].encode("ascii"))
            if size > 4096:
                raise ValueError(f"{key} exceeded 4096 bytes")
            sizes[key] = max(sizes[key], size)
    trace = sha256("\n".join(lines).encode()).hexdigest()
    print(host, marker, trace, flush=True)
    if host == "godot":
        version = next(line.split()[2] for line in log.splitlines() if line.startswith("Godot Engine "))
    elif host == "unity_mono":
        version = run(root, [command[0], "--version"]).splitlines()[0].split()[4]
    else:
        version = run(root, [tool, "--version"]).strip()
    return trace, {key:decoded[index] for key, index in probes.items()}, sizes, version


def probe(root, folder, prompts, expected):
    # Only a pinned local worker receives these previously verified synthetic prompts.
    exe = folder / "StoryWorker.exe"
    if digest(exe) != expected:
        raise ValueError("Worker SHA-256 mismatch")
    model_hash = digest(folder / "assets" / MODEL)
    rows = {}
    with subprocess.Popen([exe, str(os.getpid())], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          cwd=root, env=environment(root)) as child:
        timeout = threading.Timer(60, child.kill)
        timeout.start()
        try:
            if child.stdout.readline(80) != b"ready\n":
                raise RuntimeError("Worker did not start")
            for key, prompt in prompts.items():
                if key == "instructions":
                    continue
                job = len(rows) + 1
                count = len(json.loads(prompt)["choices"])
                request = f"{job}\t{count}\t5000\t{prompts['instructions']}\t{prompt}\n"
                child.stdin.write(request.encode("ascii"))
                child.stdin.flush()
                wire = child.stdout.readline(80)
                allowed = {f'{job}\t{{"choice":{i}}}\n'.encode():i for i in range(count + 1)}
                if wire not in allowed:
                    raise RuntimeError("Missing or invalid worker reply")
                rows[key] = allowed[wire]
            child.stdin.write(b"stop\n")
            child.stdin.flush()
            if child.wait(timeout=5) != 0:
                raise RuntimeError("Worker did not close cleanly")
        finally:
            timeout.cancel()
            if child.poll() is None:
                child.kill()
    print("Native choices", rows)
    return {"transport":"native_pipe", "decision_clock_days":8, "prior_receipts_per_nonempty_case":24,
            "worker_sha256":expected, "model":MODEL, "model_sha256":model_hash,
            "input_sha256":sha256(json.dumps(prompts, sort_keys=True).encode()).hexdigest(),
            "choices":rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("engine", "editor", "dotnet", "worker", "kit", "scratch", "out"):
        parser.add_argument("--" + arg, type=Path)
    parser.add_argument("--expected-sha256", default=WORKER)
    args = parser.parse_args()
    if not any((args.engine, args.editor, args.dotnet)):
        parser.error("supply at least one of --engine, --editor or --dotnet")
    if args.out and args.out.exists():
        parser.error("use a fresh output file")
    if args.scratch:
        args.scratch.mkdir(parents=True, exist_ok=True)
    calls, probes, invalid = scenarios()
    sources = {}
    for ext, story, local in (("cs", "StoryAdvisor.cs", "GestureRecollection.cs"),
                               ("gd", "story_advisor.gd", "gesture_recollection.gd")):
        if args.kit or not (HERE / "runtime").is_dir():
            folder = (args.kit or HERE.parent) / ("CSharp/Runtime" if ext == "cs" else "Godot/addons/gamecue_reader")
            sources[ext] = [folder / story, folder / local]
        else:
            sources[ext] = [HERE.parent / "story/runtime" / story, HERE / "runtime" / local]
    hosts, checked, versions = {}, {}, {}
    report = {"calls_per_host":len(calls), "session_receipts":STRESS, "malformed_save_pairs":invalid,
              "host_versions":versions, "trace_sha256":hosts, "runtime_sha256":checked}
    for label, tool, ext in (("godot", args.engine, "gd"), ("unity_mono", args.editor, "cs"),
                             ("dotnet", args.dotnet, "cs")):
        if not tool:
            continue
        files = sources[ext]
        checked.update({source.name:digest(source) for source in files})
        with TemporaryDirectory(dir=args.scratch, prefix="recollection-") as tmp:
            hosts[label], inputs, sizes, versions[label] = verify(
                Path(tmp).resolve(), label, tool.resolve(strict=True), files, calls, probes)
    if len(set(hosts.values())) != 1:
        raise RuntimeError("Cross-host trace mismatch")
    report["largest_tested_bytes"] = sizes
    if args.worker:
        with TemporaryDirectory(dir=args.scratch, prefix="recollection-") as tmp:
            report["cpu"] = probe(Path(tmp).resolve(), args.worker.resolve(strict=True), inputs,
                                  args.expected_sha256.lower())
    if args.out:
        with args.out.open("x", encoding="utf8", newline="\n") as f:
            json.dump(report, f, indent=2)
            f.write("\n")


if __name__ == "__main__":
    main()
