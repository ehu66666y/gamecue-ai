"""Run both 0.7 command readers on the same second, held-out panel."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
from unicodedata import normalize
from unittest.mock import patch

if __package__:
    from . import transfer_eval as base
    from .transfer_revision_chart import render
else:
    import transfer_eval as base
    from transfer_revision_chart import render


ROOT, HERE = base.ROOT, base.HERE
DEST = HERE / "results/2026-12-14-transfer-b"
FIGURE = ROOT / "docs/transfer-b.svg"
PROTOCOL_FILE = HERE / "transfer07b-protocol.json"
TOY = base.SCRATCH / "revision-toy"
ORIGINAL = "9eaf6c9190c2cd60be88d0cb9d03db5fe3f238db"
PUBLISHED = "0c46b7ff30832b93bfe57e0f38a8acc6e2e2bb1cdebd311b51d46947acfa8e2d"
ARMS = ("baseline", "candidate")
RUNTIME = (*base.GD, *base.CS)
RUNNER = (*base.RUNNER, "benchmarks/transfer_revision.py", "benchmarks/transfer_revision_chart.py")
ALLOWED = (
    "godot/addons/gamecue_ai/command_language.gd",
    "godot/addons/gamecue_ai/live_commands.gd",
    "packages/com.lsm.gameai/Runtime/CommandLanguage.cs",
    "packages/com.lsm.gameai/Runtime/LiveCommands.cs",
    "packages/com.lsm.gameai/Runtime/SceneData.cs",
    "packages/com.lsm.gameai/Runtime/SceneIntent.cs",
)
METHOD = {
    "study": "GameCue Transfer 0.7B", "order": list(ARMS),
    "allowedChanges": list(ALLOWED), "replay": base.PROTOCOL,
    "overlap": "NFKC, casefold, alphanumeric", "maximumOverlap": 0,
}
COMMANDS = "godot/tests/command_cases.txt"
RAW = ("metadata.json", "input.json", *(f"{arm}/{host}.json" for arm in ARMS for host in base.HOSTS))
require = base.require


def runtime_hashes(root):
    return {name: base.digest(root / name) for name in RUNTIME}


def original(mode):
    """Use the pinned A summary only as a chain of custody for source hashes."""
    if mode == "dev":
        return {"commit": "private-mock", "runtime": runtime_hashes(TOY / "baseline"),
                "cases": base.digest(TOY / "control-cases.json")}
    manifest = base.DEST / "summary.json"
    metadata = base.DEST / "metadata.json"
    require(base.digest(manifest) == PUBLISHED, "Unexpected original summary")
    seal = base.read(manifest)["sha256"]["metadata.json"]
    require(base.digest(metadata) == seal, "Unexpected original metadata")
    a = base.read(metadata)
    require(a["mode"] == "capture" and base.encode(a["protocol"]) == base.encode(base.PROTOCOL)
            and a["runner"] == base.hashes(base.RUNNER), "Original replay changed")
    base.verify_hashes(a["runtime"], RUNTIME, "original runtime")
    return {"commit": ORIGINAL, "summary": PUBLISHED, "metadata": seal,
            "runtime": a["runtime"], "cases": a["data"]["cases.json"]}


def original_blobs():
    """Extract only 30 pinned blobs. A different checkout, index or ref is unnecessary."""
    queries = "".join(f"{ORIGINAL}:{name}\n" for name in RUNTIME).encode("ascii")
    env = {**os.environ, "GIT_NO_LAZY_FETCH": "1", "GIT_ALLOW_PROTOCOL": "",
           "GIT_TERMINAL_PROMPT": "0", "GIT_OPTIONAL_LOCKS": "0"}
    result = subprocess.run(["git", "--no-replace-objects", "cat-file", "--batch"],
                            cwd=ROOT, input=queries, capture_output=True, timeout=30, env=env)
    require(result.returncode == 0 and not result.stderr, "Cannot read original commit locally")
    stream = BytesIO(result.stdout)
    for name in RUNTIME:
        header = stream.readline().split()
        require(len(header) == 3 and header[1] == b"blob" and re.fullmatch(b"[a-f0-9]{40}", header[0])
                and header[2].isdigit(), "Missing original blob: " + name)
        data = stream.read(int(header[2]))
        require(stream.read(1) == b"\n", "Truncated original blob: " + name)
        yield name, data
    require(not stream.read(), "Unexpected original blob data")


def compact(text):
    return "".join(c for c in normalize("NFKC", text).casefold() if c.isalnum())


def overlap(cases, previous, commands):
    """Only keys for the overlap audit are built from prior language material."""
    new = {compact(row[2]) for row in cases}
    old = {compact(row[2]) for row in previous}
    test = []
    for line in commands.splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        fields = line.split("|")
        require(len(fields) == 3, "Unexpected command test format")
        test.append(compact(fields[2]))
    worlds = {c[0] for c in cases}
    prior_worlds = {c[0] for c in previous}
    require(test and previous and "" not in new and len(new) == len(cases), "Invalid overlap inputs")
    counts = {
        "distinctB": len(new), "distinctA": len(old), "commandRows": len(test),
        "distinctCommands": len(set(test)), "sharedWorldIds": len(worlds & prior_worlds),
        "sharedWithA": len(new & old), "sharedWithCommands": len(new.intersection(test)),
    }
    require(not any(counts[k] for k in ("sharedWorldIds", "sharedWithA", "sharedWithCommands")),
            "Overlap across held-out panels or command tests")
    return counts


def panel(mode, anchor):
    dev = mode == "dev"
    data = TOY if dev else HERE / "transfer07b"
    prior = TOY / "control-cases.json" if dev else HERE / "transfer07/cases.json"
    commands = TOY / "command_cases.txt" if dev else ROOT / COMMANDS
    require(base.digest(prior) == anchor["cases"], "Original overlap reference changed")
    files = ["worlds.json", "cases.json"]
    if not dev:
        files += ["build.py", "README.md", "lock.json"]
    seals = {name: base.digest(data / name) for name in files}
    worlds, cases = (base.read(data / name) for name in files[:2])
    previous = base.read(prior)
    test_hash = base.digest(commands)
    if not dev:
        protocol = {
            "version": "0.7B", "sha256": {
                "build.py": seals["build.py"], "lock.json": seals["lock.json"], COMMANDS: test_hash,
            },
        }
        require(base.read(PROTOCOL_FILE) == protocol, "Unapproved B audit, lock or command tests")
        lock = base.read(data / "lock.json")
        require(lock["sha256"] == {k: v for k, v in seals.items() if k != "lock.json"},
                "Changed data, audit or documentation")
        audit = runpy.run_path(str(data / "build.py"))
        counts = audit["audit_cases"](cases, audit["audit_worlds"](worlds))
        require(len(worlds) == 4 and len(cases) == len(previous) == 256
                and base.encode(counts) == base.encode(lock["counts"]), "Wrong panel shape or counts")
        seals["transfer07b-protocol.json"] = base.digest(PROTOCOL_FILE)
    seals[COMMANDS] = test_hash
    checks = overlap(cases, previous, commands.read_text("utf-8-sig"))
    # Both processes per arm receive identical bytes. No prior utterances,
    # case labels or stratum names enter either host project.
    public = {"worlds": worlds, "turns": [row[:4] for row in cases]}
    payload = (json.dumps(public, ensure_ascii=False, separators=(",", ":"),
                          allow_nan=False) + "\n").encode("utf-8")
    fixed = {
        "mode": mode, "method": METHOD, "original": anchor, "runner": base.hashes(RUNNER),
        "data": seals, "overlap": checks, "worldOrder": [w["id"] for w in worlds],
        "inputSha256": sha256(payload).hexdigest(),
    }
    return fixed, worlds, cases, payload


def changes(anchor, candidate):
    base.verify_hashes(candidate, RUNTIME, "candidate")
    diff = sorted(name for name in RUNTIME if anchor["runtime"][name] != candidate[name])
    invalid = sorted(set(diff) - set(ALLOWED))
    require(not invalid, "Unrelated runtime changes: " + ", ".join(invalid))
    return diff


def prepare(work, arm, meta, engine, editor, payload):
    mode = meta["mode"]
    sandbox = work / arm
    project = sandbox / "source"
    stage = sandbox / "run"
    stage.mkdir(parents=True)
    hashes = meta["original"]["runtime"] if arm == "baseline" else meta["candidate"]
    if mode == "capture" and arm == "baseline":
        sources = original_blobs()
    else:
        root = ROOT if mode == "capture" else TOY / arm
        sources = ((name, (root / name).read_bytes()) for name in RUNTIME)
    for name, data in sources:
        require(sha256(data).hexdigest() == hashes[name], "Unexpected " + arm + " blob: " + name)
        base.write_new(project / name, data)
    for name in base.DRIVERS:
        base.write_new(project / name, (ROOT / name).read_bytes())
    # The original compiler/stager takes its root from the module global.
    # Restore it even on a compiler error. No tracked file is replaced.
    with patch.object(base, "ROOT", project):
        env, commands = base.prepare(stage, engine, editor, payload, {**hashes, **meta["runner"]})
    return env, commands


def same_environment(environments):
    def tools(env):
        built = {"LSM.GameAI.dll", "TransferReplay.exe"}
        return {**env, "sha256": {k: v for k, v in env["sha256"].items() if k not in built}}

    require(set(environments) == set(ARMS) and
            base.encode(tools(environments["baseline"])) == base.encode(tools(environments["candidate"])),
            "Compiler, engine or host environment changed across arms")


def figure(folder, mode):
    return base.figure(folder, mode).with_name("transfer-b.svg") if mode == "dev" else FIGURE


def record(mode, folder, editor, engine):
    chart = figure(folder, mode)
    require(not folder.exists() and not chart.exists(), "Recording destination already exists")
    anchor = original(mode)
    meta, _, cases, payload = panel(mode, anchor)
    meta["candidate"] = runtime_hashes(ROOT if mode == "capture" else TOY / "candidate")
    changes(anchor, meta["candidate"])
    base.SCRATCH.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=base.SCRATCH) as temporary:
        work = Path(temporary)
        commands = {}
        meta["environments"] = {}
        for arm in ARMS:
            env, commands[arm] = prepare(work, arm, meta, engine, editor, payload)
            meta["environments"][arm] = env
        same_environment(meta["environments"])
        meta["startedUtc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        # Reserve the only output location before the first observation.
        folder.mkdir(parents=True)
        base.write_new(folder / "metadata.json", base.encode(meta))
        base.write_new(folder / "input.json", payload)
        for arm in ARMS:
            for host in base.HOSTS:
                here = work / arm / "run" / host
                stdout = base.run(commands[arm][host], here)
                lines = [s for s in stdout.splitlines() if s.strip()]
                if host == "godot" and lines and lines[0].startswith("Godot Engine v" + base.GODOT):
                    lines.pop(0)
                require(lines == [f"GAMECUE_TRANSFER07 {host} rows={len(cases)}"],
                        f"Unexpected {arm} {host} output: {stdout[:500]}")
                require((here / "input.json").read_bytes() == payload, f"{arm} {host} input changed")
                name = host + ".json"
                base.write_new(folder / arm / name, (here / name).read_bytes())
    # Do not inspect scores between arms.
    summary = summarize(folder, mode)
    base.write_new(folder / "summary.json", base.encode(summary))
    base.write_new(chart, render(summary).encode("utf-8"))


def verify_metadata(meta, fixed, worlds, payload, archive):
    variable = {"candidate", "environments", "startedUtc"}
    require(set(meta) == set(fixed) | variable and
            base.encode({k: meta[k] for k in fixed}) == base.encode(fixed),
            "Changed B protocol, original, runner, inputs or order")
    diff = changes(fixed["original"], meta["candidate"])
    same_environment(meta["environments"])
    mode = fixed["mode"]
    if mode == "dev":
        require(runtime_hashes(TOY / "candidate") == meta["candidate"], "Stale private mock")
    for arm in ARMS:
        baseline = arm == "baseline"
        runtime = fixed["original"]["runtime"] if baseline else meta["candidate"]
        projected = {
            "mode": mode, "protocol": base.PROTOCOL, "data": fixed["data"],
            "runner": {name: fixed["runner"][name] for name in base.RUNNER},
            "runtime": runtime, "worldOrder": fixed["worldOrder"],
            "inputSha256": fixed["inputSha256"], "startedUtc": meta["startedUtc"],
            "environment": meta["environments"][arm],
        }
        # The old runtime is authenticated by A's pinned summary. Only the
        # candidate can be verified against today's source tree.
        pinned = baseline or mode == "dev" or archive
        base.validate_metadata(projected, mode, worlds, fixed["data"], payload, pinned)
    return diff


def compare(old, new, splits):
    """A matched pair is the same B utterance on the same host, never an A row."""
    before, after = old["flags"], new["flags"]
    pairs = base.paired(old["rows"], new["rows"], before, after)
    # The original helper names its first and second arguments after hosts.
    # Here the first argument is always the baseline, the second the revision.
    gained, lost = pairs["unityOnly"], pairs["godotOnly"]
    gained_set, lost_set = set(gained), set(lost)

    def counts(indices):
        plus = sum(i + 1 in gained_set for i in indices)
        minus = sum(i + 1 in lost_set for i in indices)
        return {"n": len(indices), "gained": plus, "lost": minus,
                "deltaPoints": round(100 * (plus - minus) / len(indices), 2)}

    result = {
        "all": counts(range(len(before))), "gainedRows": gained, "lostRows": lost,
        "bothCorrect": pairs["bothCorrect"], "bothWrongRows": pairs["bothWrong"],
        "agreement": pairs["agreement"], "changedDecisionRows": pairs["differentDecisionRows"],
        "changedReasonRows": pairs["differentReasonRows"],
        **{name: {key: counts(indices) for key, indices in table.items()}
           for name, table in splits.items()},
    }
    for key in ("falseAction", "wrongAction", "wrongTarget", "missedAction"):
        result[key] = {
            "introduced": [i for i, (a, b) in enumerate(zip(before, after), 1) if not a[key] and b[key]],
            "resolved": [i for i, (a, b) in enumerate(zip(before, after), 1) if a[key] and not b[key]],
        }
    return result


def summarize(folder, mode, archive=None):
    metadata = folder / "metadata.json"
    if archive is not None:
        manifest = folder / "summary.json"
        require(base.digest(manifest) == archive, "Archived B summary SHA-256 mismatch")
        require(base.read(manifest)["sha256"]["metadata.json"] == base.digest(metadata),
                "Archived B metadata SHA-256 mismatch")
    meta = base.read(metadata)
    if mode == "capture":
        # Bind the audit script's protocol seal to the evidence before loading it.
        require(meta["data"]["transfer07b-protocol.json"] == base.digest(PROTOCOL_FILE),
                "B protocol seal changed")
    fixed, worlds, cases, payload = panel(mode, original(mode))
    diff = verify_metadata(meta, fixed, worlds, payload, archive)
    require((folder / "input.json").read_bytes() == payload, "Changed stripped B payload")
    splits, data = base.breakdown(cases), {}
    summary = {
        "mode": mode, "study": METHOD["study"], "originalCommit": fixed["original"]["commit"],
        "worldOrder": fixed["worldOrder"], "overlap": fixed["overlap"], "changedSources": diff,
        "sha256": {name: base.digest(folder / name) for name in RAW},
    }
    for arm in ARMS:
        data[arm] = {}
        hosts = {}
        for host in base.HOSTS:
            raw = base.read(folder / arm / (host + ".json"))
            base.validate_raw(raw, host, cases)
            flags = [base.classify(c, r) for c, r in zip(cases, raw["rows"])]
            data[arm][host] = {"rows": raw["rows"], "flags": flags}
            hosts[host] = base.host_summary(worlds, cases, splits, raw, flags)
        g, u = data[arm]["godot"], data[arm]["unity"]
        summary[arm] = {"hosts": hosts, "paired": base.paired(g["rows"], u["rows"], g["flags"], u["flags"])}
    summary["changes"] = {host: compare(data["baseline"][host], data["candidate"][host], splits)
                          for host in base.HOSTS}
    return summary


def check(folder, strict=False, archive=None):
    mode = base.read(folder / "metadata.json")["mode"]
    require(mode in ("dev", "capture") and (mode == "capture" or not archive), "Wrong B split")
    chart = figure(folder, mode)
    expected = {"metadata.json", "input.json", "summary.json", *ARMS}
    if mode == "dev":
        expected.add("transfer-b.svg")
    require({p.name for p in folder.iterdir()} == expected, "Incomplete or contaminated B evidence")
    for arm in ARMS:
        require({p.name for p in (folder / arm).iterdir()} == {"godot.json", "unity.json"},
                "Incomplete or contaminated " + arm + " results")
    summary = summarize(folder, mode, archive)
    require((folder / "summary.json").read_bytes() == base.encode(summary), "B summary mismatch")
    require(chart.read_bytes() == render(summary).encode("utf-8"), "B chart mismatch")
    print("Verified Transfer B", mode, "archive" if archive else "against current sources")
    print("summary.json SHA-256", base.digest(folder / "summary.json"))
    missed = []
    for arm in ARMS:
        for host in base.HOSTS:
            record = summary[arm]["hosts"][host]
            m = record["all"]
            print(arm, host, *(f"{key}={m[key]['hits']}/{m[key]['n']}" for key in (
                "exact", "activeRecall", "cancelRecall", "falseAction", "wrongAction")),
                  "wrongTarget", m["wrongTarget"], "p95 us", m["askUs"]["p95"],
                  "missed", record["missedTargets"])
            if arm == "candidate":
                missed.extend(host + "." + key for key in record["missedTargets"])
    for host, comparison in summary["changes"].items():
        print(host, "paired on B", comparison["all"])
    require(not strict or not missed, "Transfer B candidate missed targets: " + ", ".join(missed))
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    for name in ("dev", "capture", "check"):
        mode.add_argument("--" + name, dest="mode", action="store_const", const=name)
    parser.add_argument("--editor", type=Path, help="Unity 2022.3.62f2c1 Editor/Unity.exe")
    parser.add_argument("--engine", type=Path, default=base.ENGINE, help="Godot 4.8 Windows console executable")
    parser.add_argument("--out", type=Path, help="Private --dev destination or --check source")
    parser.add_argument("--archive", metavar="SUMMARY_SHA256", help="Pinned B digest for historical --check")
    parser.add_argument("--require-targets", action="store_true", help="Require all candidate targets")
    args = parser.parse_args()
    if args.archive is not None and (args.mode != "check" or not base.DIGEST.fullmatch(args.archive)):
        parser.error("--archive needs --check and a lowercase 64-character SHA-256")
    if args.mode == "capture" and args.out:
        parser.error("--capture reserves the fixed B results directory")
    target = (args.out or DEST).resolve()
    if args.mode != "check":
        if not args.editor:
            parser.error("Recording needs --editor")
        if args.mode == "dev" and not args.out:
            target = base.SCRATCH / datetime.now(timezone.utc).strftime("dev-b-%Y%m%d-%H%M%S-%f")
        print("Recording Transfer B", args.mode, target, flush=True)
        record(args.mode, target, args.editor, args.engine)
    check(target, args.require_targets, args.archive)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError, OverflowError,
            subprocess.SubprocessError) as exc:
        sys.exit("Transfer B verification failed: " + str(exc))
