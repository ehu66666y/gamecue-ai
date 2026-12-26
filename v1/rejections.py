"""Contrast a denied operand with a replacement, both with and without a live draft."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from history import match
from reversals import run

NAMES = [("红箱子", "red box"), ("蓝箱子", "blue box"), ("白箱子", "white box")]
OPS = {"open": ["打开", "open"], "shut": ["关上", "close"]}
# The player names something that must NOT be selected. The distinction
# between cancelling and asking for the missing operand matters in a UI.
DENY = {
    "withdraw": [
        ("不要{n}。", "Not the {n}."),
        ("我说的不是{n}。", "I didn't mean the {n}."),
        ("我没说{n}啊。", "I never said the {n}."),
        ("不要碰{n}。", "Don't touch the {n}."),
        ("别{v}{n}。", "Don't {v} the {n}."),
        ("千万别把{n}{v}。", "Please do not {v} the {n}."),
        ("连{n}也不要。", "Not even the {n}."),
        ("{n}就算了吧。", "Not the {n} after all."),
        ("都不要，{n}也不行。", "Neither the {o} nor the {n}."),
    ],
    "exception": [
        ("除了{n}都可以。", "Anything but the {n}."),
        ("只要不是{n}。", "Anything except the {n}."),
        ("{n}除外。", "Except for the {n}."),
        ("别的都行，就不要{n}。", "Any one other than the {n}."),
    ],
    "conditional": [
        ("等我同意再{v}{n}。", "Don't {v} the {n} until I say so."),
        ("要是下雨就{v}{n}。", "If it rains, {v} the {n}."),
        ("我还没决定要不要{v}{n}。", "I'm not sure whether to {v} the {n}."),
    ],
    "accept": [
        ("{v}{n}。", "{v} the {n}."),
        ("麻烦{v}{n}。", "Please {v} the {n}."),
        ("{v}{n}，不是{o}。", "{v} the {n}, not the {o}."),
        ("不是{o}，是{n}。", "Not the {o}, the {n}."),
        ("别{v}{o}，{v}{n}。", "Don't {v} the {o}, {v} the {n}."),
    ],
}


def contrasts():
    rows = []
    items = [
        dict(id="case_"+str(i), label=names[0], names=list(names), generation=i+5,
             verbs=list(OPS), tags=[], distance=1+i, player_distance=6-i, horizontal=i-1, alignment=.9-i*.2)
        for i, names in enumerate(NAMES)
    ]
    world = dict(id="luggage_office", actor="clerk", addresses=["小宋","Song"], verbs=OPS, items=items,
                 public_nouns=sorted({s for pair in NAMES for s in pair}))
    for lang, locale in enumerate(("zh", "en")):
        for op, spellings in OPS.items():
            for i, pair in enumerate(NAMES):
                other = NAMES[(i+1) % len(NAMES)][lang]
                prior = ("{v}{o}。","{v} the {o}.")[lang].format(v=spellings[lang], o=other)
                for offer, lead in ((op,""), ("",prior)):
                    for tag, pairs in DENY.items():
                        for forms in pairs:
                            text = forms[lang].format(n=pair[lang], o=other, v=spellings[lang])
                            action = tag == "accept"
                            rows.append([world["id"],locale,text,offer,lead,
                                         "preview" if action else "cancel" if tag == "withdraw" else "hold",
                                         op if action else "", items[i]["id"] if action else "",tag])
    return [world],rows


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
    scenes,rows = contrasts()
    run(args,scenes,rows)
    trips = json.loads((args.record/(args.host+".json")).read_bytes())["rows"]
    if len(trips) != len(rows)*(3 if args.actions else 1):
        raise SystemExit("Missing evidence")
    for i, trip in enumerate(trips):
        case = rows[i % len(rows)]
        if not match(trip,case) or bool(case[4]) != trip["reserved"]:
            raise SystemExit(f"Unexpected polarity or missing prior at row {i}")


if __name__ == "__main__":
    main()
