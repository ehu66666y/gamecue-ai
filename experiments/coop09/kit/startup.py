"""Repeat the disclosed J prompts to isolate scene loading, optional rehearsal, and first Ask."""
import argparse
from collections import defaultdict
import csv
from hashlib import sha256
import importlib.util
from pathlib import Path
from statistics import median
import sys
from tempfile import TemporaryDirectory
import zipfile

HERE = Path(__file__).resolve().parent
DATA = HERE.parent/"reference/holdout"
ORDER = (False,True,True,False,True,False,False,True)
HOSTS = ("dotnet","godot","unity")
sys.dont_write_bytecode = True
sys.path.insert(0,str(DATA))
import project
from scope import read, check, capture, encode


def files_digest(bundle):
    return sha256(encode({k:sha256(v).hexdigest() for k,v in bundle.items()
                        if k.endswith((".cs",".gd",".bin",".bytes",".py",".csproj",".asmdef"))})).hexdigest()


def payload():
    questions = DATA/"questions"
    raw,turns = capture.corpus(questions)
    worlds = project.project(raw,turns)
    _,cases = project.observe.inputs(worlds,turns)
    check(sha256(encode(cases)).hexdigest()==read(DATA/"adapter.json")["publicDigest"],"input drift")
    return cases


def reference(host):
    path=DATA/"predictions"/f"{host}-declared.csv"
    check(sha256(path.read_bytes()).hexdigest()==read(DATA/"predictions/capture.json")["runs"][path.name]["sha256"],"trace drift")
    with path.open(encoding="utf8") as f:
        rows = list(csv.reader(f))[1:]
    return [row[1:7] for row in rows]


def rounded(v):
    return round(v,3)


def analyze(raw):
    summary={}
    for host in HOSTS:
        ref=reference(host)
        rows=raw[host]
        check(tuple(x["prewarm"] for x in rows)==ORDER,"incomplete or reordered trial")
        groups=defaultdict(list)
        for x in rows:
            check(x["host"]==host, "runtime identity mismatch")
            hz=x["frequency"]
            check(type(hz) is int and hz>0 and x["setupTicks"]>0 and
                  (x["warmTicks"]>0 if x["prewarm"] else x["warmTicks"]==0),"clock")
            check(x["receipt"]==sha256(encode(ref)).hexdigest(),"decision drift")
            ticks=x["ticks"]
            check(len(ticks)==len(ref)==1792 and all(type(v) is int and v>=0 for v in ticks),"tick count")
            def us(t):
                return rounded(t*1e6/hz)
            groups["warm" if x["prewarm"] else "cold"].append({
                "setup":us(x["setupTicks"]),"rehearsal":us(x["warmTicks"]),"first":us(ticks[0]),
                "setupThroughFirst":us(x["setupTicks"]+x["warmTicks"]+ticks[0]),
                "primaryP95":us(sorted(ticks[:256])[243]),
                "laterP95":us(sorted(ticks[1:256])[242])})
        summary[host]={}
        for group,trials in groups.items():
            summary[host][group]={"trials":trials,"median":{k:rounded(median([x[k] for x in trials])) for k in trials[0]}}
    return summary


def study(opts):
    check(opts.kit and opts.engine and opts.editor and opts.out,"need --kit --engine --editor --out")
    opts.out.mkdir(parents=True,exist_ok=False)
    raw={host:[] for host in HOSTS}
    with TemporaryDirectory() as tmp:
        base=Path(tmp)
        # Only run packages built from this checkout. No externally provided code is executed.
        sys.path.insert(0,str(HERE))
        import build
        with zipfile.ZipFile(opts.kit) as z:
            bundle=build.assemble(z.read("CSharp/Resources/GameCueLab.bytes"))
            check(sha256(bundle["CSharp/Resources/GameCueLab.bytes"]).hexdigest()==read(capture.LOCK)["modelDigest"],"model drift")
            check(set(z.namelist())==set(bundle) and len(z.namelist())==len(bundle),"package membership")
            for k,v in bundle.items():
                check(z.read(k)==v,"file mismatch "+k)
                dest=base/k
                dest.parent.mkdir(parents=True,exist_ok=True)
                dest.write_bytes(v)
        handle=importlib.util.spec_from_file_location("probe",base/"run.py")
        probe=importlib.util.module_from_spec(handle)
        handle.loader.exec_module(probe)
        cases=payload()
        raw["code"]=files_digest(bundle)
        raw["withoutModel"]=files_digest(build.assemble(b""))
        raw["data"]=sha256(encode(cases)).hexdigest()
        raw["archive"]=sha256(opts.kit.read_bytes()).hexdigest()
        for n,warm in enumerate(ORDER,1):
            for host in HOSTS:
                result=probe.launch(host,{**cases,"prewarm":warm},opts.engine,opts.editor)
                rows=result.pop("rows")
                decisions=[[r["route"],r["verb"],r["target"],r["reason"],str(int(r["hasToken"])),str(int(r["canConfirm"]))] for r in rows]
                check(decisions==reference(host),"decision changes")
                raw[host].append({**result,"prewarm":warm,"ticks":[int(r["ticks"]) for r in rows],
                                 "receipt":sha256(encode(decisions)).hexdigest()})
                print(n,host,"warm" if warm else "cold",len(rows),flush=True)
    capture.write(opts.out/"raw.json",raw)
    return raw


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine",type=Path)
    parser.add_argument("--editor",type=Path)
    parser.add_argument("--kit",type=Path)
    parser.add_argument("--out",type=Path)
    parser.add_argument("--check",action="store_true")
    opts=parser.parse_args()
    if opts.check:
        base=HERE/"startup"
        raw=read(base/"raw.json")
        check(raw["data"]==sha256(encode(payload())).hexdigest(),"data drift")
        result=analyze(raw)
        check(encode(result)==(base/"summary.json").read_bytes(),"timing summary drift")
        sys.path.insert(0,str(HERE))
        import build
        check(files_digest(build.assemble(b""))==raw["withoutModel"],"kit source drift")
        print("STARTUP_OK 24 fresh processes, 43008 recorded decisions checked, timing arithmetic checked")
    else:
        raw=study(opts)
        result=analyze(raw)
        capture.write(opts.out/"summary.json",result)
        for host in HOSTS:
            for k,v in result[host].items():
                print(host,k,v["median"])


if __name__=="__main__":
    main()
