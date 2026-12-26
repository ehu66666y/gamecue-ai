"""Replay disclosed two-actor DialoguePort regressions with a trusted local Developer kit."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cases import cases


def save(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf8")


def stage(kit, folder, host):
    # Only select local runtime inputs. Never use paths from a manifest for I/O.
    hashes = {}
    for line in (kit / "SHA256SUMS.txt").read_text("utf8").splitlines():
        digest, name = line.split("  ", 1)
        hashes[name] = digest

    def copy(src, target):
        name = src.relative_to(kit).as_posix()
        raw = src.read_bytes()
        if sha256(raw).hexdigest() != hashes.get(name):
            raise ValueError("Missing or changed kit input: " + name)
        target.parent.mkdir(exist_ok=True, parents=True)
        target.write_bytes(raw)

    if host == "dotnet":
        for src in (kit / "CSharp/Runtime").glob("*.cs"):
            copy(src, folder / "Runtime" / src.name)
        copy(kit / "CSharp/Resources/GameCueLab.bytes", folder / "speech.bin")
        for name in ("NuGet.Config", "Probe.csproj"):
            copy(kit / "probes" / name, folder / name)
        (folder / "Reservations.cs").write_bytes((HERE / "Reservations.cs").read_bytes())
    else:
        for src in (kit / "Godot/addons").rglob("*.gd"):
            copy(src, folder / src.relative_to(kit / "Godot"))
        speech = "addons/gamecue_reader/speech.bin"
        copy(kit / "Godot" / speech, folder / speech)
        (folder / "reservations.gd").write_bytes((HERE / "reservations.gd").read_bytes())
        (folder / "project.godot").write_text(
            'config_version=5\n[application]\nconfig/name="GameCue Reservations"\n'
            '[debug]\nfile_logging/enable_file_logging=false\n', encoding="utf8")


def replay(folder, host, engine):
    private = folder / "private"
    private.mkdir()
    keep = {"PATH", "PATHEXT", "SYSTEMROOT", "WINDIR", "COMSPEC", "PROGRAMFILES",
            "PROGRAMFILES(X86)", "PROCESSOR_ARCHITECTURE", "DOTNET_ROOT", "LANG", "LC_ALL"}
    env = {k: v for k, v in os.environ.items() if k.upper() in keep}
    for key in ("HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "TMP", "TEMP", "TMPDIR",
                "DOTNET_CLI_HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_CACHE_HOME"):
        env[key] = str(private)
    env.update(DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1",
               DOTNET_GENERATE_ASPNET_CERTIFICATE="false", DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false")

    def run(name, cmd):
        log = folder / (name + ".log")
        with log.open("wb") as stream:
            proc = subprocess.run(cmd, cwd=folder, env=env, stdout=stream, stderr=subprocess.STDOUT,
                                  stdin=subprocess.DEVNULL, timeout=180)
        output = log.read_text("utf8", errors="replace")
        if proc.returncode or (host == "godot" and "ERROR:" in output):
            raise RuntimeError(f"{host} {name} failed. See {log}\n{output[-1800:]}")

    if host == "dotnet":
        flags = ["--disable-build-servers", "-p:ImportDirectoryBuildProps=false",
                 "-p:ImportDirectoryBuildTargets=false", "-p:ImportDirectoryPackagesProps=false"]
        run("restore", ["dotnet", "restore", "Probe.csproj", "--configfile", "NuGet.Config", *flags])
        run("build", ["dotnet", "build", "Probe.csproj", "--no-restore", "-c", "Release", *flags])
        run("probe", ["dotnet", "bin/Release/net10.0/Probe.dll"])
    else:
        run("probe", [engine, "--headless", "--path", folder, "--log-file", folder / "godot.log",
                      "--script", "res://reservations.gd"])
    return json.loads((folder / "trace.json").read_text("utf8"))


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--developer", type=Path, required=True)
    cli.add_argument("--host", choices=("dotnet", "godot", "both"), default="dotnet")
    cli.add_argument("--engine", type=Path, help="Local Godot 4.8 console executable")
    cli.add_argument("--record", type=Path, required=True, help="New directory for this run")
    args = cli.parse_args()
    hosts = ("dotnet", "godot") if args.host == "both" else (args.host,)
    if "godot" in hosts and not args.engine:
        cli.error("--engine is required for Godot")
    kit = (args.developer / "DevKit").resolve(strict=True)
    engine = args.engine.resolve(strict=True) if "godot" in hosts else None
    root = args.record.resolve()
    root.mkdir(parents=True)
    plans, answers = cases()
    save(root / "expected.json", answers)
    failed = False
    for host in hosts:
        folder = root / host
        folder.mkdir()
        save(folder / "plans.json", plans)
        stage(kit, folder, host)
        trace = replay(folder, host, engine)
        if trace.keys() != plans.keys():
            raise ValueError(f"Incomplete or unexpected cases in {host}")
        problems = {}
        for name, expected in answers.items():
            for i, (want, got) in enumerate(zip(expected, trace[name], strict=True)):
                if want != got:
                    problems.setdefault(name, []).append(dict(index=i, step=plans[name]["steps"][i],
                                                               expected=want, observed=got))
        save(root / (host + "-report.json"), dict(cases=len(plans), failures=problems))
        print(host, f"{len(plans) - len(problems)}/{len(plans)} passed", *problems)
        failed |= bool(problems)
    if failed:
        raise SystemExit("Reservation regressions detected. See the per-host reports.")


if __name__ == "__main__":
    main()
