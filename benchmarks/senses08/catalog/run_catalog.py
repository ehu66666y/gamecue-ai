"""Recheck or rerun the paired Godot catalog experiment offline. Python 3.11+."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import re
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / "replay"))
import replay

RESULT = ROOT / "benchmarks/results/2026-12-14-catalog08"
WORK = ROOT / ".artifacts/senses08-fast"
FROZEN = HERE / "frozen.json"
ANCHOR = HERE / "capture.sha256"
MODES = ("default", "catalog")
OUTPUTS = ("default.batches.tsv", "catalog.batches.tsv", "metrics.json", "summary.json")
SETUP = {"before_prepare_bytes", "drop_sources_us", "extra_with_raw_bytes", "extra_without_raw_bytes",
         "objects", "peak_since_launch_bytes", "prepare_us"}


def protocol(warm, count):
    sources = [HERE / name for name in ("probe.gd", "perception.gd.txt", "run_catalog.py")]
    sources.append(HERE.parent / "replay/replay.py")
    return audit.encode({"baseline": replay.FROZEN, "seal": replay.SEAL, "order": MODES,
                         "warmGroups": warm, "group": cases.GROUP, "rows": count,
                         "sources": {p.name: audit.digest(replay.read(p)) for p in sources}})


def prepare(work):
    # Stage only baseline sources authenticated by the original protocol.
    replay.stage(work)
    sys.path.insert(0, str(work / replay.PROTOCOL))
    global run, audit, capture, cases
    import run
    import audit
    import capture
    import cases

    inputs, oracle, original, warm = run.prepare()
    audit.require(original == run.FROZEN.read_bytes(), "Baseline protocol differs")
    prior = run.read_capture()
    run.validate(prior, run.SEAL.read_bytes(), original, oracle)
    return inputs, oracle, protocol(warm, len(oracle)), warm, prior


def measure(work, godot, inputs, warm, prior):
    executable = godot.resolve(strict=True)
    engine = executable.with_name(executable.name.replace("_console.exe", ".exe"))
    version = capture.version(capture.execute([executable, "--version"], work, os.environ), r"^(4\.8\.[a-zA-Z0-9.-]+)$")
    tools = {"engine": capture.file_hash(engine), "launcher": capture.file_hash(executable)}
    host = {"system": platform.system(), "version": platform.version(), "architecture": platform.machine(),
            "cpu": capture.cpu_name(), "logicalCpus": os.cpu_count(), "python": sys.version.split()[0],
            "godot": version, "toolSha256": tools}
    metrics = {"protocolSha256": audit.digest(replay.read(FROZEN)), "platform": host, "processes": {}}
    raw = {}
    for mode in MODES:
        d = work / mode
        addon = d / "addons/gamecue_ai"
        addon.mkdir(parents=True)
        for name, content in inputs.items():
            run.create(d / name, content)
        run.create(d / "project.godot", capture.PROJECT)
        run.create(d / "probe.gd", replay.read(HERE / "probe.gd"))
        for p in capture.GD:
            frozen = replay.read(HERE / "perception.gd.txt") if p.name == "perception.gd" else p.read_bytes()
            run.create(addon / p.name, frozen)
        args = [executable, "--headless", "--path", ".", "--log-file", str(d / "run.log"),
                "--script", "res://probe.gd", "--", str(warm)]
        if mode == "catalog":
            args.append("--catalog")
        print("Godot", mode, flush=True)
        started = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        out = capture.execute(args, d, os.environ)
        marker = re.findall(r"^SENSES08_OK (32|64) 1000000 ([0-9.]+)\r?$", out, re.M)
        times = re.findall(r"^INDEX_US ([0-9]+)\r?$", out, re.M)
        setup = re.findall(r"^CATALOG_SETUP (.+)\r?$", out, re.M)
        audit.require(len(marker) == len(times) == 1 and len(setup) == int(mode == "catalog"), "Process output")
        actors = cases.encode_rows([cases.ACTOR_HEADER]) + (d / "actors.tsv").read_bytes()
        audit.require(actors == prior["godot.actors.tsv"], "Observations differ from baseline, see " + mode)
        batches = cases.encode_rows([cases.BATCH_HEADER]) + (d / "batches.tsv").read_bytes()
        raw[mode + ".batches.tsv"] = batches
        metrics["processes"][mode] = {"startedUtc": started, "bits": int(marker[0][0]), "timerHz": 1000000,
                                      "runtime": marker[0][1], "index_us": int(times[0]),
                                      "setup": json.loads(setup[0]) if setup else {},
                                      "actorsSha256": audit.digest(actors), "batchesSha256": audit.digest(batches)}
    raw["metrics.json"] = audit.encode(metrics)
    return raw


def score(raw, prior, oracle):
    metrics = json.loads(raw["metrics.json"])
    audit.require(audit.encode(metrics) == raw["metrics.json"] and set(metrics) == {"protocolSha256", "platform", "processes"},
                  "Metric encoding or keys")
    audit.require(metrics["protocolSha256"] == audit.digest(replay.read(FROZEN)), "Protocol hash")
    host = metrics["platform"]
    audit.require(set(host) == {"system", "version", "architecture", "cpu", "logicalCpus", "python", "godot",
                               "toolSha256"} and set(host["toolSha256"]) == {"engine", "launcher"}, "Platform")
    audit.require(all(re.fullmatch(r"[0-9a-f]{64}", v) for v in host["toolSha256"].values()), "Tool hashes")
    audit.require(type(host["logicalCpus"]) is int and host["logicalCpus"] > 0, "CPU count")
    for key in ("system", "version", "architecture", "cpu", "python", "godot"):
        audit.require(re.fullmatch(r"[a-zA-Z0-9._ +()@,-]{1,160}", host[key]), key)
    audit.require(set(metrics["processes"]) == set(MODES), "Missing mode")
    actors = prior["godot.actors.tsv"]
    observed = audit.rows(actors, cases.ACTOR_HEADER, len(oracle))
    # The CLI omits patch zero (4.8.stable), while Engine.get_version_info() reports 4.8.0.
    release = re.match(r"^4\.8\.(?:(\d+)\.)?[a-zA-Z]", host["godot"])
    audit.require(release, "Godot version")
    runtime = "4.8." + (release[1] or "0")
    summary = {}
    for mode in MODES:
        entry = metrics["processes"][mode]
        audit.require(set(entry) == {"startedUtc", "bits", "timerHz", "runtime", "index_us", "setup",
                                     "actorsSha256", "batchesSha256"}, "Process metadata")
        audit.require(re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", entry["startedUtc"]), "Start time")
        audit.require(entry["bits"] in (32, 64) and entry["timerHz"] == 1000000 and
                      entry["runtime"] == runtime,
                      "Process or clock")
        audit.require(type(entry["index_us"]) is int and entry["index_us"] > 0, "Setup timer")
        setup = entry["setup"]
        if mode == "catalog":
            audit.require(set(setup) == SETUP and all(type(n) is int and n > 0 for n in setup.values()), "Setup")
            audit.require(setup["objects"] == cases.RINGS * cases.SLOTS and
                          setup["peak_since_launch_bytes"] >= setup["before_prepare_bytes"] + setup["extra_with_raw_bytes"]
                          and setup["extra_with_raw_bytes"] > setup["extra_without_raw_bytes"], "Memory accounting")
        else:
            audit.require(setup == {}, "Default must have no catalog")
        data = raw[mode + ".batches.tsv"]
        audit.require(entry["actorsSha256"] == audit.digest(actors) and
                      entry["batchesSha256"] == audit.digest(data), "Actor or batch mismatch")
        batches = audit.rows(data, cases.BATCH_HEADER, len(oracle) // cases.GROUP)
        report = audit.score_host(observed, batches, oracle)
        audit.require(report["counts"]["failures"] == 0, "Oracle mismatch")
        summary[mode] = report
    return summary


def check(files, anchor, prior, oracle):
    audit.require(set(files) == set(OUTPUTS) and run.seal(files) == anchor, "Capture digest mismatch")
    summary = score(files, prior, oracle)
    audit.require(audit.encode(summary) == files["summary.json"], "Summary mismatch")
    for mode, host in summary.items():
        profile = host["timings"]["saturated"]
        print(f"{mode} {host['counts']['exact']} exact, 8 x (128 + 32) P95 {profile['total_us']['95']/1000:.3f} ms, "
              f"{profile['overFrame']}/{profile['n']} over 1/60 s")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    for name in ("freeze", "capture", "check", "rerun"):
        group.add_argument("--" + name, action="store_true")
    parser.add_argument("--godot", type=Path, default=ROOT / ".artifacts/godot-4.8/Godot_v4.8-stable_win64_console.exe")
    args = parser.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    if WORK.resolve() != WORK:
        raise ValueError("Unexpected workspace redirection")
    with tempfile.TemporaryDirectory(dir=WORK, prefix="catalog-") as tmp:
        work = Path(tmp)
        inputs, oracle, spec, warm, prior = prepare(work)
        if args.freeze:
            audit.require(not RESULT.exists() and not ANCHOR.exists(), "Captured study")
            run.create(FROZEN, spec)
            print("Protocol", audit.digest(spec))
            return
        audit.require(replay.read(FROZEN) == spec, "Catalog source or specification changed")
        if args.check:
            audit.require(RESULT.resolve() == RESULT and {p.name for p in RESULT.iterdir()} == set(OUTPUTS),
                          "Unexpected outputs")
            check({name: replay.read(RESULT / name) for name in OUTPUTS}, replay.read(ANCHOR), prior, oracle)
            return
        if args.capture:
            audit.require(not RESULT.exists() and not ANCHOR.exists(), "Refuse to overwrite a recorded measurement")
        files = measure(work, args.godot, inputs, warm, prior)
        audit.require(protocol(warm, len(oracle)) == spec, "Sources changed during measurement")
        files["summary.json"] = audit.encode(score(files, prior, oracle))
        anchor = run.seal(files)
        check(files, anchor, prior, oracle)
        if args.capture:
            RESULT.mkdir()
            for name, data in files.items():
                run.create(RESULT / name, data)
            run.create(ANCHOR, anchor)
            print("Seal", anchor.decode().strip())


if __name__ == "__main__":
    main()
