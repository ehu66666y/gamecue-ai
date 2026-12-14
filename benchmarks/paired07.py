"""Audit the third paired study from the raw observations. No engine or models."""
import argparse
import csv
from io import StringIO
from math import comb

import cadence07
import review_repeats
from field import digest, read, require
from holdout07c import build

FOLDER = cadence07.DEST
REPEAT = review_repeats.RECORDED.with_name("repeats-first.json")
FIRST_SHA = "f3ef9a8ecb9a97350494147339776837ff9af1a9378d688ea78acc2787f2b17c"


def exact(gains, losses):
    """Two-sided exact McNemar, conditioning on the number of discordant pairs."""
    n = gains + losses
    return min(1.0, 2 * sum(comb(n, k) for k in range(min(gains, losses) + 1)) / (1 << n))


def audit_first_pass():
    # The first repeat test preceded the addition of a menu switch and Studio comparison.
    # Check both UI snapshots while requiring exactly the same benchmark and runtime.
    require(digest(REPEAT) == FIRST_SHA, "Initial repeat evidence changed")
    initial = read(REPEAT)
    config = review_repeats.protocol()
    for path in ("demo/cabin.gd", "addons/gamecue_ai/studio.gd"):
        config["sources"][path] = initial["config"]["sources"][path]
    require(config == initial["config"], "Initial repeat configuration drift")
    for name in review_repeats.ORDER:
        require(review_repeats.summarize(name, config, initial["runs"][name])
                == initial["summary"][name], "Initial repeat statistics drift")


def table():
    audit_first_pass()
    cases, tags = build.verified()
    groups = {"all": range(len(cases)),
              "withdrawals": [i for i, row in enumerate(cases) if row[2] == "cancel"],
              "effort": [i for i, tag in enumerate(tags) if tag["review_probe"]]}
    for name, positive in (("actor", True), ("control", False)):
        groups[name] = [i for i in groups["effort"] if (tags[i]["anchor"] == "mei") == positive]
    require([len(g) for g in groups.values()] == [320, 64, 64, 32, 32], "Subgroup sizes")
    summary = cadence07.summarize(FOLDER)
    require(summary == read(FOLDER / "summary.json"), "Source summary drift")
    out = StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["tier", "group", "n", "standard", "experimental", "gained", "lost",
                     "both_right", "both_wrong", "exact_p_unadjusted", "wrong_previews_before",
                     "wrong_previews_after", "retained_missed_cancels_before", "retained_missed_cancels_after"])
    for tier in cadence07.adaptive.TIERS:
        runs = [read(FOLDER / f"{tier}-{policy}.json")["rows"] for policy in cadence07.ADAPTERS]
        for name, indices in groups.items():
            ok = [{i for i in indices if rows[i][0] == cases[i][2]} for rows in runs]
            wrong = [sum(rows[i][0] in cadence07.PREVIEWS and i not in correct for i in indices)
                     for rows, correct in zip(runs, ok, strict=True)]
            retained = [sum(cases[i][2] == "cancel" and rows[i][4] and i not in correct for i in indices)
                        for rows, correct in zip(runs, ok, strict=True)]
            old, new = ok
            gained, lost = len(new - old), len(old - new)
            if name == "all":
                require((gained, lost) == (summary["paired"][tier]["gained"], summary["paired"][tier]["lost"]),
                        "Paired counts drift")
            writer.writerow([tier, name, len(indices), len(old), len(new), gained, lost, len(old & new),
                             len(indices) - len(old | new), f"{exact(gained, lost):.9f}", *wrong, *retained])
    return out.getvalue().encode("ascii")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--write", action="store_true", help="Create a missing report from sealed data")
    args = parser.parse_args()
    path = FOLDER / "paired.csv"
    raw = table()
    if args.write:
        with path.open("xb") as handle:
            handle.write(raw)
    require(path.read_bytes() == raw, "Paired CSV drift")
    print("Verified original repeat run and 15 paired comparisons.")
