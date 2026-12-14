"""Adversarial checks against a synthetic pilot only. No inference or writes to the run."""

import argparse
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree

from audit import (HERE, POLICIES, ROOT, binaries, canonical, inputs, method_hash, read_bytes, require,
                   source_hashes, verify)
from run import commitment
from scoring import evaluate, references, times


def rejects(operation):
    try:
        operation()
    except ValueError:
        return
    raise RuntimeError("Audit accepted a mutation")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="A completed pilot directory")
    parser.add_argument("--snapshot", type=Path, help="Optional isolated build for that pilot")
    args = parser.parse_args()
    raw, checksum = commitment(args.out, None)
    require(raw["mode"] == "pilot", "run this self-test only on the synthetic pilot")
    rejects(lambda: commitment(args.out, "0" * 64))
    sources = source_hashes(args.snapshot or ROOT)
    require(method_hash(source_hashes()) == method_hash(sources), "method drift")
    if args.snapshot:
        require(binaries(args.snapshot) == raw["binaries"], "changed binary")
    directory = HERE / "pilot"
    reads = []
    original = Path.read_bytes

    def record(file):
        reads.append(file.name)
        return original(file)

    with patch.object(Path, "read_bytes", record):
        worlds, masked, batches, hashes = inputs(directory)
    require(reads == ["worlds.json", "masked.json"], "capture read an unauthorized data file")
    for lang, data in batches.items():
        batch = read_bytes(data)
        require(all(set(w) == {"id", "kind", "noun", "items"} and
                    all(set(i) == {"id", "label"} for i in w["items"]) for w in batch["worlds"]), "world schema")
        require(all(set(r) == {"index", "text", "world"} and
                    masked[r["index"]] == [r["world"], lang, r["text"]] for r in batch["rows"]), "masked schema")

    def audit(candidate):
        return verify(candidate, worlds, masked, hashes, sources)

    paired = audit(raw)
    reviewed = next(i for i, row in enumerate(raw["runs"][0]["rows"]) if row["review"] is not None)
    prefix = ("runs", 0, "rows", reviewed, "review")
    changes = [
        (("settings", "floor"), 6500), (("method",), "0" * 64),
        (("models", "zh"), "0" * 64), (("native", 0, 2), "0" * 64),
        (("inputs", "masked.json"), "0" * 64), (("runs", 0, "rows", 0, "index"), 999),
        (("runs", 0, "rows", 0, "group"), "unexpected"), (prefix, None),
        (prefix + ("gate",), "arbitrary"), (prefix + ("order",), []),
        (prefix + ("scores", 0), 10001), (prefix + ("labelsUs",), -1),
        (prefix + ("reply", "source"), "remote"), (prefix + ("reply", "choiceId"), "c9"),
        (prefix + ("reviewed", "target"), "missing"),
    ]
    for path, replacement in changes:
        broken = deepcopy(raw)
        node = broken
        for key in path[:-1]:
            node = node[key]
        node[path[-1]] = replacement
        rejects(lambda: audit(broken))
    missing = deepcopy(raw)
    missing["runs"][1]["rows"].pop()
    rejects(lambda: audit(missing))
    # Only after checking the sealed raw capture, load our synthetic pilot references.
    cases = references((directory / "cases.json").read_bytes(), masked, worlds)
    rejects(lambda: references(canonical(cases[::-1]), masked, worlds))
    rejects(lambda: references(canonical(cases[:-1]), masked, worlds))
    observations = {r["index"]: r["review"] for run in raw["runs"] for r in run["rows"]}
    totals = evaluate(range(len(masked)), cases, paired, observations)
    for policies, changeset in totals["changes"].items():
        a, b = (totals["policies"][p] for p in policies.split("_to_"))
        require(changeset["net"] == b["exact"] - a["exact"], "unbalanced corrections")
        require(changeset["false_previews_added"] - changeset["false_previews_removed"] ==
                b["false_previews"] - a["false_previews"], "unbalanced false proposals")
    for p in POLICIES:
        result = totals["policies"][p]
        require(sum(result["routes"].values()) == len(masked) and result["exact"] + result["errors"] == len(masked),
                "missing observations")
    # Exercise harmful changes even if a particular pilot run has none.
    a = {"route": "preview", "target": "a"}
    b = {"route": "preview", "target": "b"}
    c = {"route": "clarify", "target": None}
    artificial = [{"grammar": first, "bge": second, "selective": second, "all": second}
                  for first, second in [(a, b), (c, b), (b, a)]]
    refs = [["w", "zh", "x", route, target, "g"] for route, target in
            [("preview", "a"), ("clarify", ""), ("preview", "a")]]
    counts = evaluate(range(3), refs, artificial, [None] * 3)
    difference = counts["changes"]["grammar_to_bge"]
    require(difference["harmful"] == 2 and difference["helpful"] == 1 and
            counts["policies"]["bge"]["unrequested_previews"] == counts["policies"]["bge"]["wrong_targets"] == 1,
            "wrong-target and unwanted proposal accounting")
    require(times(range(1, 21))["p95_us"] == 19, "nearest-rank percentile")
    for name in ("review.svg", "review.zh-CN.svg"):
        chart = ElementTree.parse(args.out / name)
        require(any(checksum in text for text in chart.getroot().itertext()), "chart fingerprint")
    print("Pilot projection, tamper detection, reference alignment, paired counts and charts passed.")


if __name__ == "__main__":
    main()
