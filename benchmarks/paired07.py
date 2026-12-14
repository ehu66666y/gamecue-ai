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
    # Preserve the three earlier recordings across successive opt-in menu changes.
    # Each one retains the same driver, measurements and source hashes it used.
    menu = REPEAT.with_name("repeats-menu.json")
    menu_sha = "f321cf679b3b74ca94fdfed49d1c5de0645d3981caad7a24618a9f418316efd1"
    scoped = REPEAT.with_name("repeats-scope.json")
    scoped_sha = "ec54f20b249be92e1903b82b7368cbe3acebe8865d26dfee9e3d430b2be3b92f"
    for archive, sha in ((REPEAT, FIRST_SHA), (menu, menu_sha), (scoped, scoped_sha)):
        require(digest(archive) == sha, f"Changed evidence in {archive.name}")
        initial = read(archive)
        config = review_repeats.protocol()
        for path in review_repeats.GROUNDED:
            del config["sources"][path]
        if archive == scoped:
            config["scriptSha256"] = "a6e48467dd0cad0efad58f207ae4dde982b8f50afc4707195746ec5b3f432ae2"
        else:
            config["scriptSha256"] = "8963a7908136cd7a0446008ec60c57aad12cd02c058a1c1cefb78541e2ab2aa9"
            for path in ("addons/gamecue_ai/scope.gd", "demo/scoped_session.gd"):
                del config["sources"][path]
        for path in ("demo/cabin.gd", "addons/gamecue_ai/studio.gd"):
            config["sources"][path] = initial["config"]["sources"][path]
        require(config == initial["config"], f"Configuration drift in {archive.name}")
        for name in review_repeats.ORDER:
            require(review_repeats.summarize(name, config, initial["runs"][name])
                    == initial["summary"][name], f"Statistics drift in {archive.name}")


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
