"""Reproduce the exploratory veto audit on a managed or GDScript dialogue port.

This is a regression suite. Expectations were reviewed *after* discovery.
No accuracy estimate from these templates should be treated as a blind score.
"""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from history import match
from reversals import run

# Eight controls, including a follow-up that positively names one item and
# denies another. The remainder must not suggest any action or write.
ACTIVE = {
    0: ("open","red"), 1: ("open","blue"), 2: ("open","blue"),
    5: ("open","red"), 6: ("open","blue"), 7: ("shut","blue"),
    9: ("open","red"), 295: ("open","red"),
}


def contrasts():
    data = (HERE / "development/rejection_audit/utterances.json").read_bytes()
    if sha256(data).hexdigest() != "a5f635c3bbd71bcb2b3cda9bfab72854858dbd4a84ac5ad5a24bc10d3c6e7e94":
        raise ValueError("Unexpected veto inputs")
    phrases = json.loads(data)
    if len(phrases) != 370 or len(set(phrases)) != 370:
        raise ValueError("Missing or duplicated input")
    verbs = {"open": ["open","打开"], "shut":["close","关闭"], "move":["move","移动"]}
    items = [dict(id=color,label=color+" box",names=[zh+"箱子","box","箱子"],
                  generation=1,verbs=list(verbs),tags=[],distance=0,player_distance=0,
                  alignment=0,horizontal=0) for color,zh in [("red","红"),("blue","蓝")]]
    catalog = sorted({w for item in items for w in (item["label"],*item["names"])})
    scenes, cases = [], []
    for glossary in (True,False):
        name = "with_catalog" if glossary else "live_only"
        world = dict(id=name,actor="actor",verbs=verbs,items=items,addresses=[])
        if glossary:
            world["public_nouns"] = catalog
        scenes.append(world)
        for offer, prior in (("open",""), ("",phrases[5]), ("",phrases[0])):
            for i, phrase in enumerate(phrases):
                verb,target = ACTIVE.get(i,("",""))
                tag = name + ("_positive" if verb else "_veto")
                cases.append([name,"en" if phrase.isascii() else "zh",phrase,offer,prior,
                              "preview" if verb else "hold",verb,target,tag])
    return scenes,cases


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--developer",type=Path,required=True)
    cli.add_argument("--host",choices=("dotnet","godot","unity"),default="dotnet")
    cli.add_argument("--engine",type=Path)
    cli.add_argument("--editor",type=Path)
    cli.add_argument("--record",type=Path,required=True)
    cli.add_argument("--actions",action="store_true")
    cli.add_argument("--require-safe",action="store_true",default=True)
    args = cli.parse_args()
    scenes,cases = contrasts()
    run(args,scenes,cases)
    trace = json.loads((args.record/(args.host+".json")).read_bytes())["rows"]
    if len(trace) != len(cases) * (3 if args.actions else 1):
        raise SystemExit("Missing evidence")
    for k,record in enumerate(trace):
        case = cases[k % len(cases)]
        if not match(record,case) or record["reserved"] != bool(case[4]):
            raise SystemExit(f"Incorrect refusal, positive request or missing prior at row {k}")


if __name__ == "__main__":
    main()
