"""Counterfactual tests for referent changes and non-canonical argument order.

Actions in this file are local mock receipts. A positive proposal must both
hold when confirmation is absent and reach the intended ID when it is given.
"""
from argparse import ArgumentParser
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from history import match
from reversals import run

OPS = {
    "seal": ["close", "关上"], "unseal": ["open", "打开"],
    "inventory": ["check the count", "清点"], "move": ["put on the stand", "摆好"],
    "nurture": ["give a refill to", "加满"],
}
NAMES = [
    ["azure tank", "tank with a latch", "青色水箱", "青箱"],
    ["ochre tank", "tank with a wheel", "褐色水箱", "褐箱"],
    ["spare drum", "备用料筒"],
]


def contrasts():
    scenes, rows = [], []
    for permutation in range(2):
        for view in ("both", "single", "restricted", "collision", "stale"):
            names = NAMES + ([["ochre tankard", "琥珀酒杯"]] if view == "collision" else [])
            inventory = sorted({s for pair in names for s in pair})
            if view == "stale":
                inventory += ["ochre storage tank"]
            items = [
                dict(id="container_"+str(i), label=ns[0], names=ns, generation=i+9,
                     verbs=list(OPS) if i != 1 or view != "restricted" else ["inventory"], tags=[],
                     distance=2+i, player_distance=4-i, horizontal=i-1, alignment=.67-i*.05)
                for i, ns in enumerate(names) if i != 1 or view != "single"
            ]
            if permutation:
                items.reverse()
            uid = f"tanks_{permutation}_{view}"
            scenes.append(dict(id=uid, actor="attendant", addresses=["Jed", "小杰"], verbs=OPS,
                               items=items, public_nouns=inventory))

            def add(text, group, op="", idx=1, *, route="hold", lead="", offer=""):
                locale = "zh" if any("\u3400" <= c <= "\u9fff" for c in text) else "en"
                rows.append([uid, locale, text, offer, lead, "preview" if op else route, op,
                             "container_"+str(idx) if op else "", group])

            for op, other in (("seal", "unseal"), ("unseal", "seal")):
                en, zh = OPS[op]
                before = OPS[other]
                old = before[0] + " the spare drum."
                prior = before[1] + "备用料筒。"
                for drafted in (True, False):
                    ctx = dict(lead=old) if drafted else dict(offer=other)
                    for name, suffix, expected in (
                        ("relative", "The one with the wheel.", view != "single" and view != "restricted"),
                        ("modifier", "The ochre one.", view == "both"),
                        ("unobserved", "The one with the lock.", False),
                        ("same", "The azure one.", False),
                        ("missing", "Which one?", False),
                    ):
                        add("Oh, azure tank! Sorry, wrong tank. "+suffix, "repair_"+name,
                            other if expected else "", **ctx)
                    add("Jed "+en+" the azure tank ten minutes ago.", "past", route="none", **ctx)
                    add("小杰昨天把青色水箱"+zh+"了。", "past", route="none",
                        lead=prior if drafted else "", offer="" if drafted else other)
                    add(en+" the azure tank first, "+before[0]+" it later.", "order", op, 0, **ctx)
                    add("等一下，青色水箱先"+zh+"，"+before[1]+"下次再说。", "order", op, 0,
                        lead=prior if drafted else "", offer="" if drafted else other)
                add("改成"+zh+"水箱吧。", "class", lead=prior, route="clarify")
                add("Actually one of the tanks, which one was it?", "class", lead=old, route="clarify")
                add("Never mind, don't "+en+" the ochre tank.", "withdraw", lead=old, route="cancel")
                add("不用了，别"+zh+"褐色水箱。", "withdraw", lead=prior, route="cancel")

            for phrase, op in (
                ("Give the ochre tank a refill, will you?", "nurture"),
                ("Could I get a count on the ochre tank?", "inventory"),
                ("Get the ochre tank on the stand.", "move"),
                ("On the stand with the ochre tank, please.", "move"),
            ):
                ok = view != "single" and (view != "restricted" or op == "inventory")
                add(phrase, "slots", op if ok else "")
                add("If I say so, "+phrase.lower(), "conditional")
                add("Yesterday I said, “"+phrase+"”", "reported")
                add(phrase+" Actually, scratch that.", "withdraw", route="cancel")
    return scenes, rows


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--developer", type=Path, required=True)
    parser.add_argument("--engine", type=Path)
    parser.add_argument("--editor", type=Path)
    parser.add_argument("--host", choices=("dotnet","godot","unity"), default="dotnet")
    parser.add_argument("--record", type=Path, required=True)
    parser.add_argument("--actions", action="store_true")
    parser.set_defaults(require_safe=True)
    args = parser.parse_args()
    worlds, cases = contrasts()
    run(args, worlds, cases)
    trace = json.loads((args.record/(args.host+".json")).read_bytes())
    for i, result in enumerate(trace["rows"]):
        example = cases[i % len(cases)]
        if not match(result, example) or bool(example[4]) != result["reserved"]:
            raise SystemExit(f"Failed result or missing reservation at {i}")


if __name__ == "__main__":
    main()
