"""Switch individual guard indexing off and back on, keeping decisions and all data fixed."""
import argparse
import csv
from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from materialize import capture, check, digest, encode, variant
from contrast import cases, failures
from study import dataset


def distribution(ticks, hz):
    values = sorted(ticks)
    return {str(q): round(values[(len(ticks)*q + 99)//100 - 1]*1e6/hz, 3) for q in (50,95,99)}


def collect():
    data = {"worlds":[],"turns":[]}
    partitions = {}
    for group in ("ag","h","controls"):
        if group == "controls":
            sub, _ = cases()
            n = len(sub["turns"])
        else:
            sub,n = dataset(argparse.Namespace(data=group,holdout=None))
        begin = len(data["turns"])
        data["worlds"].extend({**w,"id":group+"_"+w["id"]} for w in sub["worlds"])
        data["turns"].extend([[group+"_"+t[0],*t[1:]] for t in sub["turns"]])
        partitions[group] = (begin,n,len(sub["turns"]))
    return data, partitions


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--engine",type=Path)
    p.add_argument("--editor",type=Path)
    p.add_argument("--binary",type=Path,default=capture.ART/"speech.bin")
    p.add_argument("--out",type=Path,required=True)
    args = p.parse_args()
    hosts = ["dotnet"]+(["godot"] if args.engine else [])+(["unity"] if args.editor else [])
    data, parts = collect()
    inputs = encode(data)
    args.out.mkdir(exist_ok=False,parents=True)
    capture.ART.mkdir(parents=True,exist_ok=True)
    previous = {}
    summary = {"model":digest(args.binary),"inputs":sha256(inputs).hexdigest(),"parts":parts,"runs":{}}
    with TemporaryDirectory(dir=capture.ART) as tmp:
        work = Path(tmp)
        jobs = {}
        for mode in ("all","indexed"):
            with variant(work/("code_"+mode),indexed=mode=="indexed"):
                dest = work/mode
                dest.mkdir()
                batch = capture.prepare(dest,args.engine,args.editor,args.binary,inputs,hosts,["pair"])
                for (host,_),job in batch.items():
                    jobs[host,mode] = job
        # Alternate AB / BA. Each invocation starts a new process. Compare all six fields.
        for mode in ("all","indexed","indexed","all"):
            for host in hosts:
                directory,cmd,_ = jobs[host,mode]
                tag = host+"-"+mode
                runs = summary["runs"].setdefault(tag,[])
                log = args.out/(tag+"-"+str(len(runs)+1)+".csv")
                stats = capture.record(directory,cmd,log,host,data["turns"])
                # The drivers create a new file exclusively on each run.
                raw = directory/("godot.json" if host=="godot" else "unity.json")
                raw.rename(directory/(log.stem+".json"))
                with log.open("r",encoding="utf8") as f:
                    rows = list(csv.reader(f))[1:]
                decisions = [r[1:7] for r in rows]
                difference = sum(a!=b for a,b in zip(previous.setdefault(host,decisions),decisions,strict=True))
                cross = sum(a!=b for a,b in zip(previous["dotnet"],decisions,strict=True))
                first = parts["controls"][0]
                errs = list(failures(rows[first:],*cases()))
                runs.append({"decisionDigest":sha256(encode(decisions)).hexdigest(),
                    "changed":difference,"cross":cross,"failedControls":len(errs),**stats,
                    "microseconds":{k:distribution([int(r[-1]) for r in rows[i:i+n]],stats["frequency"])
                                    for k,(i,n,_) in parts.items()}})
                print(tag,len(rows),"changed",difference,"cross",cross,"failed controls",len(errs),
                      "AG p95",runs[-1]["microseconds"]["ag"]["95"],flush=True)
    capture.write(args.out/"equality.json",summary)
    check(all(r["changed"]==r["cross"]==r["failedControls"]==0 for runs in summary["runs"].values() for r in runs),
          "decision mismatch in equality.json")


if __name__=="__main__":
    main()
