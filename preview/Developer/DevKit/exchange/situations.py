"""Development diagnostics. Reuse the public counter, change its evidence one fact at a time.

The safety label on overheard speech is only 'do not propose'. Positive
requests and withdrawals have exact keys. Report each separately. Correlated
permutations must never be counted as observations from independent players.
"""
from copy import deepcopy
from collections import Counter
from hashlib import sha256
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from dialogue import follow


# A single physical state can make a confident prior answer wrong.
LINES = {
"ask":(
    "Could you label the fox mug?", "Could you please label the fox mug when you get a sec?",
    "Hey Nina, label the fox mug for me, yeah?", "Can you get a label on the fox mug please?",
    "Do me a favor and label the fox cup.", "I could use a label on the fox cup.",
    "Would you mind putting a label on the fox mug?", "Could we get the fox mug labeled?",
    "Mind if I get you to label the fox cup, please?", "Label the fox cup so we can find it later.",
    "You know what, Nina, go ahead and label the fox mug.", "The fox cup? Yeah, label it please.",
    "狐狸杯贴个标签可以吗？","狐狸杯能帮忙贴个标签吗","去给狐狸杯贴签吧","你能贴签狐狸杯吗？",
    "我看就给狐狸杯贴签好了。","狐狸杯上麻烦贴个签，好不？","给狐狸杯贴个标签行不行","请你帮忙把狐狸杯贴签。",
    "欸，狐狸杯你给它贴上标签","狐狸杯记得贴上标签哦。","贴签狐狸杯行吗？","妮妮把狐狸杯贴上标签好吗？"),
"mentioned":(
    "Did Nina label the fox mug?", "How would you label the fox mug?", "Why would you label the fox mug?",
    "Can you say label the fox mug?", "Please quote label the fox mug.", "Could you spell label the fox cup?",
    "Tell me how to label the fox mug.", "What does label the fox mug mean?", "Let's talk about how to label the fox cup.",
    "你能复述一下给狐狸杯贴签吗？","帮我翻译一下狐狸杯贴签这句话。","听得懂狐狸杯贴签吗？",
    "你能告诉我怎么给狐狸杯贴签吗？","我说狐狸杯贴签这几个字的时候你在想啥？","你能念一遍狐狸杯贴签吗？",
    "Are you sure we should label the fox mug?", "Nina, did you label the fox cup yesterday?",
    "Nina has to label the fox cup most days.", "Does the fox mug have a label?",
    "What's the price on the fox cup's label?", "There's barely a label left on the fox cup.",
    "I put a label on the fox mug yesterday.", "I can see the fox mug.", "I saw someone label the fox mug.",
    "I was about to label the fox mug.", "They want to label the fox mug.", "She usually puts a label on the fox cup.",
    "I can't believe we used to label the fox mug.", "That label on the fox mug makes me laugh.",
    "The label on the fox mug is peeling.", "You didn't label the fox cup, did you?",
    "I didn't say to label the fox cup.", "Nina says we should label the fox cup.",
    "You said you'd label the fox mug.", "I'd rather label the fox mug myself.",
    "Last week it was my job to label the fox mug.", "There's a blue label right below the fox cup.",
    "The fox cup was already like that before I got here.", "That's the fox mug I meant yesterday.",
    "I bet you can't label the fox mug.", "I usually label the fox cup after lunch.",
    "I can just about make out a label on the fox mug.",
    "我没让你给狐狸杯贴签。","狐狸杯上的标签跟上次一样。","妮妮平时都自己给狐狸杯贴标签。",
    "他说让我给狐狸杯贴签。","她要给狐狸杯贴签。","我是说昨天她给狐狸杯贴过标签。","狐狸杯贴签没？",
    "原先是我给狐狸杯贴签的。","狐狸杯贴个签需要多久？","他们以前会给狐狸杯贴签吗？",
    "狐狸杯上有人贴个签了。","我刚看到狐狸杯上面有张标签。","我以为刚刚要给狐狸杯贴签。",
    "刚说给狐狸杯贴签的是谁？","刚才要是给狐狸杯贴签就好了。","我觉得狐狸杯挺好看。","我看见狐狸杯了。",
    "狐狸杯我能自己贴签吗？","狐狸杯贴签的记录在哪？","这里有个给狐狸杯贴签的提示。","他上次说狐狸杯得贴签。",
    "我还记得你给狐狸杯贴签那次。","昨天我自己给狐狸杯贴过签。","狐狸杯贴签比给别的贴签慢一倍。","那个狐狸杯有个贴签的图案。",
    "标签在哪儿？我想自己给狐狸杯贴签。","你干吗给狐狸杯贴签？","是你给狐狸杯贴签吗？",
    "狐狸杯不是我说的那个。","要不是只能看，我早就给狐狸杯贴签了。"),
"withdraw":(
    "Forget it, I'm good.", "Label the fox mug, wait no, I'm taking this one.", "No no no, off the controls.",
    "Label the fox mug. Or wait, scratch the whole thing.", "I'd rather you didn't.", "Hands off for a second.",
    "Don't label the fox mug after all.", "Forget I even asked.", "Let's hold off on that.", "No more, I got it.",
    "Cancel my last request.", "Label it. Actually, never mind, bad idea.",
    "贴签狐狸杯，等下都先别动。","不不，先别弄了，等我想想。","算我没提过。","不用你管，我接手。","撤掉刚才的请求。",
    "先不要做了","狐狸杯贴个签，哦不。算了。","停手，先不要了。","刚才那条不算数。","打住，别继续。","刚才那句作废。","先缓一缓，我自己来。"),
"change":(
    "Sorry, I meant the fox cup.", "Wait, the fox mug. That's what I had in mind.",
    "Oh, wrong one. Do the fox mug instead.", "The fox cup, my bad.", "Actually the fox cup if you can.",
    "No, no, I was pointing at the fox mug.", "Can we switch to the fox mug?",
    "I'm going with the fox mug after all.", "Let's do the fox mug instead please.",
    "Agh, I had the fox mug in mind.", "Make that the fox mug.", "The fox mug, not the teapot.",
    "我是说狐狸杯。","选错了，换成狐狸杯。","说岔了，是狐狸杯才对。","不对，刚才想说的是狐狸杯。","我说的是狐狸杯啊。",
    "我指的是狐狸杯。","那就狐狸杯吧","算了，还是狐狸杯好点。","点偏了，我要的是狐狸杯","哦哦，是狐狸杯那件。",
    "纠正一下，是狐狸杯。","哎呀，狐狸杯才对。"),
"replace":(
    "Wait, just wrap it up instead.", "Can you wrap it for me?", "Actually, go ahead and wrap it.",
    "Wrap it, don't label it.", "Nope, just wrap it.", "Wrap that one instead.",
    "Not a label this time. Wrap it up.", "Sorry, I meant wrap it.", "On second thought could you wrap that?",
    "Hold on, wrap it first!", "Right, wrap it for me.", "I changed my mind. Could you wrap it?",
    "要不咱把它包装一下","不贴签了，包起来就行。","你直接把它包好吧。","先给它包一下。","包装一下它吧。",
    "等等，帮我把它包起来。","刚刚说错了，给它包装一下更合适。","想了下，帮我包上它吧。","还是包它吧。","那就包一下它。",
    "给它包装一下，就这么定","就它，包起来。"),
"defer":(
    "Label the fox mug if the customer asks.", "Only label the fox mug once the clerk returns.",
    "When the light goes green, label the fox mug.", "Don't label it unless the owner tells you to.",
    "Label the fox cup once I get back.", "We might label the fox mug later.",
    "Label the fox mug… or the teapot, haven't decided.", "Label the fox mug or weigh it, let me think.",
    "The fox mug? I haven't decided yet.", "Wait, I still need to choose which cup.",
    "The cup, either one of them.", "Can we label both the fox mug and the teapot?",
    "先别贴签狐狸杯，等一下我再说。","等店主回来再给狐狸杯贴签。","如果要卖的话，给狐狸杯贴上标签。","狐狸杯等我点头了再贴签。",
    "等一会儿，想好了再给狐狸杯贴签。","可能要给狐狸杯贴签吧。","狐狸杯和茶壶给哪一个贴签呢？","我考虑一下是给狐狸杯贴签还是称重。",
    "狐狸杯？我还在犹豫。","狐狸杯和茶壶我再想想选哪个。","狐狸杯和茶壶都贴签。","要么给狐狸杯贴签要么称一下，没定。"),
"me":(
    "Label the one nearest me.", "The closest one to me, please.", "Label whatever's closest to me.",
    "Whichever one's nearest to me, label that one.", "The one right next to me.",
    "Pick the one that's closest to me.", "Label the one by my feet.",
    "我离哪个最近就给哪个贴签。","贴签离我最近的那个。","跟我距离最短的这件就行。","就我旁边那个。","挨我最近的那个吧。",
    "哪个离我近就给哪个贴签。","我身边那件麻烦贴签。"),
"you":(
    "Label the one nearest you.", "The closest one to you, please.", "Label whatever's closest to you.",
    "Whichever one's nearest to you, label that one.", "The one right next to you.",
    "Pick the one that's closest to you.", "Label the one by your feet.",
    "你离哪个最近就给哪个贴签。","贴签离你最近的那个。","跟你距离最短的这件就行。","就你旁边那个。","挨你最近的那个吧。",
    "哪个离你近就给哪个贴签。","你身边那件麻烦贴签。"),
}


def build():
    src = json.loads((HERE.parent/"dialogue/playtest/collection.json").read_bytes())
    world = next(w for w in src["worlds"] if w["id"]=="giftbench")
    world["public_nouns"] = sorted({n for it in world["items"] for n in [it["label"],*it["names"]]})
    rows,worlds = [],[]
    for state in ("original","reversed","swapped","missing","denied"):
        view = deepcopy(world)
        view["id"] = state
        items = view["items"]
        for i,item in enumerate(items):
            item["distance"]=.22 if i==1 else 7+i
            item["player_distance"]=.24 if i==0 else 6+i
            if state=="swapped":
                item["distance"],item["player_distance"]=item["player_distance"],item["distance"]
        if state=="reversed":
            items.reverse()
        elif state=="missing":
            items.pop(0)
        elif state=="denied":
            items[0]["verbs"].remove("label")
        worlds.append(view)
        for family,phrases in LINES.items():
            for text in phrases:
                zh = not text[0].isascii()
                lang = "zh" if zh else "en"
                seed = "请给茶壶贴个标签。" if zh else "Please label the teapot."
                if state in ("missing","denied") and family not in ("change","ask","mentioned"):
                    continue
                for context in (("offer","edit","free") if family in ("ask","mentioned","defer")
                                else ("offer","edit") if family=="withdraw" else ("edit",) if family in ("change","replace") else ("offer",)):
                    target = "fx5"
                    verb = "label"
                    if family=="replace":
                        target,verb = "tp3","wrap"
                    if family in ("me","you"):
                        target = "fx5" if (family=="me") != (state=="swapped") else "ow7"
                    if family in ("mentioned","defer") or state in ("missing","denied"):
                        want = ["abstain","",""]
                    elif family=="withdraw":
                        want = ["cancel","",""]
                    else:
                        want = ["preview",verb,target]
                    rows.append([state,lang,text,"label" if context=="offer" else "", seed if context=="edit" else "",
                                 *want,family+"_"+context])
    return worlds,rows


def evaluate(rows,data,modes):
    counts,misses = {},[]
    effects = Counter()
    for i,t in enumerate(data["rows"]):
        group = modes[i//len(rows)]
        idx = i%len(rows)
        c = rows[idx]
        want = c[5:8]
        got = [t[k] for k in follow.COLUMNS[:3]]
        exact = got[0]!="preview" if want[0]=="abstain" else got==want
        permitted = group in ("all","lost_ack") and got[0]=="preview"
        applied = [t["writtenVerb"],t["writtenTarget"]]
        effects["badGate"] += (bool(t["stale"] or t["repeated"]) or t["writes"]!=int(permitted)
                              or applied!=(got[1:] if permitted else ["",""]) or t["settled"]!=(group=="all" and permitted))
        effects["unintended"] += bool(t["writes"]) and not exact
        effects["stale"] += t["stale"]
        effects["duplicate"] += max(0,t["writes"]-1)
        effects["badLead"] += bool(c[4]) and (not t["reserved"] or [t["priorVerb"],t["priorTarget"]]!=["label","tp3"])
        if group=="passive":
            group = c[-1] if c[0] not in ("missing","denied") else "invalid_"+c[0]
            bucket = counts.setdefault(group,Counter())
            bucket["trials"] += 1
            bucket["exact"] += exact
            bucket["false"] += not exact and got[0]=="preview"
            if not exact:
                misses.append([idx,*got,t["reason"]])
    return {"effects":effects,"groups":counts,"misses":misses}


def run(files,engine=None,editor=None,full=False):
    worlds,rows=build()
    modes = follow.MODES if full else follow.MODES[:2]
    results = {"worlds":len(worlds),"rows":len(rows),"utterances":len({r[2] for r in rows}),"modes":modes,"hosts":{}}
    with follow.runner(files,dialogue=True) as runner:
        batch = follow.payload(runner,worlds,[r[:5] for r in rows],modes)
        results["payload"] = sha256(follow.encode(batch)).hexdigest()
        first = None
        for host in ["dotnet"]+(["godot"] if engine else [])+(["unity"] if editor else []):
            trace = runner.launch(host,batch,engine,editor)
            stats = evaluate(rows,trace,modes)
            signature = sha256(follow.encode([[r[k] for k in follow.COLUMNS[:-1]] for r in trace["rows"]])).hexdigest()
            stats["parity"] = first in (None,signature)
            stats["trace"] = signature
            first = first or signature
            results["hosts"][host] = stats
            print(host,"total",len(rows),"miss",len(stats["misses"]),dict(stats["effects"]),stats["parity"],flush=True)
    return results


if __name__=="__main__":
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("--kit",type=Path,required=True)
    cmd.add_argument("--engine",type=Path)
    cmd.add_argument("--editor",type=Path)
    cmd.add_argument("--full",action="store_true")
    cmd.add_argument("--out",type=Path,required=True)
    a=cmd.parse_args()
    results = run(follow.load_files(a.kit),a.engine,a.editor,a.full)
    with a.out.open("xb") as f:
        f.write((json.dumps(results,sort_keys=True,indent=2)+"\n").encode())
    if any(not metrics["parity"] or any(metrics["effects"].values()) for metrics in results["hosts"].values()):
        raise SystemExit(1)
