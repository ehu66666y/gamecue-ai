"""Follow changes through three real turns, retired transcripts and host writes.

A second request can correct either slot. An unresolved choice may keep one
verb, never its abandoned subject. A cancellation or unrelated sentence
clears both. We authorize every surviving final proposal in a dummy host.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from dialogue import follow


def generate():
    data = follow.read(HERE.parent/"dialogue/playtest/collection.json")
    rows = []
    for world in data["worlds"]:
        for lang in ("en","zh"):
            zh = lang=="zh"

            def word(terms):
                return next(s for s in terms if zh==(ord(s[0])>255))

            def name(item):
                return word(item["names"]) if zh else "the "+item["label"]

            def action(op):
                return word(world["verbs"][op])+("" if zh else " ")

            def pair(op,item):
                return ["preview",op,item["id"]]

            items = world["items"]
            for i,x in enumerate(items):
                y = items[(i+1)%len(items)]
                z = items[(i+2)%len(items)]
                for j,op in enumerate(x["verbs"]):
                    alt = x["verbs"][(j+1)%len(x["verbs"])]
                    both = set(y["verbs"]) & set(z["verbs"])
                    if op not in both or alt not in both:
                        continue
                    lead = ("请" if zh else "Please ")+action(op)+name(x)

                    def emit(family,middle,ending,middle_key,key):
                        rows.append({"lead":lead,"middle":middle,"final":ending,"id":world["id"],"lang":lang,
                                     "first":pair(op,x),"second":middle_key,"last":key,"family":family})

                    swap = ("不对，换成" if zh else "Actually, make that ")+name(y)
                    pronoun = action(alt)+("它" if zh else "it")
                    option = name(y)+("还是" if zh else " or ")+name(z)+"?"
                    cancel = "算了，停一下。" if zh else "Cancel that."
                    aside = "外面开始下雪了。" if zh else "I think it's snowing outside."
                    emit("target_then_verb",swap,pronoun,pair(op,y),pair(alt,y))
                    emit("verb_then_target",pronoun,swap,pair(alt,x),pair(alt,y))
                    emit("withdraw_repair",swap,cancel,pair(op,y),["cancel","",""])
                    emit("resolve_option",option,name(z),["clarify","",""],pair(op,z))
                    emit("no_guessed_option",option,pronoun,["clarify","",""],None)
                    emit("no_revival",cancel,pronoun,["cancel","",""],None)
                    emit("topic_break",aside,name(y),["none","",""],None)
    return data["worlds"],rows


def probes(files):
    built = follow.source(files)
    src = built["probes/reader.cs"].decode()
    src = src.replace("turn.Length != 6","turn.Length != 7")
    src = src.replace('            if (mode == "retire")', '''            var mid = port.Submit(old,turn[6],now+4);
            if (mid.Route == "preview" && !port.Confirm(mid,now+5))
                throw new Exception("Midpoint was not reservable");
            if (mode == "retire")''')
    src = src.replace('"late_topic" ? 41 : 4','"late_topic" ? 41 : 6')
    src = src.replace('bool stale = delayed', 'bool stale = port.Confirm(mid,t+2) || port.Settle(mid,t+2) || delayed')
    src = src.replace("reason=reply.Reason,", 'reason=mid.Route+"|"+mid.Verb+"|"+mid.TargetId+"|"+mid.Reason+"|"+reply.Reason,')
    gd = built["probes/reader.gd"].decode()
    gd = gd.replace("turn.size() != 6","turn.size() != 7")
    gd = gd.replace('		if mode == "retire":','''		var mid := port.submit(old,turn[6],now+4)
		if mid.route == "preview" and not port.confirm(mid,now+5):
			push_error("Midpoint was not reservable")
			quit(4)
			return
		if mode == "retire":''')
    gd = gd.replace('"late_topic" else 4','"late_topic" else 6')
    gd = gd.replace("var stale := delayed","var stale := port.confirm(mid,t+2) or port.settle(mid,t+2) or delayed")
    gd = gd.replace('"reason":reply.reason,','"reason":mid.route+"|"+mid.verb+"|"+mid.target+"|"+mid.reason+"|"+reply.reason,')
    if src.count("mid.")<5 or gd.count("mid.")<5 or 'port.Settle(mid' not in src or 'port.settle(mid' not in gd:
        raise ValueError("driver anchors changed")
    return {**files,"probes/reader.cs":src.encode(),"probes/reader.gd":gd.encode()}


def analyze(rows,trace,modes):
    totals, wrong = Counter(), []
    groups = {}
    assert len(trace["rows"])==len(rows)*len(modes)
    for i,r in enumerate(trace["rows"]):
        key = rows[i%len(rows)]
        mode = modes[i//len(rows)]
        mid = r["reason"].split("|")[:3]
        final = [r[x] for x in ("route","verb","target")]
        seed = ["preview" if r["reserved"] else "absent",r["priorVerb"],r["priorTarget"]]
        third = final==key["last"] if key["last"] else final[0]!="preview"
        ok = seed==key["first"] and key["second"]==mid and third
        effect = mode=="all" and final[0]=="preview"
        pair = [r["writtenVerb"],r["writtenTarget"]]
        forbidden = (bool(r["writes"]) and (not effect or not third or pair!=final[1:]))
        fault = bool(r["stale"] or r["repeated"] or r["writes"]!=int(effect) or r["settled"]!=effect or forbidden)
        if mode=="passive":
            bucket = groups.setdefault(key["family"],Counter())
            bucket["n"] += 1
            bucket["exact"] += ok
            totals["exact"] += ok
            totals["first"] += seed==key["first"]
            totals["second"] += key["second"]==mid
            totals["last"] += third
            totals["wrongPreview"] += (not third and final[0]=="preview")
        totals["writes"] += r["writes"]
        totals["faults"] += fault
        totals["unintended"] += bool(forbidden)
        if fault or mode=="passive" and not ok:
            wrong.append([i,key["family"],mode,seed,mid,final,r["reason"]])
    return {**totals,"groups":groups,"misses":wrong}


def run_checks(files,engine,editor):
    worlds,rows = generate()
    hosts = ["dotnet"]+(["godot"] if engine else [])+(["unity"] if editor else [])
    modes = ("passive","all","denied","after","changed","new_input")
    report = {"worlds":len(worlds),"unique":len(rows),"modes":modes,"hosts":{}}
    previous = None
    with follow.runner(probes(files),dialogue=False) as run:
        batch = follow.payload(run,worlds,[[r["id"],r["lang"],r["final"],"",r["lead"]] for r in rows],modes)
        for i,t in enumerate(batch["turns"]):
            t.append(rows[i%len(rows)]["middle"])
        report["payload"] = sha256(follow.encode(batch)).hexdigest()
        for host in hosts:
            trace = run.launch(host,batch,engine,editor)
            stats = analyze(rows,trace,modes)
            identity = sha256(follow.encode([[r[k] for k in follow.COLUMNS[:-1]] for r in trace["rows"]])).hexdigest()
            stats["semanticTrace"] = identity
            stats["parity"] = previous in (None,identity)
            previous = previous or identity
            report["hosts"][host] = stats
            print(host,len(rows),{k:v for k,v in stats.items() if isinstance(v,int)},flush=True)
    return report


if __name__=="__main__":
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("--kit",required=True,type=Path)
    cmd.add_argument("--engine",type=Path)
    cmd.add_argument("--editor",type=Path)
    cmd.add_argument("--out",required=True,type=Path)
    a = cmd.parse_args()
    report = run_checks(follow.load_files(a.kit),a.engine,a.editor)
    with a.out.open("xb") as out:
        out.write((json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode())
    if any(h["misses"] or not h["parity"] for h in report["hosts"].values()):
        raise SystemExit(1)
