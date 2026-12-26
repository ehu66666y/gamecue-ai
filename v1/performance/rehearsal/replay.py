"""Rerun the disclosed A1 acting directions on a local Windows CPU reviewer.

This is a development comparison. The first panel's judgement and scoring
remain pinned. Each arm has a fresh worker and a fresh actor per line.
"""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import sys
import tempfile

HERE = Path(__file__).resolve().parent
V1 = HERE.parents[1]
sys.path[:0] = [str(HERE), str(V1)]
import build
import evaluate as ev

A1 = V1 / "evidence/acting/a1"
PIN = "5078fb8f78f0c432035ef72ca9302880fc27a7038ab50a1cce72ab6ebeeb53e9"
DEFAULT = ("original", "compact", "nominated", "nominated-compact")
ARMS = DEFAULT + ("nominated-directed",)
BEGIN = "a.begin(worker, 0, f, PRIORITY, 3750, cells[6])"
REVIEW = 'a.begin_cue(worker, 0, f, "index_raise", PRIORITY, 3750, cells[6])'


def once(text, old, new):
    ev.require(text.count(old) == 1, "Recheck driver integration")
    return text.replace(old, new)


def checked_delivery(path, pin):
    ev.require(path and pin and path.is_file() and 10 <= path.stat().st_size <= 163840,
               "Supply --delivery and --delivery-sha256 for the directed arm")
    content = path.read_bytes()
    ev.require(sha256(content).hexdigest() == pin and content.startswith(b"GCVM1\n")
               and content.endswith(b"\n"), "Untrusted delivery map")
    previous = b""
    rows = content.split(b"\n")[1:-1]
    ev.require(1 <= len(rows) <= 4096, "Map size")
    for row in rows:
        marker, _, sign = row.partition(b"\t")
        ev.require(re.fullmatch(rb"[A-Za-z0-9_.-]{1,32}", marker) and marker > previous
                   and sign in {b"+", b"-", b"?"}, "Bad delivery entry")
        previous = marker
    return content


def direct_sample(sample, content):
    table = 'FileAccess.get_file_as_string("res://delivery.tsv")'
    pin = sha256(content).hexdigest()
    updated = once(sample.read_text("utf8"), "worker.start(directory, SEAL)",
                   f'worker.start_directed(directory, SEAL, {table}, "{pin}")')
    sample.write_bytes(updated.encode())
    (sample.parent.parent / "delivery.tsv").write_bytes(content)


def prepare(api, dev, app, mode, masked, delivery=None):
    ev.require(mode in ARMS, "Unknown arm")
    api["BUILD"]["build"](dev, app, "godot")
    if mode.endswith("directed"):
        direct_sample(app / "samples/chime.gd", delivery)
    elif mode.endswith("compact"):
        sample = app / "samples/chime.gd"
        updated = once(sample.read_text("utf8"), "worker.start(directory, SEAL)",
                       "worker.start_accent(directory, SEAL)")
        sample.write_bytes(updated.encode())
    driver = (dev / "performance/tests/story_check.gd").read_text("utf8")
    if mode.startswith("nominated"):
        # Only change the reviewed arm. Every run must retain the same
        # independent, local-only habit head as its control.
        driver = once(driver, BEGIN, BEGIN + " if local else " + REVIEW)
    (app / "story_check.gd").write_bytes(driver.encode())
    (app / "cues.tsv").write_bytes(masked)
    return {p.relative_to(app).as_posix(): ev.sha(p) for p in sorted(app.rglob("*")) if p.is_file()}


def capture(api, root, engine, app, worker, out):
    log = api["run"](root, engine, "--headless", "--path", app, "--quit-after", "600",
                     "--log-file", root / "run.log", "--script", "res://story_check.gd", "--",
                     "--story=" + str(worker))
    ev.require("STORY PASS submissions=" in log, "Worker failed its startup controls")
    lines = [s.removeprefix("STORY PAIR ") for s in log.splitlines() if s.startswith("STORY PAIR ")]
    with out.open("xb") as stream:
        stream.write(("\n".join(lines) + "\n").encode("ascii"))


def score(root, source, labels):
    def control(rows):
        return [[r[k] for k in ("id","offer","choice","status","pose","weight_at_80ms")] for r in rows]

    results = {}
    baseline = None
    for arm in ARMS:
        raw = root / (arm + ".tsv")
        if not raw.exists():
            continue
        runs = ev.runs(raw, source)
        if baseline is None:
            baseline = control(runs["local"])
            results["local"] = ev.grade(runs["local"], labels)
        ev.require(baseline == control(runs["local"]), "Local control drifted between arms")
        reviewed = runs["review"]
        for local, row in zip(runs["local"], reviewed, strict=True):
            expected = "index_raise" if arm.startswith("nominated") else local["offer"]
            ev.require(row["offer"] == expected, "Unexpected proposal")
            if row["offer"] == "-":
                ev.require(row["choice"] == "-1" and row["pose"] == "still", "Vote without a proposal")
        results[arm] = {
            **ev.grade(reviewed, labels),
            "outcomes": dict(Counter(row["status"] for row in reviewed)),
            "offered": sum(row["offer"] != "-" for row in reviewed),
            "noReply": sum(row["offer"] != "-" and row["reply_ms"] == "-" for row in reviewed),
            "beginUs": ev.timing([int(row["begin_us"]) for row in reviewed]),
            "replyMs": ev.timing([int(row["reply_ms"]) for row in reviewed if row["reply_ms"] != "-"]),
            "sha256": ev.sha(raw),
        }
    ev.require(baseline is not None, "No comparisons")
    return results


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--check", action="store_true", help="Recompute an existing comparison without starting the worker")
    cli.add_argument("--developer", type=Path)
    cli.add_argument("--engine", type=Path)
    cli.add_argument("--story", type=Path)
    cli.add_argument("--delivery", type=Path)
    cli.add_argument("--delivery-sha256")
    cli.add_argument("--arm", choices=ARMS, action="append")
    args = cli.parse_args()
    ev.verify(A1, PIN)
    source = ev.read_inputs(A1 / "contexts.tsv")
    labels = ev.read_labels(A1 / "author.tsv", paired=True)
    out = args.out.resolve()
    if args.check:
        if (out / "nominated-directed.tsv").exists():
            record = json.loads((out / "inputs.json").read_bytes())
            checked_delivery(out / "delivery.tsv", record["delivery"])
            ev.require(record["delivery"] == record["projects"]["nominated-directed"]["delivery.tsv"],
                       "Delivery changed")
        ev.require((out / "summary.json").read_bytes() == ev.encode(score(out, source, labels)),
                   "Comparison changed")
        print("A1 development comparison verified")
        return
    if not all((args.developer, args.engine, args.story)):
        cli.error("Supply --developer, --engine and --story for real inference")
    arms = tuple(args.arm or DEFAULT)
    delivery = None
    if "nominated-directed" in arms:
        delivery = checked_delivery(args.delivery, args.delivery_sha256)
    elif args.delivery or args.delivery_sha256:
        cli.error("Use --arm nominated-directed to supply a table")
    ev.require(len(arms) == len(set(arms)), "Duplicate arm")
    dev, engine, worker = (path.resolve(strict=True) for path in (args.developer, args.engine, args.story))
    files = build.assemble(dev / (build.GD+"speech.bin"))
    build.verify(files, dev)
    api = runpy.run_path(str(dev / "performance/check.py"))
    api["verify_story"](worker)
    masked = ev.scrub(source)
    freeze = json.loads((A1 / "freeze.json").read_bytes())
    ev.require(ev.sha(engine) == freeze["engine"], "Use the Godot console binary pinned for this study")
    ev.require(ev.sha(worker / "StoryWorker.exe") == freeze["worker"], "Unexpected CPU worker")
    out.mkdir(exist_ok=False, parents=True)
    with tempfile.TemporaryDirectory(dir=out) as path:
        root = Path(path)
        projects = {}
        for mode in arms:
            projects[mode] = prepare(api, dev, root / mode, mode, masked, delivery)
        info = {"status": "development", "panel": PIN, "developer": ev.sha(dev / build.LEDGER),
                "worker": freeze["worker"], "engine": freeze["engine"], "manifest": freeze["manifest"],
                "input": sha256(masked).hexdigest(), "projects": projects}
        if delivery:
            info["delivery"] = sha256(delivery).hexdigest()
            (out / "delivery.tsv").write_bytes(delivery)
        (out / "inputs.json").write_bytes(ev.encode(info))
        for mode in arms:
            print("Running", mode, flush=True)
            capture(api, root, engine, root / mode, worker, out / (mode + ".tsv"))
    summary = score(out, source, labels)
    (out / "summary.json").write_bytes(ev.encode(summary))
    for key, row in summary.items():
        print(key, row["correct"], "of", len(labels), "extra", row["extraLift"], "missed", row["missedLift"],
              "both", row["bothCorrect"], "reply ms", row.get("replyMs"))


if __name__ == "__main__":
    main()
