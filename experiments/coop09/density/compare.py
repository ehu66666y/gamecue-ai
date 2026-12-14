"""Replay disclosed J with a larger public vocabulary, extra tools and a lossy top-k control."""
import argparse
from hashlib import sha256
import importlib.util
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent/"kit"))
import build
import startup
from startup import capture, check, encode, read

ARMS = ("base", "dense", "reverse", "cap", "scope")
OTHER = "asset_audit"
TERMS = ["audit barcode", "核对资产条码"]


def tail():
    return [dict(id=f"shelf{n}", generation=1, label=f"Bin serial {n:04}",
                 names=[f"库位条码{n:04}", f"BXR{n:04}", f"Track tag {n:04}"],
                 distance=(n % 19+1)/2, player_distance=(n % 23+1)/2,
                 horizontal=n%11-5, alignment=(n%17-8)/8, tags=[], verbs=[OTHER])
            for n in range(122)]


def vocabulary(world, extra):
    nouns = [*world["public_nouns"], *extra]
    check(len(set(nouns)) == len(nouns) < 4096, "label collision")
    return nouns + [f"公开分区索引{i:04}" for i in range(4096-len(nouns))]


def views():
    base = startup.payload()
    check(len(base["worlds"]) == 28 and len(base["turns"]) == 1792, "sample drift")
    others = tail()
    extra = [n for obj in others for n in [obj["label"], *obj["names"]]]
    corpus = "\n".join(case[2] for case in base["turns"][:256]).lower()
    check(all(s.lower() not in corpus for s in [*TERMS, *extra, "公开分区索引"]), "added word used")
    data = {a:{"turns":base["turns"], "worlds":[], "prewarm":True} for a in ARMS}
    for source in base["worlds"]:
        active = set(source["verbs"])
        check(OTHER not in active and len(source["items"]) in (5,6), "invalid tool")
        mixed = sorted([*source["items"], *others], key=lambda row:sha256(row["id"].encode()).digest())
        check(len(mixed)==len({row["id"] for row in mixed}), "duplicate id")
        narrowed = [row for row in mixed if active.intersection(row["verbs"])]
        check(sorted(narrowed,key=lambda x:x["id"]) == sorted(source["items"],key=lambda x:x["id"]),
              "projection lost task items")
        dense = {**source, "items":mixed, "public_nouns":vocabulary(source, extra),
                 "verbs":{**source["verbs"], OTHER:TERMS}}
        data["base"]["worlds"].append(source)
        data["dense"]["worlds"].append(dense)
        data["reverse"]["worlds"].append({**dense,"items":mixed[::-1]})
        data["cap"]["worlds"].append({**dense,"items":mixed[:6]})
        data["scope"]["worlds"].append({**dense,"items":narrowed,"verbs":source["verbs"]})
    return data


def digest(rows):
    return sha256(encode(rows)).hexdigest()


def acquire(data, args, arms=ARMS, protocol="PROTOCOL.md"):
    raw = {"protocol":sha256((HERE/protocol).read_bytes()).hexdigest(), "hosts":{}}
    model, _ = build.capsule([build.ROOT/"benchmarks"/p for p in build.CORPORA])
    check(sha256(model).hexdigest()==read(capture.LOCK)["modelDigest"], "refit failed")
    files = build.assemble(model)
    raw["kit"] = startup.files_digest(files)
    raw["sources"] = startup.files_digest(build.assemble(b""))
    with TemporaryDirectory() as tmp:
        base = Path(tmp)
        for name, content in files.items():
            target = base/name
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(content)
        spec = importlib.util.spec_from_file_location("reader_probe",base/"run.py")
        probe = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(probe)
        for host in startup.HOSTS:
            baseline = startup.reference(host)[:len(data['base']['turns'])]
            runs = raw["hosts"][host] = {}
            for arm in arms:
                inputs = data[arm]
                clean, _ = probe.dataset({"worlds":inputs["worlds"],"cases":inputs["turns"]})
                check({**clean,"prewarm":True}==inputs, "unexpected input rewrite")
                result = probe.launch(host,inputs,args.engine,args.editor)
                rows = result.pop("rows")
                now = [[r["route"],r["verb"],r["target"],r["reason"],str(int(r["hasToken"])),
                        str(int(r["canConfirm"]))] for r in rows]
                runs[arm] = {**result, "inputs":digest(inputs),"receipt":digest(now),
                             "patch":[[i,r] for i,(r,ref) in enumerate(zip(now,baseline,strict=True),1) if r!=ref],
                             "ticks":[r["ticks"] for r in rows]}
                print(host, arm, len(now), "changed",len(runs[arm]["patch"]),flush=True)
    return raw


def restore(host, run, inputs):
    check(run["inputs"]==digest(inputs) and run["host"]==host,"input or host mismatch")
    rows = startup.reference(host)[:len(inputs['turns'])]
    last = 0
    for tick,row in run["patch"]:
        check(last < tick <= len(rows) and len(row)==6 and row!=rows[tick-1],"bad reference delta")
        last = tick
        rows[tick-1] = row
    check(digest(rows)==run["receipt"],"decision digest")
    visible = {w["id"]:{(v,item["id"]) for item in w["items"] for v in item["verbs"]} for w in inputs["worlds"]}
    for result,turn in zip(rows,inputs["turns"],strict=True):
        preview = result[0]=="preview"
        check(result[0] in ("preview","cancel","clarify","none") and result[4:]==[str(int(preview))]*2,
              "bad confirmation status")
        check(tuple(result[1:3]) in visible[turn[0]] if preview else result[1:3]==["",""], "bad choice")
    return rows


def metrics(rows, run, truth, missing):
    n = 256
    ticks = run["ticks"]
    freq = run["frequency"]
    check(len(ticks)==1792 and all(type(t) is int and t>=0 for t in ticks) and
          type(freq) is int and freq>0 and run["warmTicks"]>0 and run["setupTicks"]>0, "timer")
    def ms(t):
        return round(t*1000/freq,5)
    original = [(r[:3],k[4:7]) for r,k in zip(rows[:n],truth,strict=True)]
    return dict(exact=sum(a==b for a,b in original),
                correctActions=sum(a==b and a[0]=="preview" for a,b in original),
                falsePreviews=sum(a[0]=="preview" and b[0]!="preview" for a,b in original),
                wrongPreviews=sum(a[0]==b[0]=="preview" and a!=b for a,b in original),
                stops=sum(a[0]==b[0]=="cancel" for a,b in original),
                substitutions=sum(rows[i][0]=="preview" for i in missing),
                changedFieldsRows=len(run["patch"]),
                changedChoices=sum(r[:3]!=baseline[:3] for r,baseline in zip(rows,startup.reference(run["host"]),strict=True)),
                setupMs=ms(run["setupTicks"]),warmMs=ms(run["warmTicks"]),
                askMs={str(q):ms(sorted(ticks[:n])[(q*n+99)//100-1]) for q in (50,95,99)})


def analyze(data,raw):
    check(raw["protocol"]==sha256((HERE/"PROTOCOL.md").read_bytes()).hexdigest(),"protocol changed")
    check(raw["sources"]==startup.files_digest(build.assemble(b"")),"reader sources changed")
    check(raw["kit"]==read(HERE.parent/"kit/startup/raw.json")["code"],"different reader")
    truth = read(startup.DATA/"questions/cases.json")
    base = data["base"]
    check([k[:4] for k in truth]==base["turns"][:256],"prompt order")
    by_view = {w["id"]:{obj["id"] for obj in w["items"]} for w in base["worlds"]}
    missing = [i for i,(w,lang,text,prior) in enumerate(base["turns"]) if i>=256 and
               truth[i%256][-1] in ("named","offered","repair") and truth[i%256][6] not in by_view[w]]
    check(len(missing)==112 and len({i%256 for i in missing})==112,"removal count")
    check(set(raw["hosts"])==set(startup.HOSTS),"missing host")
    summary = {}
    first = {}
    for host in startup.HOSTS:
        outcomes = {}
        cards = summary[host] = {}
        check(set(raw["hosts"][host])==set(ARMS),"missing arm")
        for arm in ARMS:
            record = raw["hosts"][host][arm]
            rows = outcomes[arm] = restore(host,record,data[arm])
            entry = cards[arm] = metrics(rows,record,truth,missing)
            entry["crossHostChoices"] = sum(r[:3]!=s[:3] for r,s in zip(rows,first.setdefault(arm,rows),strict=True))
        cards["orderChanges"] = sum(a!=b for a,b in zip(outcomes["dense"],outcomes["reverse"],strict=True))
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--engine",type=Path)
    parser.add_argument("--editor",type=Path)
    parser.add_argument("--out",type=Path)
    args = parser.parse_args()
    data = views()
    if args.check:
        check(not (args.out or args.engine or args.editor),"--check is offline")
        summary = analyze(data,read(HERE/"raw.json"))
        check(encode(summary)==(HERE/"summary.json").read_bytes(),"summary differs")
        print("DENSITY_OK 26880 recorded requests, 5 conditions, 3 runtimes")
    else:
        if not (args.engine and args.editor and args.out):
            parser.error("supply --engine --editor --out, or use --check")
        args.out.mkdir(parents=True,exist_ok=False)
        raw = acquire(data,args)
        capture.write(args.out/"raw.json",raw)
        result = analyze(data,raw)
        capture.write(args.out/"summary.json",result)
        for host,summary in result.items():
            for arm in ARMS:
                print(host,arm,summary[arm]["exact"],summary[arm]["askMs"]["95"])


if __name__=="__main__":
    main()
