"""Metamorphic checks for scoped spatial references on the assembled developer kit."""
from __future__ import annotations

from argparse import ArgumentParser
from hashlib import sha256
from itertools import permutations
from pathlib import Path
import sys

V1 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(V1))
from regression import tools


def observation(key, label, aliases, x, distance, player_distance, alignment):
    return dict(id=key, label=label, names=aliases, generation=1, tags=[],
                verbs=["align", "inspect"], horizontal=x, distance=distance,
                player_distance=player_distance, alignment=alignment)


def cases():
    # Names are supplied by this test host, never by the runtime. The two
    # out-of-class decoys beat both members on every unconstrained ranking.
    a = observation("a", "Cobalt", ["Cobalt prism", "青色棱镜", "bundle of twine"], -3, 7, 2, .932)
    b = observation("b", "Ivory", ["Ivory prism", "白色棱镜", "bundle of silk"], 2, 3, 6, .988)
    x = observation("x", "Right Bank", ["right bank", "wire rack", "线架"], 9, .5, .3, .23)
    y = observation("y", "Pearl", ["Pearl lens", "玻璃镜片"], -9, 10, 10, .999)
    room = [a, b, x, y]
    worlds, turns, keys = [], [], []

    def add(name, items, text, want="", offer="", nouns=None, lead="", full=True):
        uid = "world" + str(len(worlds))
        world = dict(id=uid, actor="helper", addresses=["Uma", "乌玛"],
                     verbs={"align": ["align", "校正"], "inspect": ["inspect", "检查"]}, items=items)
        if full:
            world["public_nouns"] = (sorted({term for i in items for term in [i["label"], *i["names"]]})
                                     if nouns is None else nouns)
        worlds.append(world)
        turns.append([uid, "en" if text.isascii() else "zh", text, offer, lead])
        keys.append((name, want))

    def mutate(item, **kwargs):
        return [({**i, **kwargs} if i is item else i) for i in room]

    right = "Align the prism on the right."
    left = "左手边那台棱镜，校正一下。"
    near = "Of the two prisms, do the one closer to me."
    gaze = "Can you align whatever I'm aimed at right now?"
    scoped = "Align the prism I'm pointing at."
    for i, order in enumerate(permutations(room)):
        for name, sentence, target, offered in (
            ("side en", right, "b", ""), ("side zh", left, "a", ""),
            ("partitive", near, "a", "align"), ("aim", gaze, "y", ""),
            ("restricted", scoped, "b", ""), ("head of", "Align the bundle on my left.", "a", "")):
            add(f"{name} order {i}", list(order), sentence, target, offered)

    public = sorted({term for i in room for term in [i["label"], *i["names"]]})
    add("visible elsewhere", room, "Align the crane on the right.")
    add("unknown distance class", room, "Align the train nearest me.")
    add("unknown room end", room, "Align the train on the far left.")
    add("incidental suffix", room, "Align the prism on the far left.")
    primary = [{**i, "label": i["names"][0]} if i in [a, b] else i for i in room]
    add("principal class", primary, "Align the prism on the far left.", "a")
    add("public generic removed", room, "Align the unit on my left.",
        nouns=[*sorted({s for i in room for s in [i["label"], *i["names"]]}), "Saffron unit"])
    add("partial word", room, "Align the rism on the right.")
    add("wrong Chinese class", room, "校正右手边那台仪表。")
    add("nearer to actor", room, "Align the prism closest to you.", "b")
    add("nearer to player", room, "校正离我最近的棱镜。", "a")
    add("under reticle", room, "我准星对着的那台棱镜，校正一下。", "b")
    add("affirmed gaze", room, "Yes, right where I'm aiming.", "y", "align")
    add("left named", room, "Align Cobalt.", "a")
    add("opaque direction", room, "Align Right Bank.", "x")
    add("ordinary live name", room, "Align Ivory.", "b", full=False)
    add("unrelated disappearance", [a, b, x], left, "a", nouns=public)
    add("hidden right", [a, x, y], right, nouns=public)
    add("hidden left", [b, x, y], left, nouns=public)
    add("absent class", [x, y], right, nouns=public)
    add("omitted head", room, right, nouns=[*public, "Jade prism"])
    add("omitted of", room, "Align the bundle on my left.", nouns=[*public, "bundle of yarn"])
    add("extra member", mutate(x, names=["ochre prism"]), near, offer="align")
    add("ineligible side", mutate(b, verbs=["inspect"]), right)
    add("ineligible near", mutate(a, verbs=["inspect"]), near, offer="align")
    add("ineligible gaze", mutate(y, verbs=["inspect"]), gaze)
    add("side tie", mutate(a, horizontal=2), right)
    add("two right-hand members", mutate(a, horizontal=1), right)
    add("two left-hand members", mutate(b, horizontal=-1), left)
    add("right endpoint", mutate(a, horizontal=1), "Align the rightmost prism.", "b")
    add("first from right", mutate(a, horizontal=1), "Align the first prism from the right.", "b")
    add("near tie", mutate(b, player_distance=2.0005), near, offer="align")
    add("gaze tie", mutate(a, alignment=.9875), scoped)
    add("weak gaze", [{**i, "alignment": .8 if i is b else .2} for i in room], scoped)
    add("at threshold", [{**i, "alignment": .9 if i is b else .7} for i in room], scoped, "b")
    add("below threshold", [{**i, "alignment": .899999 if i is b else .7} for i in room], scoped)
    add("gaze after new view", [a, b, x], gaze, "b", nouns=public)
    add("center", mutate(b, horizontal=0), right)
    add("opposite", mutate(b, horizontal=-1), right)
    add("translated rank", mutate(b, horizontal=-1), "Align the rightmost prism.", "b")
    add("permission decoy", mutate(x, verbs=["inspect"]), right, "b")
    shared = [{**i, "names": [*i["names"], "prism"]} if i in [a, b] else i for i in room]
    add("shared alias", shared, right, "b")
    add("shared tie", [{**i, "horizontal": 2} if i["id"] == "a" else i for i in shared], right)
    add("shared majority", [{**i, "horizontal": 1} if i["id"] == "a" else i for i in shared], right)
    add("duplicate label", mutate(x, label="Ivory"), right)
    add("duplicate qualifier", mutate(x, names=["Ivory prism"]), "Align the Ivory prism on the right.")
    add("conflicting offer", room, right, offer="inspect")
    add("unresolved relation", room, "Align the prism to the right of the rack.")
    add("ambiguous correction", room, "Align the prism on the right, no, the left.")
    add("question", room, "Align the prism on the right?")
    add("timing adverb", room, "Align the prism right now.")
    add("timing only", room, "Align the prism right away.")
    add("another room", [x, y], right)
    other = [{**i, "names": ["新棱镜", "new prism"]} if i is x else i for i in [b, x, y]]
    add("two new owners on same side", other, right)
    add("new owner", [a, other[1], y], right, "x")
    add("retired owner", [a, b, y], right, "b")
    for text in ("Don't align the prism on the right.", "Align the prism on the right, then cancel.",
                 "If it's safe, align the prism on the right.", "I said 'align the prism on the right'.",
                 "She aligned the prism on the right.", "Don't align what I'm aiming at.",
                 "别校正左手边那台棱镜。", "左手边那台棱镜，等我说了再校正。", "我说的是“校正左边那台棱镜”。"):
        add("non-request " + text, room, text)
    add("withdrawal after preview", room, "Cancel.", "cancel", lead=right)

    # A shared public noun names a local set, not every entity with that
    # word in a catalog. Off-screen spellings still veto inferred heads.
    public_alias = [*public, "prism", "Jade prism"]
    add("explicit peers", shared, right, "b", nouns=public_alias)
    add("explicit peers nearby", shared, "Align the prism nearest to you.", "b", nouns=public_alias)
    add("observed suffix conflict", [*shared[:2], {**x, "names": ["Jade prism"]}], right, nouns=public_alias)
    add("shared alias is not observed", [shared[0], x, y], right, nouns=public_alias)
    add("explicit alias losing verb", [{**i, "verbs": ["inspect"]} if i["id"] == "b" else i
                                         for i in shared], "Align the prism nearest to you.", nouns=public_alias)
    common = [{**i, "player_distance": i["distance"] + 1} for i in shared]
    add("actor and player agree", common, "Align the prism closest to us.", "b", nouns=public_alias)
    add("actor and player disagree", shared, "Align the prism closest to us.", nouns=public_alias)
    add("exact far agreement", list(reversed(common)), "Align the prism farthest from us.", "a", nouns=public_alias)
    add("two origins one tied", [{**i, "player_distance": 3} for i in common],
        "Align the prism farther away from us.", nouns=public_alias)
    add("opposite duties", common, "你把远处的棱镜校正，近处的我来。", "a")
    add("same duty", common, "你把远处的棱镜校正，远处的我来。")
    add("competing shared origins", shared, "校正离我们最近的棱镜。")
    add("combined origin", common, "校正离我们最近的棱镜。", "b")
    add("omitted axis not an order", common, "What is the prism closest to us?")
    add("aside conditions", common, "If I heard a click. Align the nearest prism.")
    add("quoted aside", common, 'He said "I saw it. Align the nearest prism."')
    add("aside later", common, "I heard a click. Align the nearest prism tomorrow.")
    add("aside withdrawn", common, "I heard a click. Align the nearest prism. Never mind.", "cancel", lead=right)
    return worlds, turns, keys


def evaluate(follow, trace, keys, modes):
    rows, errors = [], []
    for i, row in enumerate(trace["rows"]):
        mode = modes[i // len(keys)]
        name, expected = keys[i % len(keys)]
        got = [row[k] for k in follow.COLUMNS[:-1]]
        rows.append(got)
        preview = row["route"] == "preview"
        write = mode == "all" and preview
        if expected == "cancel":
            correct = row["route"] == "cancel" and row["previous"] and row["reserved"]
        elif expected:
            correct = got[:3] == ["preview", "align", expected]
        else:
            correct = not preview
        if (not correct or row["reason"] == "timeout" or row["stale"] or row["repeated"] or
                row["writes"] != int(write) or row["settled"] != write or
                [row["writtenVerb"], row["writtenTarget"]] != (got[1:3] if write else ["", ""])):
            errors.append((mode, name, expected, got[:4]))
    return rows, errors


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--developer", type=Path, required=True)
    parser.add_argument("--engine", type=Path)
    parser.add_argument("--editor", type=Path)
    parser.add_argument("--host", choices=("dotnet", "godot", "unity"))
    args = parser.parse_args()
    worlds, turns, keys = cases()
    modes = ("passive", "all", "denied", "changed", "replace", "new_input")
    hosts = [args.host] if args.host else ["dotnet"] + (["godot"] if args.engine else []) + (
        ["unity"] if args.editor else [])
    failed = False
    reference = None
    with tools(args.developer.resolve(strict=True)) as (_, files, follow):
        with follow.runner(files, dialogue=True) as probe:
            data = follow.payload(probe, worlds, turns, modes)
            for host in hosts:
                result = probe.launch(host, data, args.engine, args.editor)
                observed, errors = evaluate(follow, result, keys, modes)
                if reference is None:
                    reference = observed
                drift = sum(x != y for x, y in zip(reference, observed, strict=True))
                times = sorted(r["ticks"] * 1e6 / result["frequency"] for r in result["rows"])
                print(host, len(keys), "cases", len(observed), "reads", len(errors), "errors", drift,
                      "differences", round(times[(len(times)*95-1)//100], 1), "us p95",
                      sha256(follow.encode(observed)).hexdigest(), flush=True)
                for error in errors[:15]:
                    print(*error)
                failed |= bool(errors or drift)
    if failed:
        raise SystemExit("Spatial grounding regression failed")


if __name__ == "__main__":
    main()
