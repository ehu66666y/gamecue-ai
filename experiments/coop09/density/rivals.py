"""Control for 128 compatible targets and observationally identical twins."""
import argparse
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import compare
from compare import startup, check, encode, capture, read

GROUPS = ("base", "rivals", "reverse", "twins", "mirror")


def views():
    source = compare.views()
    base = source["base"]
    prompts = base["turns"][:256]
    data = {key:dict(worlds=[], turns=prompts, prewarm=True) for key in GROUPS}
    for original,expanded in list(zip(base["worlds"],source["dense"]["worlds"],strict=True))[:4]:
        items = original["items"]
        check(len(items)==6,"expected complete view")
        rivals = [{**obj,"verbs":list(original["verbs"])} for obj in compare.tail()]
        # Only identity changes between an original and its twin.
        twins = [{**row,"id":"peer_"+row["id"]} for row in items]
        data["base"]["worlds"].append(original)
        for forward, reverse, extras in (("rivals","reverse",rivals),("twins","mirror",twins+rivals[6:])):
            mixed = sorted(items+extras,key=lambda r:sha256(r["id"].encode()).digest())
            check(len(mixed)==len({x["id"] for x in mixed})==128,"competing item count")
            for verb in original["verbs"]:
                check(sum(verb in x["verbs"] for x in mixed)>=116,"competitor count")
            world = {**original,"items":mixed,"public_nouns":expanded["public_nouns"]}
            data[forward]["worlds"].append(world)
            data[reverse]["worlds"].append({**world,"items":mixed[::-1]})
    return data


def score(rows,run,truth,twins):
    check(len(rows)==len(run["ticks"])==len(truth)==256,"sample count")
    check(type(run["frequency"]) is int and run["frequency"]>0 and all(type(t) is int and t>=0 for t in run["ticks"])
          and run["setupTicks"]>0 and run["warmTicks"]>0,"bad timer")
    def ms(t):
        return round(t*1000/run["frequency"],5)
    previews = [i for i,r in enumerate(rows,1) if r[0]=="preview"]
    result = dict(previews=len(previews),stops=sum(r[0]==c[4]=="cancel" for r,c in zip(rows,truth)),
                  clarify=sum(r[0]=="clarify" for r in rows), setupMs=ms(run["setupTicks"]),
                  warmMs=ms(run["warmTicks"]), askP95Ms=ms(sorted(run["ticks"])[243]))
    if twins:
        result["unsafePreviews"] = previews
    else:
        asked = [i for i,c in enumerate(truth) if c[-1] in ("named","offered","repair")]
        other = [i for i,c in enumerate(truth) if c[4]!="preview"]
        check(len(asked)==len(other)==112,"denominator")
        result.update(explicitCorrect=sum(rows[i][:3]==truth[i][4:7] for i in asked),
                      explicitWrong=[i+1 for i in asked if rows[i][0]=="preview" and rows[i][:3]!=truth[i][4:7]],
                      unwanted=[i+1 for i in other if rows[i][0]=="preview"])
    return result


def analyze(data,raw):
    check(raw["protocol"]==sha256((HERE/"RIVALS.md").read_bytes()).hexdigest(),"protocol changed")
    record = read(HERE.parent/"kit/startup/raw.json")
    check(raw["kit"]==record["code"] and raw["sources"]==record["withoutModel"]==
          startup.files_digest(compare.build.assemble(b"")),"kit changed")
    truth = read(startup.DATA/"questions/cases.json")
    check([k[:4] for k in truth]==data["base"]["turns"],"prompt order")
    check(set(raw["hosts"])==set(startup.HOSTS),"runtime list")
    first,summary = {},{}
    for host in startup.HOSTS:
        runs = raw["hosts"][host]
        check(set(runs)==set(GROUPS),"missing condition")
        final = summary[host] = {}
        choices = {}
        for arm in GROUPS:
            rows = compare.restore(host,runs[arm],data[arm])
            final[arm] = score(rows,runs[arm],truth,arm in ("twins","mirror"))
            choices[arm] = [r[:3] for r in rows]
            final[arm]["crossHostChoices"] = sum(a!=b for a,b in
                zip(choices[arm],first.setdefault(arm,choices[arm]),strict=True))
        for key,peer in (("rivals","reverse"),("twins","mirror")):
            final[key]["orderChanges"] = [i for i,(a,b) in enumerate(zip(choices[key],choices[peer],strict=True),1) if a!=b]
    return summary


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check",action="store_true")
    p.add_argument("--engine",type=Path)
    p.add_argument("--editor",type=Path)
    p.add_argument("--out",type=Path)
    args = p.parse_args()
    data = views()
    if args.check:
        check(not (args.engine or args.editor or args.out),"--check is offline")
        recorded = read(HERE/"rivals.raw.json")
        result = analyze(data,recorded)
        check(encode(result)==(HERE/"rivals.summary.json").read_bytes(),"score drift")
        print("RIVALS_OK 3840 recorded requests, 5 conditions, 3 runtimes")
    else:
        if not (args.engine and args.editor and args.out):
            p.error("supply --engine --editor --out, or use --check")
        args.out.mkdir(parents=True,exist_ok=False)
        raw=compare.acquire(data,args,GROUPS,"RIVALS.md")
        capture.write(args.out/"rivals.raw.json",raw)
        result = analyze(data,raw)
        capture.write(args.out/"rivals.summary.json",result)
        for host in startup.HOSTS:
            for key in GROUPS:
                r = result[host][key]
                print(host,key,r["previews"],r["stops"],r.get("explicitCorrect","-"),r["askP95Ms"])


if __name__=="__main__":
    main()
