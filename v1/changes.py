"""Change the observation underneath an explicit correction. Only test-world data is mutated."""
from pathlib import Path
import argparse
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from reversals import contrasts, run


def mutate(scenes, turns):
    worlds = {w["id"]: w for w in scenes}
    changed, output = {}, []
    for row in turns:
        if row[-1] != "replace":
            continue
        source = worlds[row[0]]
        op, item = row[6:8]
        for kind in ("missing", "revoked", "shared"):
            key = (row[0],kind,item,op if kind == "revoked" else "")
            if key not in changed:
                group = [dict(x) for x in source["items"]]
                selected = next(x for x in group if x["id"] == item)
                if kind == "missing":
                    group.remove(selected)
                elif kind == "revoked":
                    if len(selected["verbs"]) < 2:
                        continue
                    selected["verbs"] = [v for v in selected["verbs"] if v != op]
                else:
                    # A different visible entity acquires all the same aliases,
                    # independent of distance or order. No arbitrary tie-break.
                    clone = {**selected, "id":"dup_"+item, "generation":selected["generation"]+1}
                    group.insert(0,clone)
                changed[key] = {**source, "id":"m"+str(len(changed)), "items":group}
            output.append([changed[key]["id"], *row[1:5], "hold", "", "", kind])
    return list(changed.values()), output


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--developer", type=Path, required=True)
    cli.add_argument("--host", choices=["godot","unity","dotnet"], default="dotnet")
    cli.add_argument("--engine", type=Path)
    cli.add_argument("--editor", type=Path)
    cli.add_argument("--actions", action="store_true")
    cli.add_argument("--record", type=Path)
    cli.set_defaults(require_safe=True)
    run(cli.parse_args(),*mutate(*contrasts()))
