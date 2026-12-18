"""Only run on request with the host's trusted SDK, scripts and comparator."""

import os
from pathlib import Path
import shutil
from struct import pack
import subprocess
import tempfile

import tide

ROOT = Path(__file__).resolve().parent


def fixtures():
    for scene in tide.HELD:
        for source, target, _ in tide.sequence(scene, shocks=True):
            yield source, target
    # Every source and observation mask pair, including tied large deviations.
    for source in range(1, 16):
        for target in range(16):
            yield (tide.capture(source, [(1024, 0, 1024, 0)] * 4),
                   tide.capture(target, [(-1024, 0, -1024, 0)] * 4))


def corrupt(fit):
    yield fit[:-1]
    yield fit + b"\0"
    yield fit[:10] + bytes([fit[10] ^ 1]) + fit[11:]
    for offset, payload in ((0, b"BAD1"), (4, b"\0\0"), (4, pack("<H", 2001)),
                            (6, pack("<h", -8193)), (6, bytes(16)), (22, bytes(16))):
        bad = fit[:offset] + payload + fit[offset + len(payload):-4]
        yield bad + pack("<I", tide.checksum(bad))


def write_cases(folder, models):
    def raw(view):
        return ",".join(map(str, view.packed())) or "-"

    count = 0
    for name, model in models.items():
        (folder / f"{name}.bin").write_bytes(model.binary())
        with (folder / f"{name}.tsv").open("w", encoding="ascii", newline="\n") as out:
            for x, y in fixtures():
                answer = "/".join(map(str, model.resolve(x, y)))
                out.write(f"{x.mask}\t{raw(x)}\t{y.mask}\t{raw(y)}\t{answer}\n")
                count += 1
    for i, bad in enumerate(corrupt(models["learned"].binary())):
        (folder / f"reject{i}.bin").write_bytes(bad)
    return count


def call(folder, *argv, expect=None):
    env = os.environ.copy()
    env.update(DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_NOLOGO="1",
               DOTNET_PROCESSOR_COUNT="1", DOTNET_CLI_HOME=str(folder),
               DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1", NUGET_PACKAGES=str(folder / "pkgs"),
               APPDATA=str(folder), LOCALAPPDATA=str(folder), XDG_DATA_HOME=str(folder),
               XDG_CACHE_HOME=str(folder), XDG_CONFIG_HOME=str(folder),
               TMPDIR=str(folder), TMP=str(folder), TEMP=str(folder))
    try:
        proc = subprocess.run(argv, cwd=folder, env=env, stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              encoding="utf-8", errors="replace", timeout=60)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"replay exceeded 60s in {argv[0]}") from exc
    if (proc.returncode or "ERROR:" in proc.stdout or
            (expect is not None and f"TIDE_OK {expect}" not in proc.stdout.splitlines())):
        raise RuntimeError(f"replay failed in {argv[0]}\n{proc.stdout[-2400:]}")


def run_hosts(args, models):
    results = {}
    with tempfile.TemporaryDirectory(prefix="tide-", dir=args.scratch) as scratch:
        folder = Path(scratch).resolve()
        count = write_cases(folder, models)
        if args.dotnet:
            dotnet = args.dotnet.resolve(strict=True)
            library = folder / "Lib"
            library.mkdir()
            shutil.copyfile(args.forecast / "ObservationForecast.cs", library / "ObservationForecast.cs")
            shutil.copyfile(ROOT / "runtime/TideProbe.cs", library / "TideProbe.cs")
            shutil.copyfile(ROOT / "tests/Replay.cs", folder / "Replay.cs")
            (folder / "NuGet.Config").write_text(
                "<configuration><packageSources><clear/></packageSources></configuration>",
                encoding="ascii")
            (library / "Lib.csproj").write_text(
                '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup>'
                '<TargetFramework>netstandard2.1</TargetFramework><LangVersion>8.0</LangVersion>'
                '</PropertyGroup></Project>', encoding="ascii")
            (folder / "Replay.csproj").write_text(
                '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType>'
                '<TargetFramework>net10.0</TargetFramework><EnableDefaultItems>false</EnableDefaultItems>'
                '</PropertyGroup><ItemGroup><Compile Include="Replay.cs"/>'
                '<ProjectReference Include="Lib/Lib.csproj"/></ItemGroup></Project>', encoding="ascii")
            call(folder, dotnet, "build", "Replay.csproj", "--disable-build-servers", "-m:1",
                 "-p:UseSharedCompilation=false", "-p:NuGetAudit=false", "-p:ImportDirectoryBuildProps=false",
                 "-p:ImportDirectoryBuildTargets=false", "--configfile", "NuGet.Config")
            call(folder, dotnet, "bin/Debug/net10.0/Replay.dll", expect=count)
            results["dotnet"] = count
        if args.godot:
            engine = args.godot.resolve(strict=True)
            shutil.copyfile(args.forecast / "observation_forecast.gd", folder / "observation_forecast.gd")
            shutil.copyfile(ROOT / "runtime/tide_probe.gd", folder / "tide_probe.gd")
            shutil.copyfile(ROOT / "tests/replay.gd", folder / "replay.gd")
            (folder / "project.godot").write_text('config_version=5\n[threading]\nworker_pool/max_threads=1\n',
                                                 encoding="ascii")
            call(folder, engine, "--headless", "--single-threaded-scene", "--path", str(folder),
                 "--log-file", str(folder / "engine.log"), "--script", "res://replay.gd", expect=count)
            results["godot"] = count
    return results
