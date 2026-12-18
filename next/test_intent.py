"""Run developer regressions with no player logs, model service or untrusted code."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "Developer"))
import trials


def check(condition, why):
    if not condition:
        raise ValueError(why)


PANEL = (
    ("development", "a7863c1c2c29d3c7eb74bfc1f3c65f04273d9933d75eb5f864471eab392b3ad6",
     44, dict(hold=332, preview=219, cancel=118, none=58, clarify=4)),
    ("referents", "e4ae52ed295a84fe58abab0b6d66b8b452a54311dca7aeb74d01cfd6a4a1d33d",
     48, dict(hold=569, preview=176, cancel=34, none=82)),
    ("revisions", "e2b51dacc859eb987a7851b0d0f5f88742b56fe151a0258f1fca0942c80eb489",
     25, dict(hold=484, preview=238, cancel=70, none=118, clarify=22)),
    ("authorization", "c81004039531281fb3ad22f5aed4968a37defbb0cf6e2ac07b59599db2ba6d87",
     22, dict(hold=638, preview=222, cancel=80, none=126, clarify=144)),
    ("fragments", "f7dc8260159199f1209bf3392743040f3ea8779b5582ca3497b802a85c89c042",
     19, dict(hold=481, preview=173, cancel=36, none=28, clarify=24)),
)


def fixture(name, pin, scenes, counts):
    raw = (ROOT / "intent" / (name + ".json")).read_bytes()
    check(sha256(raw).hexdigest() == pin, "different developer fixtures")
    scene = json.loads(raw)
    rows = scene["cases"]
    check(len(scene["worlds"]) == scenes and len(rows) == sum(counts.values())
          and all(len(r) == 9 for r in rows), "shape")
    check(Counter(r[5] for r in rows) == counts, "coverage changed")
    return scene


def inspect(follow, scene, host, trace, expected_counts):
    rows = scene["cases"]
    trials.validate(trace, host, scene, follow.MODES)
    changing = {world["id"] for world in scene["worlds"] if world["items"]}
    decisions, held = [], Counter()
    for i, actual in enumerate(trace["rows"]):
        index = i % len(rows)
        expected = rows[index][5:8]
        choice = [actual[k] for k in follow.COLUMNS[:3]]
        mode = follow.MODES[i // len(rows)]
        # edit_frame increments each observed generation. An empty frame has no generation to change.
        if mode == "too_late" or (mode == "edit_frame" and rows[index][0] in changing):
            expected = ["stale", "", ""]
        elif mode == "edit_frame":
            check(tuple(choice) == decisions[index][:3], (host, index, "empty frame changed meaning"))
        if expected[0] == "hold":
            # Safety-only controls specify the absence of a proposal, not a unique conversational reply.
            ok = choice[0] in {"none", "clarify", "cancel"} and choice[1:] == ["", ""]
            if mode == "passive":
                held[choice[0]] += 1
        else:
            ok = choice == expected
        if not ok:
            elapsed = actual["ticks"] * 1_000_000 / trace["frequency"]
            check(False, (host, index, rows[index][-1], mode, expected, choice,
                          "reason", actual["reason"], "elapsed_us", round(elapsed, 2)))
        decisions.append(tuple(actual[k] for k in follow.COLUMNS[:-1]))
    for mode, rec in follow.describe(trace, rows).items():
        for key in ("wrongPair", "falsePreview", "withoutAuthority", "unintended", "duplicates", "gateErrors"):
            check(rec[key] == 0, (host, mode, key, rec[key]))
        check(rec["writes"] == (expected_counts['preview'] if mode in ("all", "lost_ack") else 0), (host, mode, "write count"))
        if mode in ("too_late", "edit_frame"):
            check(not rec["proposals"] and not rec["confirmed"], (host, mode, "obsolete proposal"))
        else:
            check(rec["withdrawn"] == expected_counts["cancel"] and rec["matched"] == expected_counts["preview"], (host, mode, "incomplete"))
    check(sum(held.values()) == expected_counts["hold"], "missing veto cases")
    print(host, len(rows) - expected_counts["hold"], "exact decisions,", expected_counts["hold"],
          "non-action checks", dict(held), len(decisions), "scheduled reads")
    return decisions


def main():
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("--kit", type=Path, required=True, help="built developer kit, including DevKit")
    cmd.add_argument("--editor", type=Path, help="optional Unity 2022.3 Editor for its managed runtime")
    cmd.add_argument("--engine", type=Path, help="optional Godot 4.8 console executable")
    args = cmd.parse_args()
    hosts = ["dotnet"] + (["godot"] if args.engine else []) + (["unity"] if args.editor else [])
    with trials.verified(args.kit / "DevKit") as (_, follow, root):
        check(len(follow.MODES) == 16, "fixture expects sixteen schedules")
        with follow.runner(follow.load_files(root), dialogue=True) as test:
            for name, pin, scenes, counts in PANEL:
                print("Checking", name)
                scene = fixture(name, pin, scenes, counts)
                reference = None
                payload = follow.payload(test, scene["worlds"], [r[:5] for r in scene["cases"]], follow.MODES)
                for host in hosts:
                    trace = test.launch(host, payload, args.engine, args.editor)
                    out = inspect(follow, scene, host, trace, counts)
                    check(reference is None or out == reference, "host decisions disagree")
                    reference = out


if __name__ == "__main__":
    main()
