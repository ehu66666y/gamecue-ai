"""Build the cooperative consumer and compare scripted results across installed engines."""
import argparse
import csv
from hashlib import sha256
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SDK = ROOT / "packages/com.lsm.gameai/Runtime"
PORTABLE = ("claims/ClaimBoard.cs", "claims/ClaimRoom.cs", "evidence/ClueJournal.cs", "budget/ObservationBudget.cs",
            "budget/bursts/BurstBudget.cs")
EXPECTED = "62c92f3099582c265ee6308b9cd1b8c176c685241e20cbd09154089dd7b28bbb"


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def run(cmd, cwd=ROOT, marker=None):
    result = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=180,
                            env={**os.environ, "DOTNET_CLI_TELEMETRY_OPTOUT": "1"})
    text = result.stdout.decode("utf-8", "replace")
    if result.returncode or "ERROR:" in text or (marker and marker not in text):
        raise RuntimeError(f"Failed {Path(cmd[0]).name}\n{text[-2200:]}")
    return text


def unity_commands(editor):
    data = editor.resolve(strict=True).parent / "Data"
    net = data/"NetStandard"
    compiler = [data/"NetCoreRuntime/dotnet.exe", data/"DotNetSdkRoslyn/csc.dll", "-nologo", "-noconfig",
                "-nostdlib", "-langversion:8.0", "-warnaserror+", "-define:UNITY_2022_3_OR_NEWER;UNITY_STANDALONE_WIN",
                "-r:"+str(net/"ref/2.1.0/netstandard.dll")]
    compiler.extend("-r:"+str(f) for f in sorted((net/"compat/2.1.0/shims/netfx").glob("*.dll")))
    return compiler, data/"MonoBleedingEdge/bin/mono.exe"


def managed(editor, dest):
    csc, mono = unity_commands(editor)
    run([*csc, "-target:library", "-out:LSM.GameAI.dll", *sorted(SDK.rglob("*.cs"))], dest)
    run([*csc, "-target:library", "-out:LSM.GameAI.Cooperation.dll", "-r:LSM.GameAI.dll",
         *(HERE/p for p in PORTABLE)], dest)
    run([*csc, "-target:exe", "-r:LSM.GameAI.dll", "-r:LSM.GameAI.Cooperation.dll",
         "-out:ArchiveDesk.exe", HERE/"testbeds/ArchiveDesk.cs"], dest)
    run([mono, dest/"ArchiveDesk.exe", dest/"unity.csv"],dest,"ARCHIVE_OK 192")


def exercise(engine, dest):
    workspace=dest/"consumer"
    workspace.mkdir()
    (workspace/"project.godot").write_bytes(b'config_version=5\n[application]\nconfig/name="Archive"\n')
    for folder in ("claims","evidence","budget","testbeds"):
        (workspace/folder).mkdir()
        for source in (HERE/folder).glob("*.gd"):
            shutil.copyfile(source,workspace/folder/source.name)
    shutil.copytree(ROOT/"godot/addons/gamecue_ai",workspace/"addons/gamecue_ai")
    run([engine.resolve(), "--headless", "--path", workspace, "--script", "res://testbeds/archive_desk.gd",
         "--",dest/"godot.csv"],workspace,"ARCHIVE_OK 192")


def audit(path):
    data=path.read_text("utf8")
    rows=list(csv.DictReader(data.splitlines()))
    check(len(rows)==192 and len({(r["case"],r["reverse"],r["favored"],r["zh"]) for r in rows})==192, "coverage")
    check(len({r["case"] for r in rows})==24, "missing scenario")
    success={"commit","duplicate","reobserve"}
    for row in rows:
        name=row["case"]
        check(int(row["effects"])==int(name in success or name=="lost_ack"),"effect count "+name)
        check(int(row["verified"])==int(name in success), "verification "+name)
        check(int(row["granted"])==int(name!="missed_round"),"arbitration "+name)
        check(int(row["began"])==int(name not in ("deny_confirmation","stop_before_award","missed_round","before_start")),
              "confirm "+name)
    digest=sha256(data.encode("ascii")).hexdigest()
    check(digest==EXPECTED, "trace changed "+digest)
    print(f"{path.stem}: {len(rows)} schedules, 32 host attempts, 24 acknowledged, 8 unknown, {digest}")
    return data


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--engine",type=Path,help="Godot 4.8 console executable")
    p.add_argument("--editor",type=Path,help="Unity 2022.3 Windows editor path for the bundled compiler and Mono only")
    p.add_argument("--out",type=Path,help="New directory to retain validated normalized CSVs")
    args=p.parse_args()
    cache=ROOT/".artifacts"
    cache.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=cache) as tmp:
        dest=Path(tmp).resolve()
        project=HERE/"testbeds/ArchiveDesk.csproj"
        run(["dotnet","restore",project,"--configfile",ROOT/"NuGet.Config"])
        run(["dotnet","build",project,"--no-restore","-c","Release"])
        run(["dotnet",HERE/"testbeds/bin/Release/net10.0/ArchiveDesk.dll",dest/"dotnet.csv"],marker="ARCHIVE_OK 192")
        if args.editor:
            managed(args.editor,dest)
        if args.engine:
            exercise(args.engine,dest)
        traces={f.name:audit(f) for f in sorted(dest.glob("*.csv"))}
        check(len(traces)==1+bool(args.editor)+bool(args.engine) and len(set(traces.values()))==1, "missing/divergent results")
        if args.out:
            args.out.mkdir(parents=True,exist_ok=False)
            for name,raw in traces.items():
                (args.out/name).write_bytes(raw.encode("ascii"))


if __name__=="__main__":
    main()
