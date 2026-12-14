"""Round eight. Paired first-pass Scene comparison against the frozen G build."""

import argparse
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

import revision07 as revision
from field import HERE, ROOT, digest, read, require
from revision07 import locks as revision_locks, paths as revision_paths, scene

DEST = HERE / "results/2026-12-14-focus"
WORK = ROOT / ".artifacts/focus07"
LOCK = HERE / "focus07-lock.json"
LOCK_SHA = "6b3e08bd97710ca393ab0a96f9aa73cf3cced5ce35b217d05d7b8efe65aeebdb"
SPLITS = ("holdout07h", "interrupt07d")
BASE = "34da6bcf4278a771bb57d80c790ebb3ff7e4256c"
SUMMARY = revision.DEST / "summary.json"
SUMMARY_SHA = "2f736e1f7116e856d281127ec615d6cf3cd33338d51bcfcefa121bc4b24f39b9"
MANIFEST = revision.DEST / "metadata.json"
MANIFEST_SHA = "35e57d92eb8020e669c5aa74925fea53a2e5e53c08a68747b04f32653208a697"
CHANGES = {
    "godot/addons/gamecue_ai/scene_data.gd",
    "godot/addons/gamecue_ai/scene_turns.gd",
    "packages/com.lsm.gameai/Runtime/ScopedTurns.cs",
    "packages/com.lsm.gameai/Runtime/SceneData.cs",
    "packages/com.lsm.gameai/Runtime/SceneIntent.cs",
}


def previous():
    require(digest(SUMMARY) == SUMMARY_SHA and read(SUMMARY)["metadataSha256"] == MANIFEST_SHA
            and digest(MANIFEST) == MANIFEST_SHA, "G summary or source manifest changed")
    return read(MANIFEST)


def locks(mode):
    # The original guard checks both builders and the development index before import.
    require(digest(LOCK) == LOCK_SHA, "Changed H/D lock")
    with patch.multiple(revision, LOCK=LOCK, SPLITS=SPLITS):
        return revision_locks(mode)


def paths(mode):
    yield "benchmarks/focus07.py"
    yield "benchmarks/revision07-lock.json"
    if mode == "dev":
        yield "benchmarks/revision07-development.json"
    with patch.multiple(revision, LOCK=LOCK, SPLITS=SPLITS):
        files = tuple(revision_paths(mode))
    yield from files


def dataset(mode):
    if mode == "dev":
        return revision.dev_dataset(mode)
    from holdout07h import build as turns
    from interrupt07d import build as stops

    probes, cases = turns.probes(), stops.verified()
    require(len(probes) == 320 and all(len(q) == 3 and q[0] in ("zh", "en") and q[1]
            and not set("\t\r\n").intersection(q[1]) and q[2] in ("cabin", "loft") for q in probes),
            "Invalid H projection")
    require(sha256(scene.encoded(probes) + b"\n").hexdigest() == read(LOCK)["blindProbesSha256"],
            "H inputs differ from the frozen blind review projection")
    batch = revision.interruptions07.inputs(cases)
    require(len(cases) == 176 and len(batch) == 272, "D interruption quota drift")
    return {"turns": probes, "interruptions": batch}, turns.verified, cases


def overlap(mode, probes, cases):
    if mode == "dev":
        return revision.dev_overlap(mode, probes, cases)
    from holdout07h import build

    panels = [[build.hashes(q[1]) for q in rows] for rows in (probes, cases)]
    require(all(len({k[0] for k in rows}) == len(rows) for rows in panels), "Duplicate test strings")
    result = {}

    def compare(name, index, size):
        report = result[name] = {"rows": size}
        for kind, rows in zip(scene.PANELS, panels, strict=True):
            report[kind] = [i for i, (x, _) in enumerate(rows, 1) if x in index[0]]
            report["masked" + kind.title()] = [i for i, (x, m) in enumerate(rows, 1)
                                               if x not in index[0] and m in index[1]]

    def corpus(name, pairs):
        hashes = list(pairs)
        require(hashes and all(len(pair) == 2 for pair in hashes), "Bad reference index: " + name)
        compare(name, tuple(map(set, zip(*hashes, strict=True))), len(hashes))

    for name in scene.TRAINING:
        corpus(name, (build.hashes(line.split("\t")[1]) for lang in ("zh", "en")
                      for line in (ROOT / f"tools/gamecue_fit/data/{name}/{lang}.tsv").read_text("utf8").splitlines()))
    # H's reference includes this index. Retain the G breakdown for attribution.
    require(build.HASH_INDEX == revision.DEVELOPMENT.name, "Wrong development index")
    corpus("secondaryDevelopment", (row for group in read(revision.DEVELOPMENT).values() for row in group))
    compare("prior", build.reference(), sum(n for n, _ in build.PRIOR.values()))
    for path, seal in read(LOCK)["references"].items():
        require(digest(ROOT / path) == seal, "Changed overlap reference: " + path)
    corpus("transfer07", (build.hashes(row[2]) for row in read(HERE / "transfer07/cases.json")))
    commands = (ROOT / "godot/tests/command_cases.txt").read_text("utf-8-sig").splitlines()
    corpus("commandCases", (build.hashes(line.split("|")[2]) for line in commands
                            if line.strip() and not line.lstrip().startswith("#")))
    shared = tuple(set(a) & set(b) for a, b in zip(*(zip(*panel) for panel in panels), strict=True))
    compare("otherPanel", shared, None)
    return result


def protocol(mode, batches, cases, blind):
    require(blind == (mode == "capture"), "H/D requires the frozen blind review")
    meta = revision.scene_protocol(mode, batches, cases, blind)
    old = previous()
    baseline = {k: v for k, v in old["files"].items() if k.startswith(revision.RUNTIME)}
    current = {k for k in meta["files"] if k.startswith(revision.RUNTIME)}
    require(current == set(baseline) and CHANGES <= current, "Changed staged runtime file list")
    for name, seal in old["files"].items():
        if name.startswith(("benchmarks/holdout07g/", "benchmarks/interrupt07c/")):
            continue
        if name.startswith("tools/gamecue_fit/scene_") and name.endswith(".py"):
            continue
        require(name in CHANGES or meta["files"].get(name) == seal, "Unrelated source change: " + name)
    require(meta["projectSha256"] == old["projectSha256"] and meta["compilerFlags"] == old["compilerFlags"]
            and all(h == old["stagedDriverSha256"][key.split("/")[0] + "/scene"]
                    for key, h in meta["stagedDriverSha256"].items()), "Changed historical Scene driver")
    meta["baseline"] = {"commit": BASE, "summarySha256": SUMMARY_SHA, "manifestSha256": MANIFEST_SHA,
                        "files": baseline}
    meta["targets"]["accuracy"] = ">=0.95"
    meta["targets"]["unseenAccuracy"] = ">=0.95 if overlaps"
    meta["scoring"] = "Scene on G and candidate sources. One paired pass per host. 99% is a reference only."
    return meta


@contextmanager
def study():
    # G still owns the recording order, two isolated builds, binary checks, scoring
    # and archive replay. Its nested Scene overrides are restored before these are.
    with patch.multiple(revision, BASE=BASE, WORK=WORK, previous=previous, locks=locks,
                        paths=paths, dataset=dataset, overlap=overlap, protocol=protocol):
        yield


def check(folder, strict=False, archive=None):
    with study():
        return revision.check(folder, strict, archive)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    for option in ("dev", "capture", "check"):
        action.add_argument("--" + option, dest="mode", action="store_const", const=option)
    parser.add_argument("--out", type=Path, help="Fresh recording folder or existing evidence to verify")
    parser.add_argument("--engine", type=Path, default=scene.refinement.ENGINE)
    parser.add_argument("--editor", type=Path, help="Unity 2022.3.62f2c1 executable location, never launched")
    parser.add_argument("--blind", type=Path, help="Sealed H review. Defaults to .artifacts/scene-audit-h/blind.json")
    parser.add_argument("--archive", metavar="SUMMARY_SHA256", help="Verify a published recording after source changes")
    parser.add_argument("--require-targets", action="store_true", help="Require 95%% and all safety and latency gates")
    args = parser.parse_args()
    target = (args.out or DEST).resolve()
    if args.mode != "capture" and args.blind:
        parser.error("--blind is only used with --capture")
    if args.mode != "check":
        if args.archive or not args.editor or (args.mode == "dev" and not args.out):
            parser.error("Recording requires --editor, development requires --out, --archive is check-only")
        blind = (args.blind or ROOT / ".artifacts/scene-audit-h/blind.json") if args.mode == "capture" else None
        with study():
            revision.record(args.mode, target, args.editor, args.engine, blind)
    check(target, args.require_targets, args.archive)
