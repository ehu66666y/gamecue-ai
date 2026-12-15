"""Flag ambiguous player vocabulary in a local GameCue scene, without running game code."""
from argparse import ArgumentParser
from collections import defaultdict,Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import unicodedata

LIMIT=8*1024*1024
PUNCT=str.maketrans("’‘，、。！？　；：","'',,.!? ;:")
NOTES={
 "role":("error","Give actions, actor addresses and object names distinct spellings."),
 "actions":("error","Use this spelling for only one action in this world."),
 "reserved":("error","Remove private slot markers, control or direction characters."),
 "withdrawal":("warning","Prefer a longer command. Test cancelling while this action is available."),
 "ordinary":("warning","Test this word as conversation and as an explicit request."),
 "qualifier":("warning","Use a specific action phrase. Check spatial descriptions and turn corrections."),
 "category":("info","Shared object term. Test a tie, a unique match and one object leaving view."),
 "variant":("info","Check Unicode variants. The host may not fold them to one literal."),
 "hidden":("info","Register an out-of-view spelling only as a public noun. Check target disappearance."),
}
STOP=set("cancel stop wait pause hold forget skip abort back undo nevermind scratch withdraw disregard drop".split())
STOP.update(("hold on","never mind","take it back","go back","leave it","cancel that",
             "别","撤销","撤回","取消","暂停","停","慢着","等一下","算了","收回","不要","等等","住手","停下"))
ORDINARY=set("show like give take get turn return play move go set make support pick look put break change point call think open close start leave pass end right down up on off".split())
ORDINARY.update("要 我们 用 挺 蛮 先 收 放 到 去 给 回 跟 打 拿 对 开 关 做 找 看 好 行 下 上 在 转 叫 选 有 过 比较 特别 相当 还算".split())
QUALIFIERS=set("first last left right nearer farther closest next again another same other this that those here there me one it behind near".split())
QUALIFIERS.update("上 下 左 右 最远 最近 这个 那个 他 她 它 里面 这 那 前 后 第一个 最后一个 另一个 一样 同一个".split())


def require(ok,message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    obj=dict(pairs)
    require(len(obj)==len(pairs),"duplicate JSON key")
    return obj


def valid(value,tag):
    require(isinstance(value,str) and value.strip() and len(value)<=256,tag)
    require(all(unicodedata.category(c)!="Cs" for c in value),"incomplete Unicode scalar")
    return value


def fold(text):
    return re.sub(r" +"," ",text.lower().strip().translate(PUNCT))


def read(path):
    with path.open("rb") as src:
        data=src.read(LIMIT+1)
    require(0<len(data)<=LIMIT,"scene must be 1 byte to 8 MiB")
    obj=json.loads(data.decode("utf-8-sig"),object_pairs_hook=unique)
    return sha256(data).hexdigest(),obj


def inspect_world(world):
    require(isinstance(world,dict),"expected a scene object")
    scene=valid(world.get("id"),"invalid world id")
    require(isinstance(world.get("verbs"),dict) and 0<len(world["verbs"])<=128,"invalid verbs")
    owners=defaultdict(lambda:defaultdict(set))
    variants=defaultdict(set)
    def register(role,key,names):
        require(isinstance(names,list) and len(names)<=4096,"invalid list")
        for term in names:
            raw=valid(term,"invalid alias")
            require(raw==raw.strip(),"leading or trailing whitespace in alias")
            word=fold(raw)
            owners[word][role].add(key)
            variants[unicodedata.normalize("NFKC",word).casefold()].add(word)
    for op,names in world["verbs"].items():
        require(isinstance(names,list) and 1<=len(names)<=64,"expected 1..64 action aliases")
        require(all(isinstance(s,str) and len(s.encode("utf-16-le"))<=128 for s in names),
                "action spelling exceeds 64 UTF-16 units")
        register("action",valid(op,"invalid action id"),names)
    register("actor","actor",world.get("addresses",[]))
    register("public","vocabulary",world.get("public_nouns",[]))
    ids=set()
    items=world.get("items",[])
    require(isinstance(items,list) and len(items)<=4096,"invalid items")
    for item in items:
        require(isinstance(item,dict),"invalid item")
        key=valid(item.get("id"),"invalid item id")
        require(key not in ids,"duplicate item ID")
        ids.add(key)
        register("item",key,[item.get("label")])
        register("item",key,item.get("names",[]))
    for word,groups in sorted(owners.items()):
        roles=set(groups)-{"public"}
        kind=[]
        if len(roles)>1:
            kind.append("role")
        if "action" in groups and len(groups["action"])>1:
            kind.append("actions")
        if any(unicodedata.category(c) in ("Cc","Cf","Cs","Co") for c in word):
            kind.append("reserved")
        if word in STOP and roles:
            kind.append("withdrawal")
        if "action" in groups and word in ORDINARY:
            kind.append("ordinary")
        if word in QUALIFIERS and roles:
            kind.append("qualifier")
        if "item" in groups and len(groups["item"])>1:
            kind.append("category")
        if "public" in groups and roles and "item" not in groups:
            kind.append("hidden")
        if len(variants[unicodedata.normalize("NFKC",word).casefold()])>1:
            kind.append("variant")
        for code in kind:
            severity,remedy=NOTES[code]
            yield {"world":scene,"word":word,"severity":severity,"code":code,"hint":remedy,
                   "owners":{k:sorted(v) for k,v in groups.items()}}


def inspect(obj):
    if isinstance(obj,dict):
        worlds=obj.get("worlds",[obj])
    else:
        worlds=obj
    require(isinstance(worlds,list) and 1<=len(worlds)<=512,"expected worlds")
    seen=set()
    issues=[]
    for scene in worlds:
        issues.extend(inspect_world(scene))
        require(scene["id"] not in seen,"duplicate world ID")
        seen.add(scene["id"])
    counts=Counter(x["severity"] for x in issues)
    return {"format":"gamecue.catalog.v1","worlds":len(worlds),"qualityScored":False,
            "counts":{k:counts[k] for k in ("error","warning","info")},"issues":issues}


def main():
    if hasattr(sys.stdout,"reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("scene",type=Path)
    cli.add_argument("--out",type=Path,help="new report path, never overwritten")
    cli.add_argument("--strict",action="store_true",help="treat warnings as errors")
    args=cli.parse_args()
    try:
        digest,obj=read(args.scene)
        report=inspect(obj)
        report["inputSha256"]=digest
        if args.out:
            with args.out.open("xb") as out:
                out.write((json.dumps(report,ensure_ascii=True,indent=2,sort_keys=True)+"\n").encode())
        for row in report["issues"][:40]:
            print(row["severity"],row["code"],repr(row["world"]),repr(row["word"]),row["hint"])
        print(report["worlds"],"worlds",report["counts"],"static review only")
        warnings=report["counts"]["warning"]
        return int(report["counts"]["error"]>0 or args.strict and warnings>0)
    except (OSError,ValueError,RecursionError) as exc:
        print("Invalid scene or output path.",ascii(str(exc)),file=sys.stderr)
        return 2


if __name__=="__main__":
    raise SystemExit(main())
