"""Run native drivers in fresh isolated workspaces. No editor, services or package restore."""
import hashlib
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import cases

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORK = ROOT / ".artifacts/senses08"
RESULT = ROOT / "benchmarks/results/2026-12-14-senses08"
GODOT = ROOT / ".artifacts/godot-4.8/Godot_v4.8-stable_win64_console.exe"
CS = [ROOT / "packages/com.lsm.gameai/Runtime" / name
      for name in ("Perception.cs", "InteractionSession.cs", "GameCue.cs")]
GD = [ROOT / "godot/addons/gamecue_ai" / name
      for name in ("perception.gd", "interaction.gd", "rules.gd")]
HOSTS = ("net", "mono", "godot")
PROJECT = b'config_version=5\n[application]\nconfig/name="Senses08"\n'
NETCFG = b'{"runtimeOptions":{"tfm":"net10.0","framework":{"name":"Microsoft.NETCore.App","version":"10.0.0"}}}\n'
FLAGS = ["-nologo", "-noconfig", "-nostdlib", "-langversion:8.0", "-warnaserror+", "-optimize+",
         "-deterministic+", "-target:exe"]


def file_hash(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def execute(args, work, env):
    task = subprocess.run(args, cwd=work, capture_output=True, timeout=180, env=env)
    output = (task.stdout + task.stderr).decode("utf-8-sig", "replace")
    if task.returncode or re.search(r"(?:SCRIPT ERROR|ERROR|WARNING):", output):
        raise RuntimeError(f"{Path(args[0]).name} exited {task.returncode}\n{output[-1600:]}")
    return output.strip()


def version(line, pattern):
    match = re.search(pattern, line)
    if not match:
        raise ValueError("Missing runtime or unexpected version")
    return match[1]


def cpu_name():
    # Deliberately omit machine name, account, serial numbers and installation paths.
    if sys.platform == "win32":
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
            name = winreg.QueryValueEx(key, "ProcessorNameString")[0]
            return " ".join(name.split())
    return platform.processor() or "unspecified"


def build(net, mono, godot, args, env):
    # Invoke both supplied Roslyn compilers directly, including only framework references.
    dotnet = Path(shutil.which(str(args.dotnet)) or args.dotnet).resolve(strict=True)
    sdk = version(execute([dotnet, "--version"], net, env), r"^(10\.\d+\.\d+)$")
    base = dotnet.parent
    csc = base / "sdk" / sdk / "Roslyn/bincore/csc.dll"
    packs = (base / "packs/Microsoft.NETCore.App.Ref").glob("10.0.*")
    ref = max((x for x in packs if re.fullmatch(r"10\.0\.\d+", x.name)),
              key=lambda p: int(p.name.split(".")[-1]))
    net_refs = sorted((ref / "ref/net10.0").glob("*.dll"))
    sources = ["Probe.cs", *(p.name for p in CS)]
    execute([dotnet, csc, *FLAGS, "-out:Probe.dll", *("-r:" + str(x) for x in net_refs), *sources], net, env)
    (net / "Probe.runtimeconfig.json").write_bytes(NETCFG)

    editor = args.editor.resolve(strict=True)
    data = editor.parent / "Data"
    host = data / "NetCoreRuntime/dotnet.exe"
    compiler = data / "DotNetSdkRoslyn/csc.dll"
    compat = data / "NetStandard"
    references = [compat / "ref/2.1.0/netstandard.dll", *sorted((compat / "compat/2.1.0/shims/netfx").glob("*.dll"))]
    execute([host, compiler, *FLAGS, "-define:UNITY_2022_3_OR_NEWER;UNITY_STANDALONE_WIN",
             "-out:Probe.exe", *("-r:" + str(x) for x in references), *sources], mono, env)
    mono_exe = data / "MonoBleedingEdge/bin/mono.exe"
    mono_version = version(execute([mono_exe, "--version"], mono, env), r"Mono JIT compiler version ([0-9.]+)")
    godot_exe = args.godot.resolve(strict=True)
    godot_version = version(execute([godot_exe, "--version"], godot, env), r"^(4\.8\.[a-zA-Z0-9.-]+)$")
    engine = godot_exe.with_name(godot_exe.name.replace("_console.exe", ".exe"))
    tools = {"dotnet": dotnet, "roslyn": csc, "mono": mono_exe, "unityHost": host,
             "unityCompiler": compiler, "godot": engine, "godotLauncher": godot_exe}
    info = {"sdk": sdk, "refPack": ref.name, "monoJit": mono_version, "godot": godot_version,
            "tools": {k: file_hash(path) for k, path in tools.items()}}
    return info, {"net": [dotnet, "Probe.dll"], "mono": [mono_exe, "Probe.exe"],
                  "godot": [godot_exe, "--headless", "--path", ".", "--log-file", str(godot / "run.log"),
                            "--script", "res://probe.gd", "--"]}


def measure(args, inputs, warm):
    WORK.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(dir=WORK, prefix="trial-"))
    print("Isolated work directory", work.relative_to(ROOT), flush=True)
    paths = {name: work / name for name in HOSTS}
    for name, folder in paths.items():
        folder.mkdir()
        for filename, body in inputs.items():
            (folder / filename).write_bytes(body)
        if name == "godot":
            (folder / "project.godot").write_bytes(PROJECT)
            shutil.copyfile(HERE / "probe.gd", folder / "probe.gd")
            addon = folder / "addons/gamecue_ai"
            addon.mkdir(parents=True)
            for src in GD:
                shutil.copyfile(src, addon / src.name)
        else:
            for src in [*CS, HERE / "Probe.cs"]:
                shutil.copyfile(src, folder / src.name)
    env = dict(os.environ, DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_CLI_HOME=str(work),
               DOTNET_NOLOGO="1", DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1")
    versions, commands = build(paths["net"], paths["mono"], paths["godot"], args, env)
    meta = {"system": platform.system(), "release": platform.release(), "architecture": platform.machine(),
            "cpu": cpu_name(), "osVersion": platform.version() if sys.platform == "win32" else platform.release(),
            "logicalCpus": os.cpu_count(), "python": sys.version.split()[0], "toolchain": versions,
            "processes": {}}
    data = {}
    for name in HOSTS:
        print("Running", name, flush=True)
        folder = paths[name]
        output = execute([*commands[name], str(warm)], folder, env)
        lines = re.findall(r"^SENSES08_OK (32|64) ([1-9][0-9]*) ([0-9.]+)\r?$", output, re.M)
        if len(lines) != 1:
            raise ValueError(f"Missing completion marker from {name}")
        bits, freq, runtime = lines[0]
        meta["processes"][name] = {"bits": int(bits), "timerHz": int(freq), "runtime": runtime}
        for part, cols in (("actors", cases.ACTOR_HEADER), ("batches", cases.BATCH_HEADER)):
            raw = (folder / (part + ".tsv")).read_bytes()
            data[f"{name}.{part}.tsv"] = cases.encode_rows([cols]) + raw
    return work, meta, data
