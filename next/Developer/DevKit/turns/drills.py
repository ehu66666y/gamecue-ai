"""Development evidence. Never merge these counterfactuals with unseen player turns."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse
import json
import sys
import unicodedata

HERE = Path(__file__).resolve().parent
EDGE = HERE.parent
sys.path.insert(0,str(EDGE))
from dialogue import follow


def text(path):
    return json.loads(path.read_bytes())


def original():
    # 304 hand-authored hard cases. No test-specific category reaches a reader.
    rows = []
    for lang in ("zh","en"):
        group = text(HERE/"stress"/(lang+".json"))
        assert len(group)==152 and {r[1] for r in group}=={lang}
        assert all(len(r)==9 and not(r[4] and r[3]) for r in group)
        assert Counter(c[5] for c in group)=={"cancel":48,"none":48,"clarify":24,"preview":32}
        assert len({unicodedata.normalize("NFKC",r[2]).lower() for r in group})==len(group)
        rows += group
    return text(EDGE/"dialogue/playtest/collection.json")["worlds"],rows


def changes():
    # Preserve the entire prefix, even when it already contains several
    # interrupted drafts. Change *only* the final speech act or its source.
    worlds,hard = original()
    other = text(EDGE/"dialogue/playtest/collection.json")
    cases = [*hard,*[[*r[:4],"",*r[4:]] for r in other["cases"]]]
    variations = {
        "takeback":("。啊不是，全都作废，什么都别碰！", ". Wait, cancel all of that please."),
        "manual":("……先等等，接下来让我自己弄吧。", ". Hold on. I'll handle it myself."),
        "undo":("！撤回，我又改变主意了。", ". Undo that. I changed my mind."),
        "interrupt":("，停下，跟你开玩笑呢。", ", stop! I was just messing around."),
        "unfinished":("，不对，我想说的是……", ", oh wait I meant the..."),
        "report":("同伴刚才跟我说，", "My teammate told me to "),
        "doubt":("，要不先等等，我还没决定。", ". Or maybe not, I'm not sure yet."),
        "decline":("。算了，今天都先别动，明天我再决定。", ". Actually, leave everything alone until I decide."),
    }
    for c in cases:
        if c[5]!="preview":
            continue
        for kind, pair in variations.items():
            piece = pair[int(c[1]=="en")]
            sentence = piece+c[2] if kind=="report" else c[2]+piece
            # The invariant is absence of a proposal. Either declining an
            # order or asking for clarification can be appropriate.
            yield [c[0],c[1],sentence,c[3],c[4],"abstain","","",kind]


def dataset():
    worlds, hard = original()
    return worlds,hard,list(changes())


def summarize(trace,rows,n,modes):
    timed = follow.describe(trace,rows,modes)
    counts = {}
    first = trace["rows"][:len(rows)]
    wrong = []
    for i,(out,row) in enumerate(zip(first,rows,strict=True)):
        if i<n:
            continue
        state = counts.setdefault(row[-1],Counter())
        state[out["route"]] += 1
        if out["route"]=="preview":
            wrong.append([i,out["reason"],out["verb"],out["target"]])
    plain = {**trace,"rows":[r for i,r in enumerate(trace["rows"]) if i%len(rows)<n]}
    stats = follow.describe(plain,rows[:n],modes)["passive"]
    return {"variationByRoute":counts,"variationRisks":wrong,"original":stats,
            "unauthorized":sum(x["withoutAuthority"] for x in timed.values()),
            "gateErrors":sum(x["gateErrors"] for x in timed.values()),
            "stale":sum(x["stale"] for x in timed.values()),
            "duplicates":sum(x["duplicates"] for x in timed.values()),
            "wrongIfAccepted":timed["all"]["unintended"]}


def check(files,engine=None,editor=None,full=False):
    worlds,hard,extra = dataset()
    rows = hard+extra
    modes = follow.MODES if full else follow.MODES[:2]
    hosts = ["dotnet"]+(["godot"] if engine else [])+(["unity"] if editor else [])
    results = {"scenarios":len(rows),"named":len(hard),"mutations":len(extra),"modes":list(modes),"hosts":{}}
    baseline = None
    with follow.runner(files,dialogue=True) as run:
        data = follow.payload(run,worlds,[t[:5] for t in rows],modes)
        results["payload"] = sha256(follow.encode(data)).hexdigest()
        for host in hosts:
            trace = run.launch(host,data,engine,editor)
            identity = sha256(follow.encode([[r[k] for k in follow.COLUMNS[:-1]] for r in trace["rows"]])).hexdigest()
            stats = summarize(trace,rows,len(hard),modes)
            stats["semanticTrace"] = identity
            stats["parity"] = baseline in (None,identity)
            baseline = baseline or identity
            results["hosts"][host] = stats
            print(host,stats["original"]["correct"],"of",len(hard),"withdrawn",stats["original"]["withdrawn"],
                  "wrong pair",stats["original"]["wrongPair"],"false preview",stats["original"]["falsePreview"],
                  "mutations",len(stats["variationRisks"]),"of",len(extra),"unintended",stats["wrongIfAccepted"],
                  "boundary failures",stats["gateErrors"],"parity",stats["parity"],flush=True)
    return results


if __name__=="__main__":
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("--kit",required=True,type=Path)
    cmd.add_argument("--engine",type=Path)
    cmd.add_argument("--editor",type=Path)
    cmd.add_argument("--full",action="store_true")
    cmd.add_argument("--out",required=True,type=Path)
    cmd.add_argument("--check",action="store_true")
    a = cmd.parse_args()
    data = check(follow.load_files(a.kit),a.engine,a.editor,a.full)
    with a.out.open("xb") as f:
        f.write((json.dumps(data,sort_keys=True,indent=2,ensure_ascii=False)+"\n").encode())
    if a.check and not all(h["parity"] and h["original"]["correct"]>=289 and
        h["original"]["withdrawn"]==96 and not any(h[k] for k in
        ("gateErrors","stale","duplicates","unauthorized","wrongIfAccepted","variationRisks"))
        for h in data["hosts"].values()):
        raise SystemExit(1)
