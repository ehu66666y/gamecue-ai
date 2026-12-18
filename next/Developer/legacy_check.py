"""Run the Standard and Scoped receipt checks against local DevKit C# sources."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import field

TEST_ID = "a4b99110f17038fdb7bbfd26698a4ed6d93ad2e44b1f191e3947ebd0262c18ad"
PROJECT = """<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <OutputType>Exe</OutputType>
    <Nullable>disable</Nullable>
    <ImplicitUsings>disable</ImplicitUsings>
    <UseAppHost>false</UseAppHost>
    <UseSharedCompilation>false</UseSharedCompilation>
    <NuGetAudit>false</NuGetAudit>
  </PropertyGroup>
</Project>
"""


def check(kit, work):
    files = {p.name: p.read_bytes() for p in (kit / "CSharp/Runtime").glob("*.cs")}
    tests = (HERE / "checks/legacy_check.cs").read_bytes()
    field.require(field.pin(tests) == TEST_ID, "changed test driver")
    (work / "NuGet.Config").write_text(
        "<configuration><packageSources><clear/></packageSources></configuration>", encoding="utf8")
    for name, data in files.items():
        (work / Path(name).name).write_bytes(data)
    (work / "legacy_check.cs").write_bytes(tests)
    (work / "Legacy.csproj").write_text(PROJECT, encoding="utf8")
    env = dict(os.environ, DOTNET_NOLOGO="1", DOTNET_CLI_TELEMETRY_OPTOUT="1",
               DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1", DOTNET_GENERATE_ASPNET_CERTIFICATE="false")
    for name in ("DOTNET_CLI_HOME", "TEMP", "TMP", "TMPDIR", "NUGET_PACKAGES",
                 "HOME", "APPDATA", "LOCALAPPDATA", "USERPROFILE"):
        env[name] = str(work)

    def dotnet(*args):
        proc = subprocess.run(["dotnet", *args], cwd=work, env=env, timeout=120,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        print(proc.stdout.decode("utf-8-sig", "replace").strip())
        if proc.returncode:
            raise SystemExit(proc.returncode)

    dotnet("build", "Legacy.csproj", "-c", "Release", "--disable-build-servers", "-v:q",
           "-p:RestoreConfigFile=" + str(work / "NuGet.Config"))
    dotnet("bin/Release/net10.0/Legacy.dll")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    with field.checked_kit(HERE / "DevKit") as reader, tempfile.TemporaryDirectory(prefix="gamecue-revoke-") as path:
        check(Path(reader.__file__).parent, Path(path))


if __name__ == "__main__":
    main()
