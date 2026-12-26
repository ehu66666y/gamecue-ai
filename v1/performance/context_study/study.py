"""Freeze A2 before authoring, capture all arms once, or verify a sealed study offline."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
V1 = HERE.parents[1]
PREVIOUS = HERE.parent / "rehearsal"
sys.path[:0] = [str(HERE), str(PREVIOUS)]
import ballot
from ballot import require
import replay
from replay import ev, build

ARMS = ("nominated", "nominated-compact", "nominated-directed")
BGE = "b6a17ea36a2961f946861c805c5e94e2726ca3eb943868d79ee3f9cb75eef14a"
NOMIC = "ea7ff2c98912f3d021b6b76ae7a0f6df055f4fb36d09c5ccc10b165da62265e2"
BASE = ("freeze.json", "blocked.sha256", "contexts.tsv", "author.tsv", "writer.json", "blind.tsv",
        "review.tsv", "delivery.json", "delivery.tsv", "encoders.json", "sealed.json")
ALL = BASE + tuple(arm + ".tsv" for arm in ARMS) + ("summary.json",)


def put(path, value):
    with path.open("xb") as stream:
        stream.write(value if isinstance(value, bytes) else ev.encode(value))


def load(path):
    return json.loads(path.read_bytes())


def pins(root, names):
    return {name: ev.sha(root / name) for name in names}


def identity():
    plan = pins(HERE, ["PROTOCOL.md", "PROTOCOL.zh-CN.md", "study.py", "ballot.py"])
    libs = pins(PREVIOUS, ["form.py", "evaluate.py", "replay.py"])
    return {"method": plan, "libraries": libs, "arms": list(ARMS),
            "encoders": [BGE, NOMIC], "prefixes": {NOMIC: "clustering: "}, "threads": 4}


def blocked():
    rows = ev.read_inputs(replay.A1 / "contexts.tsv")
    keys = {sha256(row[k].encode("ascii")).hexdigest() for row in rows for k in ("beat", "scene", "tone")}
    return ("\n".join(sorted(keys)) + "\n").encode("ascii")


def context(root):
    return ballot.inputs(root / "contexts.tsv", root / "blocked.sha256")


def writer(root):
    rows = context(root)
    ballot.labels(root / "author.tsv", writer=True)
    return (rows, pins(root, ("freeze.json", "contexts.tsv", "author.tsv", "blocked.sha256")))


def inputs(root):
    rows, approved = writer(root)
    require(load(root / "writer.json") == approved, "Writer inputs changed")
    require((root / "blind.tsv").read_bytes() == ballot.blind_copy(rows), "Blinded order changed")
    opinions = ballot.restore(rows, ballot.labels(root / "review.tsv", writer=False))
    return rows, ballot.labels(root / "author.tsv", writer=True), opinions


def profile(rows):
    return {"version": 1, "prefixes": {NOMIC: "clustering: "},
            "tones": {row["tone"]: row["tone"].replace("_", " ") for row in rows}}


def staging(api, dev, app, arm, masked, delivery):
    # The player build uses a random save namespace. In the study only, each
    # arm already runs beneath a fresh temporary OS profile. Keep an arm's
    # namespace stable across builds, and seal the complete resulting file.
    import re

    project = replay.prepare(api, dev, app, arm, masked, delivery)
    file = app / "project.godot"
    key = sha256(("A2-" + arm).encode("ascii")).hexdigest()[:24].encode("ascii")
    stable, matches = re.subn(
        rb'(?m)^config/custom_user_dir_name="GameCuePerformance-[a-f0-9]{24}"$',
        b'config/custom_user_dir_name="GameCuePerformance-' + key + b'"', file.read_bytes())
    require(matches == 1, "Unexpected save namespace")
    file.write_bytes(stable)
    project["project.godot"] = ev.sha(file)
    return project


def probe(args):
    dev = args.developer.resolve(strict=True)
    engine = args.engine.resolve(strict=True)
    worker = args.story.resolve(strict=True)
    # Only a trusted, locally assembled Developer tree is executable.
    contents = build.assemble(dev / (build.GD + "speech.bin"))
    build.verify(contents, dev)
    api = runpy.run_path(str(dev / "performance/check.py"))
    api["verify_story"](worker)
    old = load(replay.A1 / "freeze.json")
    runtime = {"engine": ev.sha(engine), "worker": ev.sha(worker / "StoryWorker.exe"),
               "manifest": ev.sha(worker / "manifest.json"), "model": load(worker / "manifest.json")["model"]["sha256"]}
    require(all(runtime[k] == old[k] for k in runtime), "Use the pinned A1 CPU setup")
    native = args.runtime.resolve(strict=True)
    with tempfile.TemporaryDirectory(dir=args.study.parent) as path:
        example = {}
        for arm in ARMS:
            project = staging(api, dev, Path(path) / arm, arm, ev.scrub([]), b"GCVM1\nneutral\t?\n")
            example[arm] = sha256(ev.encode(project)).hexdigest()
    config = {**identity(), **runtime, "developer": ev.sha(dev / build.LEDGER),
              "templates": example, "blocked": sha256(blocked()).hexdigest(),
              "native": pins(native, sorted(p.name for p in native.iterdir() if p.is_file()))}
    return config, api, dev, engine, worker, native


def freeze(args):
    root = args.study
    root.parent.mkdir(exist_ok=True, parents=True)
    config, *_ = probe(args)
    root.mkdir(exist_ok=False)
    put(root / "blocked.sha256", blocked())
    put(root / "freeze.json", {"config": config, "at": datetime.now(timezone.utc).isoformat()})
    print("Freeze", ev.sha(root / "freeze.json"))


def prepare(args):
    root = args.study
    config, api, dev, engine, _, native = probe(args)
    require(config == load(root / "freeze.json")["config"], "Frozen configuration changed")
    rows, _, _ = inputs(root)
    put(root / "delivery.json", profile(rows))
    # Send the encoder no contexts, preferences or scene identifiers.
    command = [sys.executable, "-I", "-S", "-B", "-X", "utf8", dev / "performance/delivery/build_table.py",
               "--profile", root / "delivery.json", "--state", args.state.resolve(strict=True),
               "--only", BGE, "--only", NOMIC, "--cache", args.cache.resolve(), "--threads", "4",
               "--engine", engine, "--runtime", native, "--out", root / "delivery.tsv"]
    result = subprocess.run(command, stdout=subprocess.PIPE, timeout=240, check=True)
    info = json.loads(result.stdout)
    put(root / "encoders.json", info)
    delivery = replay.checked_delivery(root / "delivery.tsv", info["sha256"])
    with tempfile.TemporaryDirectory(dir=root.parent) as path:
        projects = {arm: staging(api, dev, Path(path) / arm, arm, ev.scrub(rows), delivery) for arm in ARMS}
    put(root / "sealed.json", {"digests": pins(root, BASE[:-1]), "projects": projects,
                               "time": datetime.now(timezone.utc).isoformat()})
    print("Sealed", ev.sha(root / "sealed.json"), info["counts"])


def measure(root):
    rows, preferences, second = inputs(root)
    sealed = load(root / "sealed.json")
    config = load(root / "freeze.json")["config"]
    require(all(config[k] == value for k, value in identity().items()), "Study code changed")
    require((root / "blocked.sha256").read_bytes() == blocked(), "Exclusion drift")
    require(sealed["digests"] == pins(root, BASE[:-1]), "Input drift")
    require(set(sealed["projects"]) == set(ARMS), "Incomplete arm set")
    require(load(root / "delivery.json") == profile(rows), "Profile drift")
    info = load(root / "encoders.json")
    table = replay.checked_delivery(root / "delivery.tsv", info["sha256"])
    require([s["model"] for s in info["sources"]] == [BGE, NOMIC], "Encoder drift")
    require([line.split("\t")[0] for line in table.decode("ascii").splitlines()[1:]] ==
            sorted({r["tone"] for r in rows}), "Hint table vocabulary mismatch")
    for arm, project in sealed["projects"].items():
        require(project["cues.tsv"] == sha256(ev.scrub(rows)).hexdigest(), "Input not masked")
        if arm.endswith("directed"):
            require(project["delivery.tsv"] == info["sha256"], "Delivery artifact drift")
    scores = replay.score(root, rows, preferences)
    require(set(scores) == {"local", *ARMS}, "Missing arm")
    for arm, report in scores.items():
        name = ARMS[0] if arm == "local" else arm
        run = ev.runs(root / (name + ".tsv"), rows)
        actual = run["local" if arm == "local" else "review"]
        report["second"] = ev.grade(actual, second)
        report["beginUs"] = ev.timing([int(x["begin_us"]) for x in actual])
        report["byFactor"] = {}
        for factor in sorted(set(ballot.AXES)):
            idx = [i for i in range(len(actual)) if ballot.AXES[i//2] == factor]
            poses = [actual[i] for i in idx]
            report["byFactor"][factor] = {
                **ev.grade(poses, [preferences[i] for i in idx]), "pairs": len(idx)//2,
                "changes": sum(a["pose"] != b["pose"] for a, b in zip(poses[::2], poses[1::2], strict=True)),
                "secondCorrect": sum(actual[i]["pose"] == second[i] for i in idx),
                "authorReaderAgree": sum(preferences[i] == second[i] for i in idx)}
    return {"arms": scores, "authorReaderAgree": sum(a == b for a, b in zip(preferences, second, strict=True)),
            "rows": len(rows), "secondLifts": second.count("index_raise")}


def ledger(root):
    require(set(p.name for p in root.iterdir()) <= {*ALL, "SHA256SUMS.txt"}, "Unexpected output")
    return "".join(f"{ev.sha(root / name)}  {name}\n" for name in sorted(ALL)).encode("ascii")


def run(args):
    root = args.study
    config, api, dev, engine, worker, _ = probe(args)
    require(config == load(root / "freeze.json")["config"], "Configuration changed")
    rows, _, _ = inputs(root)
    sealed = load(root / "sealed.json")
    require(sealed["digests"] == pins(root, BASE[:-1]), "Input drift")
    require(set(p.name for p in root.iterdir()) == set(BASE), "Use a fresh sealed panel")
    delivery = replay.checked_delivery(root / "delivery.tsv", ev.sha(root / "delivery.tsv"))
    with tempfile.TemporaryDirectory(dir=root.parent) as scratch:
        for arm in ARMS:
            app = Path(scratch) / arm
            project = staging(api, dev, app, arm, ev.scrub(rows), delivery)
            require(project == sealed["projects"][arm], "Project changed")
            print("Running", arm, flush=True)
            replay.capture(api, Path(scratch), engine, app, worker, root / (arm + ".tsv"))
    put(root / "summary.json", measure(root))
    put(root / "SHA256SUMS.txt", ledger(root))
    print("Ledger", ev.sha(root / "SHA256SUMS.txt"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cli = parser.add_subparsers(dest="verb", required=True)
    for name in ("freeze", "writer", "prepare", "run", "verify"):
        sub = cli.add_parser(name)
        sub.add_argument("--study", type=Path, required=True)
        if name != "freeze":
            sub.add_argument("--pin", required=True)
        if name in {"freeze", "prepare", "run"}:
            for folder in ("developer", "engine", "story", "runtime"):
                sub.add_argument("--" + folder, type=Path, required=True)
        if name == "prepare":
            sub.add_argument("--state", type=Path, required=True)
            sub.add_argument("--cache", type=Path, required=True)
    args = parser.parse_args()
    root = args.study.resolve()
    args.study = root
    if args.verb == "freeze":
        return freeze(args)
    anchor = {"writer": "freeze.json", "prepare": "writer.json", "run": "sealed.json", "verify": "SHA256SUMS.txt"}
    require(ev.sha(root / anchor[args.verb]) == args.pin, "External pin mismatch")
    if args.verb == "writer":
        require(load(root / "freeze.json")["config"]["blocked"] == ev.sha(root / "blocked.sha256"), "Blocked inputs changed")
        rows, votes = writer(root)
        put(root / "writer.json", votes)
        put(root / "blind.tsv", ballot.blind_copy(rows))
        print("Writer", ev.sha(root / "writer.json"))
    elif args.verb == "prepare":
        prepare(args)
    elif args.verb == "run":
        run(args)
    else:
        require(ledger(root) == (root / "SHA256SUMS.txt").read_bytes(), "Ledger mismatch")
        require(ev.encode(measure(root)) == (root / "summary.json").read_bytes(), "Score drift")
        print("Checked the ledger, masked input, all arms, both ballots and per-factor results.")


if __name__ == "__main__":
    main()
