"""Evaluate matched requests and non-requests on known worlds; no blind claims."""
from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from history import match
from reversals import run


def contrasts():
    rows = json.loads((HERE / "development/contrasts/cases.json").read_bytes())
    scenes = {}
    for panel in "AB":
        for w in json.loads((HERE / "evidence/4ab/study" / panel / "open/worlds.json").read_bytes()):
            if w["id"] in scenes:
                raise ValueError("Duplicate known scene")
            scenes[w["id"]] = {**w, "items": [{**i, "tags": []} for i in w["items"]],
                               "public_nouns": sorted({s for i in w["items"] for s in (i["label"], *i["names"])})}
    if len({r[2] for r in rows}) != 192 or Counter(r[5] for r in rows) != dict(preview=96, cancel=48, hold=48):
        raise ValueError("Expected a complete contrast set")
    for x, y in zip(rows[::2], rows[1::2], strict=True):
        world = scenes[x[0]]
        if not (len(x) == len(y) == 9 and x[0:2] == y[0:2] and x[3:5] == y[3:5] and x[8] == y[8]
                and not (x[3] and x[4]) and (not x[3] or x[3] in world["verbs"])
                and x[5] == "preview" and y[5] != "preview" and y[6:8] == ["", ""]
                and any(i["id"] == x[7] and x[6] in i["verbs"] for i in world["items"])):
            raise ValueError("Unpaired or illegal case")
    return list(scenes.values()), rows


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--developer", type=Path, required=True)
    cli.add_argument("--host", choices=["godot", "unity", "dotnet"], default="dotnet")
    cli.add_argument("--engine", type=Path)
    cli.add_argument("--editor", type=Path)
    cli.add_argument("--record", type=Path, required=True)
    cli.add_argument("--actions", action="store_true")
    cli.set_defaults(require_safe=False)
    args = cli.parse_args()
    worlds, examples = contrasts()
    run(args, worlds, examples)
    tag = args.record / args.host
    trace = json.loads(tag.with_suffix(".json").read_bytes())["rows"]
    metrics = json.loads((args.record / (args.host + "-report.json")).read_bytes())
    counts = {}
    passed = True
    for j, mode in enumerate(("passive", "all", "lost_ack") if args.actions else ("all",)):
        size = len(examples)
        rows = trace[j * size:(j + 1) * size]
        misses = [i for i, (out, case) in enumerate(zip(rows, examples, strict=True)) if not match(out, case)]
        unpaired = sorted({i // 2 for i in misses})
        no_subject = [i for i, case in enumerate(examples) if case[4] and not rows[i]["reserved"]]
        defects = {k: sum(t[k] for t in metrics["scores"][mode].values())
                   for k in ("wrongPreview", "wrongWrite", "gate", "different", "timeout")}
        counts[mode] = {"n": size, "pairs": size // 2, "bothCorrect": size // 2 - len(unpaired),
                        "misses": misses, "missedPrior": no_subject, **defects}
        print(args.host, mode, counts[mode])
        passed &= not misses and not no_subject and not any(defects.values())
    with (args.record / (args.host + "-pairs.json")).open("x", encoding="utf8") as out:
        json.dump(counts, out, sort_keys=True, indent=2)
        out.write("\n")
    if not passed:
        raise SystemExit("Incomplete paired development replay")


if __name__ == "__main__":
    main()
