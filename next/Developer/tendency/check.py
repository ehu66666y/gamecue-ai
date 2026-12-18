"""Offline host parity and lifecycle tests. Only in-memory story replies are used."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
TESTS = HERE / "tests"
sys.path.insert(0, str(TESTS))
from fixtures import fixtures

RUNTIME = (("GestureWeights", "gesture_weights"), ("GesturePlayer", "gesture_player"),
           ("StoryAdvisor", "story_advisor"), ("GestureRecollection", "gesture_recollection"),
           ("StoryWorker", "story_worker"), ("LocalStoryWire", "local_story_wire"))


def copy_files(folder, kit, direction, gd):
    if gd:
        runtime = kit / "Godot/addons/gamecue_reader"
        names = [b + ".gd" for a,b in RUNTIME]
        helper, facade, test = "gesture_tendency.gd","gesture_direction.gd","tendency_checks.gd"
    else:
        runtime = kit / "CSharp/Runtime"
        names = [a + ".cs" for a,b in RUNTIME]
        helper, facade, test = "GestureTendency.cs","GestureDirection.cs","TendencyChecks.cs"
    for name in names:
        shutil.copyfile(runtime / name, folder / name)
    shutil.copyfile(direction / facade, folder / facade)
    shutil.copyfile(HERE / "runtime" / helper, folder / helper)
    shutil.copyfile(TESTS / test, folder / test)


def run(folder, args, env, marker=None):
    p = subprocess.run(args, cwd=folder, env=env, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, timeout=60, encoding="utf8", errors="replace")
    if p.returncode or ("ERROR:" in p.stdout) or (marker and marker not in p.stdout):
        raise RuntimeError(f"{args[0]} failed\n{p.stdout[-3000:]}")


def test(params, gd):
    with tempfile.TemporaryDirectory(prefix="tendency-",dir=params.scratch) as tmp:
        folder = Path(tmp).resolve()
        copy_files(folder, params.kit, params.direction, gd)
        inputs, targets = zip(*fixtures())
        (folder/"cases.tsv").write_bytes(("\n".join(inputs)+"\n").encode("utf8"))
        env = dict(os.environ, DOTNET_PROCESSOR_COUNT="2", DOTNET_NOLOGO="1",
                   DOTNET_CLI_TELEMETRY_OPTOUT="1", MSBUILDDISABLENODEREUSE="1",
                   DOTNET_CLI_DO_NOT_USE_MSBUILD_SERVER="1", DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1",
                   ImportDirectoryBuildProps="false", ImportDirectoryBuildTargets="false",
                   DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="true")
        for key in ("APPDATA","LOCALAPPDATA","TMP","TEMP","DOTNET_CLI_HOME"):
            child = folder / key
            child.mkdir()
            env[key] = str(child)
        if gd:
            (folder/"project.godot").write_text('config_version=5\n[application]\nconfig/name="TendencyTests"\n',
                                                encoding="utf8")
            command = [params.engine.resolve(strict=True),"--headless","--path",folder,
                       "--log-file",folder/"check.log","--script","res://tendency_checks.gd"]
        else:
            (folder/"NuGet.Config").write_text(
                '<configuration><packageSources><clear/></packageSources></configuration>',encoding="ascii")
            (folder/"Tests.csproj").write_text(
                '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net10.0</TargetFramework>'
                '<OutputType>Exe</OutputType><LangVersion>8.0</LangVersion><UseSharedCompilation>false</UseSharedCompilation>'
                '<ImplicitUsings>disable</ImplicitUsings><Nullable>disable</Nullable>'
                '<TreatWarningsAsErrors>true</TreatWarningsAsErrors></PropertyGroup></Project>',encoding="ascii")
            run(folder,["dotnet","restore","Tests.csproj","--configfile","NuGet.Config"],env)
            run(folder,["dotnet","build","Tests.csproj","--no-restore","-c","Release","--disable-build-servers"],env)
            command = ["dotnet",folder/"bin/Release/net10.0/Tests.dll"]
        run(folder,command,env,"TENDENCY_OK")
        rows = (folder/"out.txt").read_text("utf-8-sig").splitlines()
        for i,(seen,expected) in enumerate(zip(rows,targets,strict=True)):
            if seen != expected:
                raise ValueError(f"case {i}: {inputs[i]!r}, expected {expected}, got {seen}")
        digest = sha256("\n".join(rows).encode("utf8")).hexdigest()
        prompts = (folder/"prompts.txt").read_text("utf-8-sig").splitlines()
        elapsed = int((folder/"us.txt").read_text("ascii"))
        print("Godot" if gd else ".NET",len(rows),digest,"worker lifecycle OK",
              "mean selection us", round(elapsed/2048,3),flush=True)
        return digest, prompts


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--kit",type=Path,default=HERE.parent/"DevKit")
    cli.add_argument("--direction",type=Path,default=HERE.parent/"direction/runtime")
    cli.add_argument("--engine",type=Path)
    cli.add_argument("--scratch",type=Path,default=HERE)
    cli.add_argument("--godot-only",action="store_true")
    params = cli.parse_args()
    if params.godot_only and params.engine is None:
        cli.error("--godot-only needs --engine")
    cs = None if params.godot_only else test(params, False)
    if params.engine:
        gd = test(params, True)
        if cs and cs != gd:
            raise ValueError("Cross-host disagreement")


if __name__=="__main__":
    main()
