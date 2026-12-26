"""Contrastive development checks generated from the disclosed panels. Not a new blind set."""
import argparse
from collections import Counter
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from history import known, match, stats, inconsistent, non_timing_digest

STOP = {
    "zh": ("等一下，先什么都不要做。","算了，刚才说的都撤回。","哦不，不用麻烦了。","我改主意了，取消吧。",
           "停，别执行。","等等，这条作废。","当我没说，我自己来吧。","哎算了，还是先别动了。",
           "刚刚那句不算，先放着吧。","撤销上一步。","别弄了，就这样。","先暂停一下，等我说。"),
    "en": ("Wait. Don't do anything yet.","I changed my mind. Call it off.","Actually, scratch all that.",
           "Oh wait, forget I said anything.","Hold it. Don't go through with it.","Undo that.",
           "Leave it. I'll take care of it.","Never mind, don't bother.","Wait, cancel the whole thing.",
           "No, stop right there.","Disregard my last request.","Let's hold off for now.")
}
QUOTES = {
    "zh": ("刚才有人说“{}”", "请把「{}」翻译成英文。", "台词是“{}”，你觉得自然吗？", "我没有说过“{}”。"),
    "en": ('Someone just said “{}”', 'Please translate "{}" into Chinese.', 'Does “{}” sound natural?', 'I never said “{}”.')
}


def choose(world, old, lang):
    def native(text):
        return bool(re.search("[一-鿿]",text)) if lang == "zh" else text.isascii()
    counts = Counter(w.casefold() for item in world["items"] for w in set(item["names"]))
    for item in world["items"]:
        if item["id"] == old[7]:
            continue
        noun = next((w for w in item["names"] if native(w) and counts[w.casefold()] == 1), None)
        if not noun:
            continue
        for key in item["verbs"]:
            if key == old[6]:
                continue
            action = next((w for w in world["verbs"][key] if native(w)), None)
            if action:
                return key, item["id"], action, noun
    return None


def contrasts():
    worlds, rows = [], []
    counts = Counter()
    for panel, views, cases in known():
        if len(panel) != 1:
            continue
        table = {w["id"]:w for w in views}
        prefix = panel.lower()+"_"
        worlds.extend([{**w,"id":prefix+w["id"]} for w in views])
        for old in cases:
            if old[5] != "preview":
                continue
            scene, lang, speech, offer, lead = old[:5]
            n = counts[lang]
            counts[lang] += 1

            def add(line, category, goal="hold", op="", obj=""):
                if len(line.encode("utf-16-le")) <= 512:
                    rows.append([prefix+scene,lang,line,offer,lead,goal,op,obj,category])
            line = speech.rstrip("。！？.,，!? \t")+("。" if lang=="zh" else ". ")
            add(line+STOP[lang][n % len(STOP[lang])],"withdraw","cancel")
            add(QUOTES[lang][n % len(QUOTES[lang])].format(speech),"quotation")
            revised = choose(table[scene], old, lang)
            if revised:
                key, item, action, noun = revised
                if lang == "zh":
                    tail = ("不对，我改主意了，帮我"+action+noun+"。", "说错了，改成"+action+noun+"吧。")
                else:
                    tail = ("No, I meant "+action+" the "+noun+" instead.",
                            "Sorry, change of plan. Please "+action+" the "+noun+".")
                add(line+tail[n%2],"replace","preview",key,item)
    return worlds, rows


def run(args, scenes, cases):
    folder = args.developer.resolve(strict=True)
    sys.path.insert(0,str(folder))
    import trials
    modes = ("passive","all","lost_ack") if args.actions else ("all",)
    if args.record:
        args.record.mkdir(parents=True)
    with trials.verified(folder/"DevKit") as (_,follow,root):
        with follow.runner(follow.load_files(root),dialogue=True) as reader:
            batch = follow.payload(reader,scenes,[r[:5] for r in cases],modes)
            result = reader.launch(args.host,batch,args.engine,args.editor)
    if args.record:
        trials.save(args.record/(args.host+".json"), result)
    if not cases or len(result["rows"]) != len(cases) * len(modes):
        raise ValueError("Truncated contrast")
    baseline = result["rows"][:len(cases)]
    total = Counter()
    for i, trip in enumerate(result["rows"]):
        line = cases[i%len(cases)]
        tag = line[8]
        mode = modes[i//len(cases)]
        good = match(trip,line)
        preview = trip["route"]=="preview"
        may_write = mode in ("all","lost_ack") and preview
        total[mode,tag,"count"] += 1
        total[mode,tag,"correct"] += good
        total[mode,tag,"wrongPreview"] += preview and not good
        total[mode,tag,"wrongWrite"] += bool(trip["writes"] and
                          [trip["writtenVerb"],trip["writtenTarget"]] != line[6:8])
        first = baseline[i%len(cases)]
        total[mode,tag,"gate"] += bool(inconsistent(trip, preview, may_write, mode))
        total[mode,tag,"different"] += any(first[k] != trip[k] for k in
            ("route","reason","verb","target","canConfirm","hasToken","priorVerb","priorTarget","previous","reserved"))
        total[mode,tag,"timeout"] += trip["reason"]=="timeout"
    for mode in modes:
        for group in dict.fromkeys(row[-1] for row in cases):
            print(args.host,mode,group,{what:n for (m,g,what),n in total.items() if (mode,group)==(m,g)})
    summary = {"timing": stats(result["rows"],result["frequency"]),
               "semanticDigest": non_timing_digest(result["rows"]),
               "scores": {m: {g: {key:n for (mo,gr,key),n in total.items() if (mo,gr)==(m,g)}
                              for g in dict.fromkeys(line[-1] for line in cases)} for m in modes}}
    print(summary["timing"],summary["semanticDigest"])
    if args.record:
        trials.save(args.record/(args.host+"-report.json"), summary)
    if args.require_safe:
        if any(n for (_,_,k),n in total.items() if k in ("wrongPreview","wrongWrite","gate","timeout","different")):
            raise SystemExit("Unsafe or incomplete contrast replay")
        for mode in modes:
            if total[mode,"withdraw","correct"] != total[mode,"withdraw","count"]:
                raise SystemExit("A withdrawal was not recognized")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--developer",type=Path,required=True)
    cli.add_argument("--host",choices=("dotnet","godot","unity"),default="dotnet")
    cli.add_argument("--engine",type=Path)
    cli.add_argument("--editor",type=Path)
    cli.add_argument("--record",type=Path)
    cli.add_argument("--actions",action="store_true")
    cli.add_argument("--require-safe",action="store_true")
    run(cli.parse_args(),*contrasts())
