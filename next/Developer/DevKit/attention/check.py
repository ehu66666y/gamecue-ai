"""Check reaction hints and the two-character archive desk against an unpacked kit."""
import argparse
import csv
from hashlib import sha256
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
TESTS = [("attention_checks.gd","AttentionChecks.cs","ATTENTION_OK 128",128),
         ("archive_desk.gd","ArchiveDesk.cs","ARCHIVE_OK 192",192)]


def check(command, root, marker=""):
    result=subprocess.run(command,cwd=root,timeout=150,stderr=subprocess.STDOUT,stdout=subprocess.PIPE,
        env=dict(os.environ,TEMP=str(root),TMP=str(root),DOTNET_CLI_HOME=str(root),
                 DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1",
                 DOTNET_GENERATE_ASPNET_CERTIFICATE="false",DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false",
                 NUGET_PACKAGES=str(root/"packages")))
    text=result.stdout.decode("utf8","replace")
    if result.returncode or "ERROR:" in text or "leaked at exit" in text or marker not in text:
        raise RuntimeError(f"error in {Path(command[0]).name}\n"+text[-2200:])
    if not marker:
        return ""
    hits=re.findall(re.escape(marker)+r"(?: [0-9]+)?(?![0-9])",text)
    if len(hits)!=1:
        raise ValueError("missing or duplicate completion marker")
    return hits[0]


def launch(host,kit,test,scratch,tool):
    gd,sharp,marker,total=test
    with TemporaryDirectory(prefix="gamecue-attention-",dir=scratch) as tmp:
        root=Path(tmp).resolve()
        output=root/"trace.csv"
        if host=="godot":
            shutil.copytree(kit/"Godot/addons",root/"addons")
            shutil.copyfile(kit/"attention/tests"/gd,root/gd)
            (root/"project.godot").write_text('config_version=5\n[application]\nconfig/name="Room"\n',"utf8")
            command=[tool,"--headless","--path",root,"--log-file",root/"log.txt","--script","res://"+gd,"--"]
        else:
            shutil.copytree(kit/"CSharp/Runtime",root/"Runtime")
            shutil.copyfile(kit/"attention/tests"/sharp,root/sharp)
            if host=="unity_mono":
                from run import compile_mono
                command=compile_mono(tool,root,sharp)
            else:
                for name in ("Probe.csproj","NuGet.Config"):
                    shutil.copyfile(kit/"probes"/name,root/name)
                opts=["-p:ImportDirectoryBuildProps=false","-p:ImportDirectoryBuildTargets=false",
                      "-p:UseSharedCompilation=false"]
                check([tool,"restore","Probe.csproj","--configfile","NuGet.Config",*opts],root)
                check([tool,"build","Probe.csproj","--no-restore","-c","Release","-warnaserror",*opts],root)
                command=[tool,root/"bin/Release/net10.0/Probe.dll"]
        printed=check([*command,output],root,marker)
        lines=output.read_text("utf8").splitlines()
        if len(lines)!=total+1 or len(set(lines))!=total+1:
            raise ValueError("incomplete trace")
        print(host,printed)
        return printed,lines


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--kit",type=Path,default=HERE.parent)
    for name in ("engine","editor","dotnet","scratch","out"):
        p.add_argument("--"+name,type=Path)
    args=p.parse_args()
    kit=args.kit.resolve()
    if not (args.engine or args.editor or args.dotnet):
        p.error("supply at least one of --engine, --editor or --dotnet")
    if args.out and args.out.exists():
        p.error("choose an unused output")
    sys.path.insert(0,str(kit))
    report={"manifest":sha256((kit/"SHA256SUMS.txt").read_bytes()).hexdigest(),"tests":{}}
    for test in TESTS:
        rows=None
        hosts=[]
        for label,tool in (("godot",args.engine),("unity_mono",args.editor),("dotnet",args.dotnet)):
            if not tool:
                continue
            observed=launch(label,kit,test,args.scratch,tool.resolve(strict=True))
            if rows is not None and observed!=rows:
                raise ValueError(f"parity failure {label}, {test[0]}")
            rows=observed
            hosts.append(label)
        records=list(csv.DictReader(rows[1]))
        if test[3]==128:
            if any(r["expired"]!="1" or r["replay"]!="0" or r["tied"]!="ask" or
                   (r["recall"]=="1")!=(r["source"]=="1") for r in records):
                raise ValueError("reaction mismatch")
        else:
            if any(int(r["effects"])>1 or (r["verified"]=="1")!=(r["case"] in ("commit","duplicate","reobserve"))
                   for r in records):
                raise ValueError("shared inventory mismatch")
        report["tests"][test[0]]={"hosts":hosts,"checks":rows[0],"csv":rows[1]}
    if args.out:
        with args.out.open("x",encoding="utf8",newline="\n") as fp:
            json.dump(report,fp,sort_keys=True,indent=2)
            fp.write("\n")


if __name__=="__main__":
    main()
