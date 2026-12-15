"""Optional matched warm/cold measurements. Leaves the first, unprimed field receipt unchanged."""
import argparse
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import field

ORDER = "ABBABAAB"


def summarize(jobs):
    field.require("".join(j["arm"] for j in jobs)==ORDER, "unexpected run order")
    result={}
    for arm in "AB":
        group=[j for j in jobs if j["arm"]==arm]
        metrics=[]
        for r in group:
            field.require((r["warmTicks"]>0)==(arm=="B") and r["frequency"]>0
                          and r["ticks"] and all(t>=0 for t in r["ticks"]),"warmup trace")
            dist=field.distribution({"frequency":r["frequency"],"setupTicks":r["setupTicks"],
                                     "rows":[{"ticks":t} for t in r["ticks"]]})
            dist["warmUs"]=r["warmTicks"]*1e6/r["frequency"]
            dist["totalUs"]=(r["setupTicks"]+r["warmTicks"]+sum(r["ticks"]))*1e6/r["frequency"]
            metrics.append(dist)
        result[arm]={k:round(median(d[k] for d in metrics),4) for k in metrics[0]}
    return result


def check(record, public, receipt):
    field.require(record["identity"]==field.identity() and record["public"]==field.pin(field.encode(public))
                  and record["receipt"]==field.pin(field.encode(receipt)) and record["order"]==ORDER and
                  receipt["public"]==record["public"], "wrong receipt, public questions or kit")
    field.require(set(public["hosts"])==set(record["hosts"])==set(receipt["traces"]), "host list")
    for host, result in record["hosts"].items():
        answers=field.validate(receipt["traces"][host],host,public)
        field.require(all(run["answers"]==field.pin(field.encode(answers)) and len(run["ticks"])==len(answers)
                          for run in result["runs"]), "request count or decision drift")
        field.require(result["medians"]==summarize(result["runs"]), "warmup arithmetic")
        print(host, "median per-run P95 us", *(result["medians"][a]["p95Us"] for a in "AB"),
              "init warmup us", result["medians"]["B"]["warmUs"])


def compare(reader, public, receipt, engine, editor):
    field.require(all(public[k]==v for k,v in field.identity().items()),"kit identity")
    payload, labels=reader.dataset(public["scene"])
    field.require(not any(labels) and receipt["public"]==field.pin(field.encode(public)), "masked turns required")
    result={"order":ORDER, "identity":field.identity(), "public":receipt["public"],
            "receipt":field.pin(field.encode(receipt)), "hosts":{}}
    for host in public["hosts"]:
        field.require(host in field.HOSTS and (host!="godot" or engine) and (host!="unity" or editor), "host setup")
        reference=field.validate(receipt["traces"][host],host,public)
        runs=[]
        for arm in ORDER:
            trace=reader.launch(host,dict(payload, prewarm=arm=="B"),engine,editor)
            # Preserve the observed clock. The standard validator expects a cold trial.
            actual=field.validate(dict(trace,warmTicks=0),host,public)
            field.require(actual==reference and (trace["warmTicks"]>0)==(arm=="B"), "warmup changed decision")
            runs.append({"arm":arm,"answers":field.pin(field.encode(actual)), "frequency":trace["frequency"],
                         "ticks":[r["ticks"] for r in trace["rows"]],"warmTicks":trace["warmTicks"],
                         "setupTicks":trace["setupTicks"]})
        result["hosts"][host]={"runs":runs,"medians":summarize(runs)}
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit",type=Path,default=field.HERE/"DevKit")
    parser.add_argument("--public",type=Path,required=True)
    parser.add_argument("--results",type=Path,required=True)
    parser.add_argument("--seal",required=True)
    parser.add_argument("--engine",type=Path)
    parser.add_argument("--editor",type=Path)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--out",type=Path)
    mode.add_argument("--check",type=Path)
    args=parser.parse_args()
    source=field.load(args.public)
    field.require(field.pin(args.results.read_bytes())==args.seal, "receipt changed")
    first=field.load(args.results)
    if args.check:
        check(field.load(args.check),source,first)
    else:
        field.require(not args.out.exists(), "new output path required")
        with field.checked_kit(args.kit) as kit:
            data=compare(kit,source,first,args.engine,args.editor)
        check(data,source,first)
        print(field.save(args.out,data))
