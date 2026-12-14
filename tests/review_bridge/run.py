"""Build an isolated game host, then exercise it against a fresh published review process."""

import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import queue
import re
import secrets
import shutil
import socket
import subprocess
import tempfile
import threading

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = Path("packages/com.lsm.gameai/Runtime")
TEST = Path("tests/review_bridge")
BROKER = Path("src/LSM.GameAI.Review")
QWEN = "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"
FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def environment(work):
    keep = {"PATH", "SYSTEMROOT", "WINDIR", "PROGRAMFILES", "PROGRAMFILES(X86)", "PROGRAMDATA",
            "LANG", "DOTNET_ROOT"}
    env = {key: value for key, value in os.environ.items() if key.upper() in keep}
    home = work / "home"
    home.mkdir(exist_ok=True)
    for key in ("HOME", "USERPROFILE", "TEMP", "TMP", "TMPDIR", "LOCALAPPDATA", "APPDATA",
                "XDG_DATA_HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME", "DOTNET_CLI_HOME", "NUGET_PACKAGES"):
        env[key] = str(home)
    env.update(DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1", DOTNET_NOLOGO="1")
    return env


def build(work, *args):
    subprocess.run(args, cwd=work, env=environment(work), check=True, creationflags=FLAGS, timeout=120)


def copy(work, relative):
    target = work / relative
    target.parent.mkdir(exist_ok=True, parents=True)
    shutil.copyfile(ROOT / relative, target)


def prepare(work, supplied):
    for name in ("Directory.Build.props", "NuGet.Config", "global.json", "src/LSM.GameAI/LSM.GameAI.csproj",
                 TEST / "GameAI.Review.Bridge.csproj", TEST / "Program.cs"):
        copy(work, name)
    for file in sorted((ROOT / RUNTIME).rglob("*.cs")):
        copy(work, file.relative_to(ROOT))
    host = work / "review-host"
    if supplied:
        host.mkdir()
        for suffix in (".dll", ".runtimeconfig.json", ".deps.json"):
            shutil.copyfile(supplied / ("LSM.GameAI.Review" + suffix), host / ("LSM.GameAI.Review" + suffix))
    else:
        for file in sorted((ROOT / BROKER).iterdir()):
            if file.is_file() and file.suffix in {".csproj", ".cs", ".txt"}:
                copy(work, file.relative_to(ROOT))
        build(work, "dotnet", "restore", BROKER, "--configfile", "NuGet.Config")
        build(work, "dotnet", "publish", BROKER, "--no-restore", "-c", "Release", "--no-self-contained",
              "-p:UseAppHost=false", "-o", host)
    build(work, "dotnet", "restore", TEST, "--configfile", "NuGet.Config")
    build(work, "dotnet", "build", TEST, "--no-restore", "-c", "Release")
    return host / "LSM.GameAI.Review.dll"


def mono(work, editor):
    data = editor.resolve(strict=True).parent / "Data"
    net = data / "NetStandard"
    compiler = [data / "NetCoreRuntime/dotnet.exe", data / "DotNetSdkRoslyn/csc.dll",
                "-nologo", "-noconfig", "-nostdlib", "-langversion:8.0", "-warnaserror+",
                "-define:UNITY_2022_3_OR_NEWER;UNITY_2021_3_OR_NEWER;UNITY_STANDALONE_WIN",
                "-r:" + str(net / "ref/2.1.0/netstandard.dll")]
    compiler += ["-r:" + str(dll) for dll in sorted((net / "compat/2.1.0/shims/netfx").glob("*.dll"))]
    build(work, *compiler, "-target:library", "-out:LSM.GameAI.dll", *sorted((work / RUNTIME).rglob("*.cs")))
    build(work, *compiler, "-target:exe", "-out:Bridge.exe", "-r:LSM.GameAI.dll", TEST / "Program.cs")
    return [data / "MonoBleedingEdge/bin/mono.exe", work / "Bridge.exe"]


def godot(work, engine):
    # No editor scan, native plugin, model import, or writes to the checkout's Godot project.
    for name in ("review_client", "review_wire", "review_coordinator", "review_plan", "perception", "interaction",
                 "command_language", "live_commands", "rules"):
        copy(work, f"godot/addons/gamecue_ai/{name}.gd")
    copy(work, "godot/tests/review_bridge.gd")
    project = work / "godot"
    (project / "project.godot").write_text(
        'config_version=5\n\n[application]\nconfig/name="Review bridge"\n', encoding="utf-8")
    return [engine.resolve(strict=True), "--headless", "--path", project, "--script", "res://tests/review_bridge.gd"]


def verify_output(output, token):
    text = output.decode("utf-8", errors="replace")
    if any(value in text for value in (token, "rack.17", "rack.42", "umbrella", "伞")):
        raise RuntimeError("A process emitted a test capability or a private field")
    return text


@contextmanager
def broker(work, dll, options, native):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]
    token = secrets.token_hex(32)
    config = {"TOKEN": token, "PORT": str(port)}
    if native:
        config.update(ENABLED="1", PROVIDER="local", BUDGET_MS="10000", THREADS="2",
                      NATIVE_DIR=str(options.native_dir.resolve(strict=True)),
                      GGUF=str(options.gguf.resolve(strict=True)), GGUF_SHA256=QWEN)
    env = environment(work)
    env.update({"GAMECUE_REVIEW_" + k: v for k, v in config.items()})
    with subprocess.Popen(["dotnet", dll], cwd=dll.parent, env=env, creationflags=FLAGS, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT) as child:
        try:
            ready = queue.Queue()
            threading.Thread(target=lambda: ready.put(child.stdout.readline()), daemon=True).start()
            provider = "Gguf" if native else "Disabled"
            expected = f"GameCue review | 127.0.0.1:{port} | {provider} | bearer required"
            line = verify_output(ready.get(timeout=30), token).strip()
            if line != expected or child.poll() is not None:
                raise RuntimeError(f"Unexpected broker startup for {provider}: {line[:120]}")
            yield str(port), token
        finally:
            if child.poll() is None:
                child.terminate()
            try:
                output, _ = child.communicate(timeout=8)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()
                raise
            verify_output(output, token)


def exercise(work, dll, options, name, command, native):
    mode = "native" if native else "disabled"
    with broker(work, dll, options, native) as (port, token):
        env = dict(environment(work), GAMECUE_BRIDGE_PORT=port, GAMECUE_BRIDGE_TOKEN=token, GAMECUE_BRIDGE_MODE=mode)
        run = subprocess.run(command, cwd=work, env=env, creationflags=FLAGS, stdin=subprocess.DEVNULL,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=85)
        log = verify_output(run.stdout, token)
        counts = "queries=6 guards=6 effects=2" if native else "queries=1 guards=0 effects=0"
        trace = "clarify,c2-succeeded,c1-succeeded,c2-stale,c2-failed,cancel-replay" if native else "disabled"
        marker = re.findall(rf"^GAMECUE_REVIEW_BRIDGE mode={mode} {counts} checks=[1-9]\d* trace={trace}$",
                            log.replace("\r", ""), re.M)
        if run.returncode or len(marker) != 1 or "ERROR:" in log or "FAIL:" in log:
            raise RuntimeError(f"{name} {mode} failed\n{log[-1800:]}")
        print(name, marker[0], flush=True)
        fields = dict(entry.split("=", 1) for entry in marker[0].split()[1:])
        return {"runtime": name, "mode": fields["mode"], "trace": fields["trace"].split(","),
                **{k: int(fields[k]) for k in ("checks", "queries", "guards", "effects")}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--broker", type=Path, help="Existing published review-host/ directory")
    parser.add_argument("--editor", type=Path, help="Locate the compiler and Mono beside Unity.exe, never start it")
    parser.add_argument("--godot", type=Path, help="Godot 4.8 console executable")
    parser.add_argument("--native", action="store_true", help="Also run the Win64 CPU Qwen test")
    parser.add_argument("--native-dir", type=Path, default=ROOT / ".artifacts/unity-native-0.8.0/Assets/Plugins/x86_64")
    parser.add_argument("--gguf", type=Path, default=ROOT / ".artifacts/vendor/qwen2.5-0.5b-instruct-q4_k_m.gguf")
    options = parser.parse_args()
    base = ROOT / ".artifacts/bridge08"
    base.mkdir(exist_ok=True, parents=True)
    work = Path(tempfile.mkdtemp(prefix="run-", dir=base))
    print(f"Isolated build: {work}", flush=True)
    dll = prepare(work, options.broker)
    clients = {".NET": ["dotnet", work / TEST / "bin/Release/net10.0/GameAI.Review.Bridge.dll"]}
    if options.editor:
        clients["Unity Mono"] = mono(work, options.editor)
    if options.godot:
        clients["Godot"] = godot(work, options.godot)
    runs = []
    for name, command in clients.items():
        runs.append(exercise(work, dll, options, name, command, False))
        if options.native:
            runs.append(exercise(work, dll, options, name, command, True))
    evidence = {"broker_sha256": hashlib.sha256(dll.read_bytes()).hexdigest(), "runs": runs}
    if options.native:
        evidence["verified_gguf_sha256"] = QWEN
    report = work / "results.json"
    report.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(f"Verified results: {report}")


if __name__ == "__main__":
    main()
