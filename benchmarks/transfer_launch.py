"""Replay the pinned B reader and the 0.7 launch candidate on fresh panel C."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
from unittest.mock import patch

if __package__:
    from . import transfer_revision as paired
else:
    import transfer_revision as paired


base = paired.base
require = base.require
ORIGINAL = "1016c43bb5477c9649b310fcc062f4208ecf2c17"
PUBLISHED = "934608b30f5ce49b3d9a9b8bd412597f24b057026f8134fb32e5d80ab8493537"
DEST = base.HERE / "results/2026-12-14-transfer-c"
FIGURE = base.ROOT / "docs/transfer-c.svg"
TOY = base.SCRATCH / "launch-toy"
SEAL = base.HERE / "transfer07c-protocol.json"
RUNNER = (*paired.RUNNER, "benchmarks/transfer_launch.py")
METHOD = {**paired.METHOD, "study": "GameCue Transfer 0.7C",
          "overlapReferences": ["transfer07", "transfer07b", paired.COMMANDS],
          "sensitivity": "omit each world in turn"}

# Keep the original functions and constants intact outside the scoped run.
_compare, _render, _summarize = paired.compare, paired.render, paired.summarize


def original(mode):
    """B's publication pins both prior panel references and the B candidate."""
    if mode == "dev":
        return {"commit": "private-mock", "runtime": paired.runtime_hashes(TOY / "baseline"),
                "cases": {key: base.digest(TOY / f"control-{key}.json") for key in ("a", "b")}}
    manifest = paired.DEST / "summary.json"
    metadata = paired.DEST / "metadata.json"
    require(base.digest(manifest) == PUBLISHED, "Unexpected published B summary")
    seal = base.read(manifest)["sha256"]["metadata.json"]
    require(base.digest(metadata) == seal, "Unexpected published B metadata")
    b = base.read(metadata)
    require(b["mode"] == "capture" and base.encode(b["method"]) == base.encode(paired.METHOD)
            and b["runner"] == base.hashes(paired.RUNNER), "Original paired replay changed")
    base.verify_hashes(b["candidate"], paired.RUNTIME, "B reader")
    protocol = b["data"][paired.PROTOCOL_FILE.name]
    require(base.digest(paired.PROTOCOL_FILE) == protocol, "Changed historical B seal")
    return {"commit": ORIGINAL, "summary": PUBLISHED, "metadata": seal, "runtime": b["candidate"],
            "cases": {"a": b["original"]["cases"], "b": b["data"]["cases.json"]},
            "protocol": protocol}


def panel(mode, anchor):
    dev = mode == "dev"
    data = TOY if dev else base.HERE / "transfer07c"
    commands = TOY / "command_cases.txt" if dev else base.ROOT / paired.COMMANDS
    files = ["worlds.json", "cases.json"] + ([] if dev else ["build.py", "README.md", "lock.json"])
    seals = {name: base.digest(data / name) for name in files}
    worlds, cases = (base.read(data / name) for name in files[:2])
    command_hash = base.digest(commands)
    if not dev:
        expected = {"version": "0.7C", "sha256": {
            "build.py": seals["build.py"], "lock.json": seals["lock.json"], paired.COMMANDS: command_hash,
        }}
        require(base.read(SEAL) == expected, "Unapproved C protocol, audit or command tests")
        lock = base.read(data / "lock.json")
        require(lock["sha256"] == {k: v for k, v in seals.items() if k != "lock.json"},
                "Changed C data, audit or documentation")
        audit = runpy.run_path(str(data / "build.py"))
        counts = audit["audit_cases"](cases, audit["audit_worlds"](worlds))
        require(len(worlds) == 4 and len(cases) == 256
                and base.encode(counts) == base.encode(lock["counts"]), "Wrong C shape or quotas")
        seals.update({SEAL.name: base.digest(SEAL), paired.PROTOCOL_FILE.name: anchor["protocol"]})
    seals[paired.COMMANDS] = command_hash

    # The B helper rejects any shared world IDs, normalized prompts or test keys.
    controls = commands.read_text("utf-8-sig")
    overlap = {}
    for key, name in (("a", "transfer07"), ("b", "transfer07b")):
        prior = TOY / f"control-{key}.json" if dev else base.HERE / name / "cases.json"
        require(base.digest(prior) == anchor["cases"][key], "Changed overlap reference " + name)
        previous = base.read(prior)
        require(dev or len(previous) == 256, "Wrong prior panel size")
        result = paired.overlap(cases, previous, controls)
        overlap.update({"distinctC": result["distinctB"], "distinct" + key.upper(): result["distinctA"],
                        "sharedWith" + key.upper(): result["sharedWithA"],
                        "sharedWorldIds" + key.upper(): result["sharedWorldIds"]})
        for label in ("commandRows", "distinctCommands", "sharedWithCommands"):
            overlap[label] = result[label]
    public = {"worlds": worlds, "turns": [row[:4] for row in cases]}
    payload = (json.dumps(public, ensure_ascii=False, separators=(",", ":"),
                          allow_nan=False) + "\n").encode("utf-8")
    fixed = {
        "mode": mode, "method": METHOD, "original": anchor, "runner": base.hashes(RUNNER),
        "data": seals, "overlap": overlap, "worldOrder": [w["id"] for w in worlds],
        "inputSha256": sha256(payload).hexdigest(),
    }
    return fixed, worlds, cases, payload


def compare(old, new, splits):
    table = _compare(old, new, splits)
    all_rows = table["all"]
    remaining = {}
    for world, row in table["world"].items():
        n = all_rows["n"] - row["n"]
        if n:
            net = all_rows["gained"] - all_rows["lost"] - row["gained"] + row["lost"]
            remaining[world] = round(100 * net / n, 2)
    table["omitWorldDeltaPoints"] = remaining
    values = remaining.values()
    table["sensitivityRangePoints"] = [min(values), max(values)] if remaining else None
    return table


def render(summary):
    """Relabel only the fixed captions from the hash-bound B template."""
    svg = _render(summary)
    for old, new in (
        ("HELD-OUT B  /  留出测试 B", "HELD-OUT C  /  留出测试 C"),
        ("TRANSFER B", "TRANSFER C"), ("两版都使用第二组题", "两版都使用第三组题"),
        ("A original  →  B revision", "B revision  →  C launch candidate"),
        ("A 旧版  →  B 修订版", "B 修订版  →  C 发布候选版"),
        (">B</text>", ">C</text>"), (">A</text>", ">B</text>"), ("A → B", "B → C"),
        ("correct only on B.", "correct only on C."), ("correct only on A.", "correct only on B."),
    ):
        require(old in svg or (summary["mode"] == "dev" and old.startswith("HELD-OUT")),
                "Unexpected paired figure template")
        svg = svg.replace(old, new)
    return svg


def summarize(folder, mode, archive=None):
    if mode == "capture":
        # The paired verifier also binds the historical B protocol and verifies
        # the archive digest before panel() can load the C audit.
        seal = base.read(folder / "metadata.json")["data"][SEAL.name]
        require(seal == base.digest(SEAL), "Changed C protocol seal")
    try:
        summary = _summarize(folder, mode, archive)
    except ValueError as exc:
        # Only current-run errors get relabelled. Errors about the historical
        # B seal or published B result must continue to identify that evidence.
        message = str(exc)
        if message.startswith(("Archived B ", "Changed B protocol,", "Changed stripped B ")):
            raise ValueError(message.replace(" B ", " C ", 1)) from exc
        raise
    # The generic scorer reports its own study title. Keep B's protocol
    # available for the historical seal and label this result explicitly.
    summary["study"] = METHOD["study"]
    return summary


def figure(folder, mode):
    return base.figure(folder, mode).with_name("transfer-c.svg") if mode == "dev" else FIGURE


def study():
    # Only the panel, baseline pointer, sensitivity calculation and labels vary.
    # Git extraction, source allowlist, builds, four replays, gates, joins and
    # archive validation all run through the original paired implementation.
    return patch.multiple(paired, ORIGINAL=ORIGINAL, TOY=TOY, original=original, panel=panel,
                          summarize=summarize, compare=compare, figure=figure, render=render)


def check(folder, strict=False, archive=None):
    mode = base.read(folder / "metadata.json")["mode"]
    require(mode in ("dev", "capture") and (mode == "capture" or not archive), "Wrong C split")
    chart = figure(folder, mode)
    expected = {"metadata.json", "input.json", "summary.json", *paired.ARMS}
    if mode == "dev":
        expected.add(chart.name)
    require({p.name for p in folder.iterdir()} == expected, "Incomplete or contaminated C evidence")
    for arm in paired.ARMS:
        require({p.name for p in (folder / arm).iterdir()} == {"godot.json", "unity.json"},
                "Incomplete or contaminated " + arm + " results")
    with study():
        summary = summarize(folder, mode, archive)
    require((folder / "summary.json").read_bytes() == base.encode(summary), "C summary mismatch")
    require(chart.read_bytes() == render(summary).encode("utf-8"), "C figure mismatch")
    print("Verified Transfer C", mode, "archive" if archive else "against current sources")
    print("summary.json SHA-256", base.digest(folder / "summary.json"))
    missed = []
    for host in base.HOSTS:
        for arm in paired.ARMS:
            record = summary[arm]["hosts"][host]
            m = record["all"]
            print(arm, host, *(f"{key}={m[key]['hits']}/{m[key]['n']}" for key in (
                "exact", "activeRecall", "cancelRecall", "falseAction", "wrongAction")),
                  "wrongTarget", m["wrongTarget"], "p95 us", m["askUs"]["p95"],
                  "missed", record["missedTargets"])
            if arm == "candidate":
                missed.extend(host + "." + key for key in record["missedTargets"])
        delta = summary["changes"][host]
        print(host, "paired on C", delta["all"], "omit one world", delta["sensitivityRangePoints"])
    require(not strict or not missed, "Launch candidate missed targets: " + ", ".join(missed))
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    for name in ("dev", "capture", "check"):
        mode.add_argument("--" + name, dest="mode", action="store_const", const=name)
    parser.add_argument("--editor", type=Path, help="Unity 2022.3.62f2c1 Editor/Unity.exe")
    parser.add_argument("--engine", type=Path, default=base.ENGINE, help="Godot 4.8 Windows console executable")
    parser.add_argument("--out", type=Path, help="Private --dev destination or --check source")
    parser.add_argument("--archive", metavar="SUMMARY_SHA256", help="Trusted C digest for historical --check")
    parser.add_argument("--require-targets", action="store_true", help="Require all candidate targets")
    args = parser.parse_args()
    if args.archive is not None and (args.mode != "check" or not base.DIGEST.fullmatch(args.archive)):
        parser.error("--archive needs --check and a lowercase 64-character SHA-256")
    if args.mode == "capture" and args.out:
        parser.error("--capture reserves the fixed C results directory")
    target = (args.out or DEST).resolve()
    if args.mode != "check":
        if not args.editor:
            parser.error("Recording needs --editor")
        if args.mode == "dev" and not args.out:
            target = base.SCRATCH / datetime.now(timezone.utc).strftime("dev-c-%Y%m%d-%H%M%S-%f")
        print("Recording Transfer C", args.mode, target, flush=True)
        with study():
            paired.record(args.mode, target, args.editor, args.engine)
    check(target, args.require_targets, args.archive)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError, OverflowError,
            subprocess.SubprocessError) as exc:
        sys.exit("Transfer C verification failed: " + str(exc))
