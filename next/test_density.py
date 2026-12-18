"""Measure the same owner and part requests in denser perceived scenes."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "Developer"))
import field
import role_check as roles
import trials

SIZES = (4, 16, 64, 128)
check = field.require


def distractor(slot, allowed):
    # Each decoy is nearby and permits the same verbs. Neither membership nor
    # verb availability distinguishes the correct object. Keep literal aliases
    # distinct so that the original supervision still applies.
    x = (slot % 7 - 3) * 0.14
    distance = 1.2 + slot * 0.009
    label = f"museum display {slot:03d}"
    return dict(id=f"display_{slot}", label=label, generation=17 + slot,
                names=[label, f"展架{slot:03d}"], verbs=sorted(allowed), distance=distance,
                player_distance=distance + 0.35, horizontal=x,
                alignment=round((1 - (x / distance) ** 2) ** 0.5, 5))


def expand(scene, size, reverse):
    items = scene["items"]
    extra = [distractor(i, scene["verbs"]) for i in range(size - len(items))]
    order = items + extra
    names = scene["public_nouns"] + [alias for item in extra for alias in item["names"]]
    check(len(order) == len({item["id"] for item in order}) == size, "wrong density")
    return dict(scene, id=f"s{size}_{int(reverse)}_" + scene["id"], public_nouns=names,
                items=list(reversed(order)) if reverse else order)


def build(reader, data):
    scenes = data["worlds"]
    cases = data["cases"]
    check(len(scenes) == 6 and len(cases) == 94 and
          Counter(r[5] for r in cases) == {"preview": 20, "hold": 74}, "unexpected panel")
    worlds, rows, tags, offsets = [], [], [], {n: [] for n in SIZES}
    for n in SIZES:
        for reverse in (False, True):
            worlds.extend(expand(world, n, reverse) for world in scenes)
    # Rotate the order of densities and which orientation comes first.
    # Each utterance and each position is present at all four sizes.
    for i, row in enumerate(cases):
        for n in SIZES[i % 4:] + SIZES[:i % 4]:
            first = len(rows)
            for turn in range(2):
                offsets[n].append(len(rows))
                rows.append([f"s{n}_{(i + turn) % 2}_" + row[0], *row[1:]])
                tags.append(dict(commandIndex=first, test="reversed" if turn else "command"))
    return worlds, rows, tags, offsets


def summarize(follow, trace, worlds, rows, tags, offsets, reference):
    name = trace["host"]
    result, decisions = roles.analyze(follow, name, trace, worlds, rows, tags, reference, None)
    result["decisionDigest"] = field.pin(field.encode(decisions))
    result["frequency"] = trace["frequency"]
    result["levels"] = {}
    for limit, ix in offsets.items():
        ticks = [trace["rows"][i]["ticks"] for i in ix]
        chosen = [trace["rows"][i] for i in ix]
        correct = sum([r[k] for k in follow.COLUMNS[:3]] == rows[i][5:8]
                      for r, i in zip(chosen, ix) if rows[i][5] == "preview")
        vetoes = sum(r["route"] in ("none", "clarify") and rows[i][5] == "hold"
                     for r, i in zip(chosen, ix))
        samples = field.distribution({**trace, "rows": chosen})
        # Setup is shared by all sizes, count it once in the top-level report.
        samples.pop("setupUs")
        result["levels"][str(limit)] = dict(ticks=ticks, pairs=correct, withheld=vetoes, times=samples)
    return result, decisions


def measure(kit, engine=None, editor=None):
    hosts = ["dotnet"] + (["godot"] if engine else []) + (["unity"] if editor else [])
    blob = (kit / "parts/catalog.json").read_bytes()
    check(field.pin(blob) == field.pin((HERE / "Developer/parts/catalog.json").read_bytes()),
          "different component fixtures")
    payload = json.loads(blob)
    with trials.verified(kit / "DevKit") as (reader, follow, root):
        worlds, rows, probes, offsets = build(reader, payload)
        report = dict(format="gamecue.density.v1", kit=field.KIT, cases=len(payload["cases"]),
                      frames=len(worlds), modes=list(roles.MODES), perSchedule=len(rows),
                      source=field.pin(blob), script=field.pin(Path(__file__).read_bytes()),
                      hosts={}, passed=True)
        reference = None
        with follow.runner(follow.load_files(root), dialogue=True) as runner:
            job = follow.payload(runner, worlds, [r[:5] for r in rows], roles.MODES)
            report["payload"] = field.pin(field.encode(job))
            for name in hosts:
                result, votes = summarize(follow, runner.launch(name, job, engine, editor),
                                          worlds, rows, probes, offsets, reference)
                if reference is None:
                    reference = votes
                report["hosts"][name] = result
                report["passed"] &= all(result["checks"].values())
                for n, group in result["levels"].items():
                    print(name, n, "items.", group["pairs"], "/40 pairs.",
                          group["withheld"], "/148 holds. P95 (us)", group["times"]["p95Us"])
    return report


def main():
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("--kit", type=Path, required=True, help="built developer kit containing DevKit")
    cmd.add_argument("--engine", type=Path)
    cmd.add_argument("--editor", type=Path, help="Unity bundled Mono")
    cmd.add_argument("--out", type=Path, required=True)
    args = cmd.parse_args()
    check(not args.out.exists(), "choose a new output path")
    report = measure(args.kit, args.engine, args.editor)
    print("SHA256", field.save(args.out, report))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
