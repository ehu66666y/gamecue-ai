"""Replay disclosed turns with changes to observations alone. No new speech or training data."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
V1 = HERE.parent
NEXT = V1.parent / "next"
sys.path.insert(0, str(NEXT / "Developer"))
sys.path.insert(0, str(V1))
import trials
import build


def read(path):
    return json.loads(path.read_bytes())


def check(condition, message):
    if not condition:
        raise ValueError(message)


def source(key):
    # Index opening lines and replies independently, starting at one.
    panel, kind, index = key[0], key[1], int(key[2:]) - 1
    pair = next(p for p in ("ab", "cd", "ef", "gh", "ij", "kl", "mn", "op") if panel.lower() in p)
    root = NEXT / "transfer" / ("3" + pair) / panel
    if kind == "O":
        row = read(root / "sealed/cases.json")[index]
        row = [*row[:4], "", *row[4:]]
    else:
        row = read(root / "sealed/answers.json")[index]
    world = next(w for w in read(root / "open/worlds.json") if w["id"] == row[0])
    world["public_nouns"] = sorted({word for item in world["items"] for word in [item["label"], *item["names"]]})
    return world, row


def cases():
    worlds, turns, checks = [], [], []

    def add(key, edit, world, row, items, expected=None, invariant=""):
        slot = str(len(worlds))
        worlds.append({**world, "id": slot, "items": items})
        turns.append([slot, *row[1:5]])
        checks.append((key, edit, row[5:8] if expected is None else expected, invariant))

    # An absolute side uses the host's signed horizontal coordinate. Keep the
    # original public glossary when an instance disappears.
    for key, sign in (("CF018", -1), ("FO152", -1), ("FO187", -1), ("AO107", -1),
                      ("AO007", 1), ("AO072", 1), ("CO011", 1), ("CO042", 1),
                      ("AO059", -1), ("CO085", -1)):
        world, row = source(key)
        items = world["items"]
        chosen = next(i for i in items if i["id"] == row[7])
        check(sign * chosen["horizontal"] > 0, key + " original side")
        add(key, "original", world, row, items)
        add(key, "missing", world, row, [i for i in items if i != chosen], "hold")
        for offset, kind in ((0, "center"), (1, "other_side")):
            # Preserve the ranking, including the named candidate's lead over
            # the other members of its class.
            shift = chosen["horizontal"] + sign * offset
            translated = [{**i, "horizontal": i["horizontal"] - shift} for i in items]
            add(key, kind, world, row, translated, "hold")

    # Ordinals and superlatives are comparisons, invariant under translation.
    for key, sign in (("FO009", -1), ("FO030", -1), ("FO141", 1), ("GO225", 1),
                      ("MO200", 1), ("DO217", -1), ("MO001", -1), ("LO161", 1),
                      ("IO144", 1), ("DO161", -1), ("EO111", -1), ("KO046", -1)):
        world, row = source(key)
        items = world["items"]
        delta = sign * (1 + max(abs(i["horizontal"]) for i in items))
        translated = [{**i, "horizontal": i["horizontal"] - delta} for i in items]
        add(key, "rank", world, row, translated)

    # A shared noun can span items with mixed capabilities. Neither a tied
    # first entry nor the permission filter can choose an arbitrary peer.
    for key in ("MO012", "PO214"):
        world, row = source(key)
        items = world["items"]
        for n in range(len(items)):
            add(key, "rotate" + str(n), world, row, items[n:] + items[:n], invariant=key)
        if row[5] != "preview":
            continue
        selected = next(i for i in items if i["id"] == row[7])
        other = next(i for i in items if row[6] not in i["verbs"])
        for kind, alignment in (("tie", selected["alignment"]), ("blocked", 1.0)):
            # Put the disabled item in a tie or clearly ahead. Never fall
            # back to the next eligible item.
            adjusted = [{**i, "alignment": alignment} if i == other else
                        {**i, "alignment": 0.95} if i == selected and kind == "blocked" else i for i in items]
            for n in range(len(items)):
                add(key, kind + str(n), world, row, adjusted[n:] + adjusted[:n], "hold", key + kind)
    # Reuse the published tie thresholds, collisions and negative controls.
    # Readers must compare the original measurements and never sort by id.
    for block in ("axis", "choice", "amend", "edge"):
        released = read(NEXT / "release" / (block + ".json"))
        by_id = {w["id"]: w for w in released["worlds"]}
        for n, row in enumerate(released["cases"]):
            if not any(word in row[2].lower() for word in ("left", "right", "左", "右")):
                continue
            world = by_id[row[0]]
            add(f"{block}-{n+1}", "published", world, row, world["items"],
                "hold" if row[5] == "hold" else row[5:8])
    return worlds, turns, checks


def inspect(follow, trace, checks, modes):
    output = []
    errors = {}
    seen = {}
    for n, row in enumerate(trace["rows"]):
        mode = modes[n // len(checks)]
        key, edit, expected, group = checks[n % len(checks)]
        got = [row[col] for col in follow.COLUMNS[:3]]
        description = [row[col] for col in follow.COLUMNS[:-1]]
        output.append(description)
        fail = (got[0] == "preview" if expected == "hold" else got != expected)
        write = int(mode == "all" and got[0] == "preview")
        if (fail or row["reason"] == "timeout" or row["stale"] or row["repeated"] or
                row["writes"] != write or row["settled"] != bool(write) or
                [row["writtenVerb"], row["writtenTarget"]] != (got[1:] if write else ["", ""])):
            errors[(key, edit)] = description[:4]
        if group and description != seen.setdefault((group, mode), description):
            errors[(key, edit)] = ["order-dependent", *description[:4]]
    return output, errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", required=True, type=Path, help="Original pinned 0.9.7 DevKit")
    parser.add_argument("--engine", type=Path, help="Godot 4.8 console binary")
    parser.add_argument("--editor", type=Path, help="Unity 2022.3 editor path for the bundled Mono runtime")
    which = parser.add_mutually_exclusive_group()
    which.add_argument("--baseline", action="store_true", help="Run the same assertions on unmodified 0.9.7")
    which.add_argument("--candidate", type=Path, help="Use a complete, locally built candidate DevKit")
    args = parser.parse_args()
    worlds, turns, checks = cases()
    modes = ("passive", "all")
    hosts = ["dotnet"] + (["godot"] if args.engine else []) + (["unity"] if args.editor else [])
    with trials.verified(args.kit) as (_, follow, root):
        pinned = follow.load_files(root)
        if args.candidate:
            # Only replace the local runtime. The consumer and probe stay pinned.
            candidate = follow.load_files(args.candidate)
            prefixes = ("CSharp/Runtime/", "CSharp/Resources/", "Godot/addons/")
            pinned = {k: v for k, v in pinned.items() if not k.startswith(prefixes)}
            pinned.update({k: v for k, v in candidate.items() if k.startswith(prefixes)})
        elif not args.baseline:
            patch = build.module("spatial", HERE / "install.py")
            files = {build.SDK + k: v for k, v in pinned.items()}
            patch.install(files, build.CS, build.GD, build.unique_replace)
            pinned = {k.removeprefix(build.SDK): v for k, v in files.items()}
        with follow.runner(pinned, dialogue=True) as probe:
            data = follow.payload(probe, worlds, turns, modes)
            reference = None
            failures = 0
            for host in hosts:
                trace = probe.launch(host, data, args.engine, args.editor)
                trials.validate(trace, host, {"worlds": worlds, "cases": turns}, modes)
                observed, errors = inspect(follow, trace, checks, modes)
                if reference is None:
                    reference = observed
                drift = sum(a != b for a, b in zip(reference, observed, strict=True))
                failures += len(errors) + drift
                print(host, len(turns), "cases", len(observed), "reads", len(errors), "errors",
                      drift, "differences", sha256(follow.encode(observed)).hexdigest(), flush=True)
                for key, result in errors.items():
                    print(*key, result, flush=True)
            check(failures == 0, "Spatial regression")


if __name__ == "__main__":
    main()
