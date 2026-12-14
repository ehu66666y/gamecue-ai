"""Check the fixed grammar in both native readers, in isolated temporary projects."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from proof import HERE, audit, check, lanes
from cases import inputs


def expose(source, name):
    # Only visibility and class names change in the temporary C# copies.
    for key in ("static readonly Regex[]", "static bool Hit(", "static int Ordinal(",
                "static string Axis(", "static string Policy("):
        check(source.count(key) == 1, f"Review C# signature {key}")
        source = source.replace(key, "internal " + key)
    return source.replace("CommandLanguage", name)


def compare_engines(cases, net, gd):
    # Diagnostics only. Native regex semantics are checked against each host's own
    # original regex. An existing host difference must not be called a lane miss.
    keys = [("G", s) for s in cases["guard"]]
    for text in cases["public"]:
        keys.append(("G", text))
        keys.extend(("P", (text, frame, offer)) for frame in (1, 2) for offer in ("", "lift"))
    differences = {"G": [], "P": []}
    for (kind, case), a, b in zip(keys, *(p.read_text(encoding="utf-8").splitlines() for p in (net, gd)), strict=True):
        check(a.startswith(kind + " ") and b.startswith(kind + " "), "Trace alignment")
        if a != b:
            differences[kind].append((case, a[2:], b[2:]))
    print(f"EXISTING_HOST_DIFFERENCES guard_texts={len(differences['G'])} public_routes={len(differences['P'])}")
    for (text, frame, offer), a, b in differences["P"]:
        if frame == 2 and not offer:
            line = f"  {text!r} .NET={a} Godot={b}"
            charset = sys.stdout.encoding or "utf-8"
            print(line.encode(charset, errors="backslashreplace").decode(charset))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, required=True, help="Godot 4.8 executable")
    engine = parser.parse_args().engine.resolve(strict=True)
    if engine.is_dir() and engine.suffix == ".app":
        engine = engine / "Contents/MacOS/Godot"
    before, after, groups = audit()
    cases = inputs()
    scratch = lanes.ROOT / ".artifacts/coop09-index-audit"
    scratch.mkdir(parents=True, exist_ok=True)
    check(scratch.resolve() == scratch, "Expected a local scratch folder")
    with tempfile.TemporaryDirectory(dir=scratch) as temp:
        root = Path(temp)
        net, gd = root / "net", root / "gd"
        net.mkdir()
        (gd / "addons/gamecue_ai").mkdir(parents=True)
        if sys.platform == "win32":
            binaries = [engine]
            if engine.name.endswith("_console.exe"):
                binaries.append(engine.with_name(engine.name.replace("_console.exe", ".exe")))
            for exe in binaries:
                shutil.copyfile(exe, root / exe.name)
            engine = root / engine.name
            (root / "_sc_").touch()
        for name in ("rules.gd", "interaction.gd"):
            shutil.copyfile(lanes.GD.parent / name, gd / "addons/gamecue_ai" / name)
        for name in ("GameCue.cs", "InteractionSession.cs"):
            shutil.copyfile(lanes.CS.parent / name, net / name)
        # Compile the unchanged immutable context without unrelated host sessions.
        scoped = (lanes.CS.parent / "ScopedTurns.cs").read_text(encoding="utf-8")
        end = scoped.index("\n    }", scoped.index("public sealed class TurnContext")) + len("\n    }")
        (net / "Context.cs").write_text(scoped[:end] + "\n}\n", encoding="utf-8")
        for label, files in [("Legacy", before), ("Narrow", after)]:
            (net / (label + ".cs")).write_text(expose(files[True], label), encoding="utf-8")
            (gd / (label.lower() + ".gd")).write_text(files[False], encoding="utf-8")
        shutil.copyfile(HERE / "Check.cs", net / "Check.cs")
        shutil.copyfile(HERE / "check.gd", gd / "check.gd")
        (gd / "inputs.json").write_text(json.dumps(cases, ensure_ascii=False), encoding="utf-8")
        (gd / "project.godot").write_text('config_version=5\n[application]\nconfig/name="LanesAudit"\n')
        project = net / "Audit.csproj"
        project.write_text("""<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <OutputType>Exe</OutputType>
    <LangVersion>8.0</LangVersion>
    <ImplicitUsings>disable</ImplicitUsings>
    <Nullable>disable</Nullable>
  </PropertyGroup>
</Project>""", encoding="utf-8")
        env = dict(os.environ, DOTNET_CLI_HOME=temp, DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_NOLOGO="1",
                   DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1", DOTNET_GENERATE_ASPNET_CERTIFICATE="false",
                   NUGET_PACKAGES=str(root / "packages"), XDG_CONFIG_HOME=temp, XDG_DATA_HOME=temp, XDG_CACHE_HOME=temp)

        def run(*cmd, marker=""):
            result = subprocess.run(cmd, cwd=root, env=env, capture_output=True, timeout=60, text=True,
                                    encoding="utf-8", errors="replace")
            log = result.stdout + result.stderr
            check(result.returncode == 0 and "ERROR:" not in log and marker in log, log[-2200:])
            if marker:
                output = next(x for x in log.splitlines() if x.startswith(marker))
                check(f"strings={sum(map(len, cases.values()))} " in output and
                      f"lanes={sum(map(len, groups))} public_routes={4 * len(cases['public'])}" in output,
                      "Incomplete native replay")
                print(output)

        run("dotnet", "restore", project, "--configfile", lanes.ROOT / "NuGet.Config", "--disable-build-servers")
        run("dotnet", "build", project, "--configuration", "Release", "--no-restore", "--disable-build-servers",
            "-p:UseSharedCompilation=false")
        run("dotnet", net / "bin/Release/net10.0/Audit.dll", gd / "inputs.json", net / "observed.txt", marker="LANES_CS_OK")
        run(engine, "--headless", "--path", gd, "--log-file", root / "check.log",
            "--script", "res://check.gd", "--quit-after", "1", marker="LANES_GD_OK")
        compare_engines(cases, net / "observed.txt", gd / "observed.txt")


if __name__ == "__main__":
    main()
