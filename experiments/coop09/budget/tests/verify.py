"""Build the C# 8 library and replay the reference model in Godot. No package feeds."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, required=True, help="Godot 4.8 executable")
    engine = parser.parse_args().engine.resolve(strict=True)
    area = ROOT / ".artifacts" / "coop09-budget"
    area.mkdir(parents=True, exist_ok=True)
    if area.resolve() != area:
        raise RuntimeError("Expected a local scratch directory")
    with tempfile.TemporaryDirectory(dir=area, prefix="verify-") as work:
        base = Path(work)
        gd, lib, tests = (base / name for name in ("gd", "library", "tests"))
        for path in (gd, lib, tests):
            path.mkdir()
        if engine.name.endswith("_console.exe"):
            for binary in (engine, engine.with_name(engine.name.replace("_console.exe", ".exe"))):
                shutil.copyfile(binary, base / binary.name)
            engine = base / engine.name
            (base / "_sc_").touch()
        env = dict(os.environ, DOTNET_CLI_HOME=work, DOTNET_CLI_TELEMETRY_OPTOUT="1",
                   DOTNET_GENERATE_ASPNET_CERTIFICATE="false", DOTNET_NOLOGO="1",
                   DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1", NUGET_PACKAGES=str(base / "packages"),
                   XDG_CONFIG_HOME=work, XDG_DATA_HOME=work, XDG_CACHE_HOME=work)

        def run(*command, marker=""):
            proc = subprocess.run(command, cwd=base, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                  text=True, encoding="utf-8", errors="replace", timeout=90)
            if proc.returncode or marker not in proc.stdout or "ERROR:" in proc.stdout:
                raise RuntimeError(proc.stdout)
            if marker:
                print(next(line for line in proc.stdout.splitlines() if marker in line))

        for project, target, extra in ((lib, "netstandard2.1", ""), (tests, "net10.0", """
  <PropertyGroup><OutputType>Exe</OutputType></PropertyGroup>
  <ItemGroup><ProjectReference Include="../library/library.csproj" /></ItemGroup>""")):
            (project / f"{project.name}.csproj").write_text(f"""<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>{target}</TargetFramework>
    <LangVersion>8.0</LangVersion>
    <ImplicitUsings>disable</ImplicitUsings>
    <Nullable>disable</Nullable>
  </PropertyGroup>{extra}
</Project>""", encoding="utf-8")
        shutil.copyfile(HERE.parent / "ObservationBudget.cs", lib / "ObservationBudget.cs")
        shutil.copyfile(HERE / "BudgetTests.cs", tests / "BudgetTests.cs")
        shutil.copyfile(HERE.parent / "observation_budget.gd", gd / "observation_budget.gd")
        shutil.copyfile(HERE / "budget_tests.gd", gd / "budget_tests.gd")
        (gd / "project.godot").write_text('config_version=5\n[application]\nconfig/name="ObservationBudgetTests"\n')
        project = tests / "tests.csproj"
        run("dotnet", "restore", project, "--configfile", ROOT / "NuGet.Config", "--disable-build-servers")
        run("dotnet", "build", project, "-c", "Release", "--no-restore",
            "--disable-build-servers", "-p:UseSharedCompilation=false")
        run("dotnet", tests / "bin/Release/net10.0/tests.dll", gd / "cases.txt", marker="BUDGET_CS_OK")
        run(engine, "--headless", "--path", gd, "--log-file", base / "tests.log",
            "--script", "res://budget_tests.gd", "--quit-after", "1", marker="BUDGET_GD_OK")


if __name__ == "__main__":
    main()
