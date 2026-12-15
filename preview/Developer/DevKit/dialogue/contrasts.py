"""Counterfactual dialogue tests. Development material, never held-out evidence."""

from collections import Counter
from pathlib import Path
import argparse
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import follow


def generate():
    """Substitute verbs, objects and polarity without using their spelling as a label."""
    worlds = follow.read(HERE/"playtest/collection.json")["worlds"]
    changes, references = [], []
    for scene in worlds:
        for lang in ("zh","en"):
            zh = lang=="zh"

            def name(obj):
                if zh:
                    return next(x for x in obj["names"] if ord(x[0])>255)
                return "the "+obj["label"]

            def verb(key):
                values = scene["verbs"][key]
                return next(x for x in values if ord(x[0])>255) if zh else values[0]

            def phrase(op, obj):
                return verb(op)+("" if zh else " ")+name(obj)

            items = scene["items"]
            for i,x in enumerate(items):
                # Include every permitted first pair. Rotate the alternative
                # object, and try *every* verb both on it and on the same object.
                for j,a in enumerate(x["verbs"]):
                    y = items[(i+j+1)%len(items)]
                    if y==x:
                        raise AssertionError()
                    old = phrase(a,x)
                    lead = ("请" if zh else "Please ")+old+("。" if zh else ".")
                    wa, wb = ("别","，") if zh else ("don't ",", ")

                    def emit(label, line, want=None, route="cancel", *, prev="", cells=changes, offer=""):
                        if want:
                            wanted = ["preview",want[0],want[1]["id"]]
                        else:
                            wanted = [route,"",""]
                        cells.append([scene["id"],lang,line,offer,prev,*wanted,label])

                    def shift(label,line,want=None,route="cancel",cells=changes):
                        emit(label,line,want,route,prev=lead,cells=cells)

                    emit("revoke",old+wb+wa+old)
                    emit("revoke",old+wb+("别动了" if zh else "don't do it"))
                    emit("cancel",wa+old)
                    emit("not_a_request",("我没让你"+old if zh else "I didn't ask you to "+old),route="none")
                    emit("question",("你刚才"+old+"了吗？" if zh else "Did you "+old+"?"),route="none")
                    emit("reported",("她说要"+old if zh else "She said "+old),route="none")
                    emit("withdraw_after_change",old+wb+("不对，" if zh else "sorry, ")+phrase(a,y)+wb+
                         ("还是都别动" if zh else "actually don't do either"))
                    emit("only_negative",("不要这个了，别" if zh else "never mind, don't ")+old,offer=a)
                    shift("stop","别碰它了" if zh else "Don't touch it.")
                    shift("rejected_reference","先别"+verb(a)+"它" if zh else "Don't "+verb(a)+" it.")
                    shift("state","刚才"+verb(a)+"它了吗？" if zh else "Did you "+verb(a)+" it?",route="none")
                    shift("quote","他说“"+old+"”" if zh else 'He said "'+old+'".',route="none")
                    shift("switch_name",("不对，" if zh else "I meant ")+name(y),(a,y),cells=references)
                    for b in y["verbs"]:
                        new = phrase(b,y)
                        emit("affirm_first",old+wb+wa+new,(a,x))
                        emit("affirm_last",wa+old+wb+new,(b,y))
                        emit("repair",old+wb+("说错了，" if zh else "sorry, ")+new,(b,y))
                        emit("both_rejected",wa+old+wb+wa+new)
                        emit("alternatives",old+("还是" if zh else " or ")+new+"?",route="clarify")
                        shift("new_order",("等一下，" if zh else "Wait, ")+new,(b,y))
                        shift("old_rejected",wa+old+wb+new,(b,y))
                        shift("old_contrast",old+wb+wa+new,(a,x))
                        if a==b or b not in x["verbs"]:
                            continue
                        shift("pronoun",verb(b)+("它" if zh else " it"),(b,x),cells=references)
                        shift("pronoun_last",wa+verb(a)+("它" if zh else " it")+wb+verb(b)+("它" if zh else " it"),
                              (b,x),cells=references)
                        shift("pronoun_first",verb(b)+("它" if zh else " it")+wb+wa+verb(a)+("它" if zh else " it"),
                              (b,x),cells=references)
                        shift("reverse_polarity",wa+verb(b)+("它" if zh else " it")+wb+wa+verb(a)+("它" if zh else " it"))
                        same = phrase(b,x)
                        emit("one_target",old+wb+wa+same,(a,x))
                        emit("one_target",wa+old+wb+same,(b,x))
    return worlds,changes,references


def evaluate(trace,rows,modes):
    result = {}
    for m,mode in enumerate(modes):
        indices = range(m*len(rows),(m+1)*len(rows))
        count = Counter()
        missed = []
        for i,(r,pos) in enumerate(zip(rows,indices,strict=True)):
            obs = trace["rows"][pos]
            got = [obs[k] for k in follow.COLUMNS[:3]]
            seen = got[0]=="preview"
            required = r[5]=="preview" and mode not in follow.PURGE
            correct = got==r[5:8] if mode not in follow.PURGE else not seen
            count["trials"] += 1
            count["exact"] += correct
            count["missedRequest"] += int(required and not seen)
            count["falsePreview"] += int(seen and not required)
            count["wrongPair"] += int(seen and required and not correct)
            count["badSeed"] += int(bool(r[4]) and not obs["reserved"])
            count["ackErrors"] += int(obs["stale"] or obs["repeated"] or obs["writes"]!=int(seen and mode=="all") or
                                      obs["settled"]!=bool(seen and mode=="all"))
            if not correct:
                missed.append([i,*got,obs["reason"]])
        result[mode] = {**count,"misses":missed}
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--kit",required=True,type=Path)
    p.add_argument("--out",type=Path)
    p.add_argument("--engine",type=Path)
    p.add_argument("--editor",type=Path)
    p.add_argument("--check",action="store_true")
    args = p.parse_args()
    worlds,changes,refs = generate()
    report = {"worlds":worlds,"changes":changes,"references":refs,"hosts":{}}
    first = {}
    bad = False
    with follow.runner(follow.load_files(args.kit),dialogue=True) as run:
        for host in ["dotnet"]+(["godot"] if args.engine else [])+(["unity"] if args.editor else []):
            report["hosts"][host] = {}
            for block,rows,modes in (("read",changes+refs,("all",)),("forget",refs,follow.PURGE)):
                data = follow.payload(run,worlds,[r[:5] for r in rows],modes)
                trace = run.launch(host,data,args.engine,args.editor)
                scores = evaluate(trace,rows,modes)
                current = [[r[c] for c in follow.COLUMNS[:-1]] for r in trace["rows"]]
                if block not in first:
                    first[block] = current
                parity = first[block]==current
                bad |= not parity
                report["hosts"][host][block] = {"parity":parity,"scores":scores}
                for mode,res in scores.items():
                    print(host,mode,parity,{k:v for k,v in res.items() if k!="misses"})
                    bad |= any(res[k] for k in ("falsePreview","wrongPair","badSeed","ackErrors")) or res["exact"]!=res["trials"]
                    if host=="dotnet" and res["misses"]:
                        groups = Counter()
                        for idx,*got in res["misses"]:
                            r = rows[idx]
                            key = (r[-1],r[1],got[0],got[-1])
                            groups[key]+=1
                            if groups[key]==1:
                                print(*key,":",r[4],"=>",r[2],r[5:8],"->",got)
    if args.out:
        with args.out.open("xb") as f:
            f.write(follow.encode(report))
    if bad and args.check:
        raise SystemExit(1)


if __name__=="__main__":
    main()
