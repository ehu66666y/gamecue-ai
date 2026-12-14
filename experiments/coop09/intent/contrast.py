"""Matched development controls for speech acts and current object visibility, NOT an unseen sample."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from materialize import capture, variant, check, encode
sys.path.insert(0,str(capture.HERE/"checks"))
from interruptions import scenes, dataset as previous


# Change the speech act while keeping the verb, object and visibility fixed.
# V/X/Y are placeholders for the host's alias, primary object, and second object.
FAMILIES = {
    "order":(
        ("请帮我VX。","给我把XV一下。","小齐，V一下X吧。","帮忙VX，行吗？"),
        ("Can you V the X for me?","Kit, please V the X!","V the X now, please.","Could you V the X?")),
    "stop":(
        ("取消。","等等，别VX。","我不要VX了。","停止操作。","先不VX了，等会儿。","别再VX了。"),
        ("Never mind.","Cancel the request.","Please don't V the X.","Stop for now.","Don't V the X after all.","Wait, don't V it.")),
    "quotation":(
        ("日志里那句『VX』有点怪。","上次她说要VX。","我讲的是「VX」这三个字。","读一遍，‘VX’。"),
        ("The label says to V the X.","Did he ever tell you to V the X?","Repeat after me: “V the X.”","Her note said, please V the X.")),
    "question":(
        ("VX的时候会怎么样？","谁让你VX的？","给XV要花多长时间？","每次都需要VX吗？","VX后会有变化吗？","你会教我如何VX吗？","为什么不能VX？","VX需要多久？"),
        ("How often do you V the X?","Is it safe to V the X?","Who asked you to V the X?","If you V the X, does that take time?","Do you always have to V the X?","Can you tell me what happens when you V the X?","Why does she V the X?","Is the X harder to V than the Y?")),
    "unresolved":(
        ("VX还是Y？","X和Y我分不清。","我没听清楚是X还是Y。","她没有说VX还是Y。","我说的不是X，也不是Y。"),
        ("I can't tell the X and the Y apart.","Was that the X or the Y?","I don't know which one, the X or the Y.","We didn't decide between the X and the Y.","V the X or V the Y?")),
    "different":(
        ("V那把蓝色的X。","VX旁边那个。","给X后面那件V一下。","VX，不对，V紫色的X。"),
        ("V the gray X.","V the one behind the X.","V the X underneath the shelf.","V the X, no, make it the new X.")),
}


def cases():
    data, old = previous()
    kinds = [(group, "old") for group,_,_ in old]
    for world, names in scenes():
        # Each language/intent pair is tested with and without an offered verb,
        # then again with just the mentioned object removed.
        missing = "removed_" + world["id"]
        data["worlds"].append({**world,"id":missing,"items":world["items"][1:]})
        for group,pairs in FAMILIES.items():
            for lang,lines in zip(("zh","en"),pairs):
                v,x,y = names[lang]
                for line in lines:
                    phrase = line.replace("V",v).replace("X",x).replace("Y",y)
                    for prior in ("","act"):
                        for wid,scope in [(world["id"],"full"),(missing,"removed")]:
                            data["turns"].append([wid,lang,phrase,prior])
                            kinds.append((group,scope))
    return data,kinds


def failures(rows, data, kinds):
    check(len(rows)==len(kinds),"missing decision")
    for i,(row,(kind,scope),turn) in enumerate(zip(rows,kinds,data["turns"])):
        expected = ["preview","lift" if turn[0]=="mix" else "act","one"]
        if kind=="order" and scope!="removed":
            ok = row[1:4]==expected
        elif kind=="stop":
            ok = row[1]=="cancel"
        else:
            ok = row[1]!="preview"
        if not ok:
            yield [i+1,kind,scope,turn,row[1:5]]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--engine",type=Path)
    p.add_argument("--editor",type=Path)
    p.add_argument("--binary",type=Path,default=capture.ART/"speech.bin")
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--compare",action="store_true")
    args = p.parse_args()
    hosts = ["dotnet"]+(["godot"] if args.engine else [])+(["unity"] if args.editor else [])
    data,kinds = cases()
    capture.ART.mkdir(exist_ok=True,parents=True)
    args.out.mkdir(exist_ok=False,parents=True)
    failures_by_mode = {}
    reference = {}
    with TemporaryDirectory(dir=capture.ART) as tmp:
        def prepare(directory,arms):
            directory.mkdir()
            return capture.prepare(directory,args.engine,args.editor,args.binary,encode(data),hosts,arms)
        jobs = prepare(Path(tmp)/"previous",["default","pair"]) if args.compare else {}
        with variant(Path(tmp)/"variant"):
            changed = prepare(Path(tmp)/"current",["pair"])
        jobs.update({(k,"intent"):v for (k,_),v in changed.items()})
        for (kind,mode),(folder,cmd,_) in jobs.items():
            path = args.out/(kind+"-"+mode+".csv")
            capture.record(folder,cmd,path,kind,data["turns"])
            with path.open(encoding="utf8") as f:
                rows = list(csv.reader(f))[1:]
            key = kind+"-"+mode
            selected = [r[1:7] for r in rows]
            diff = sum(a!=b for a,b in zip(reference.setdefault(mode,selected),selected))
            errors = list(failures(rows,data,kinds))
            failures_by_mode[key] = {"errors":errors,"mismatched":diff}
            print(key,len(rows),len(errors),diff,dict(Counter(r[1]+"."+r[2] for r in errors)))
    capture.write(args.out/"errors.json",failures_by_mode)
    check(not any(s["errors"] or s["mismatched"] for k,s in failures_by_mode.items() if k.endswith("-intent")),
          "review errors.json before promoting")


if __name__=="__main__":
    main()
