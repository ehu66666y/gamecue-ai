"""Offline gallery benchmark. --check only reads committed files and needs Python 3.11+."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit
import cases
import chart
from audit import digest, encode, require
from capture import GODOT, HERE, HOSTS, RESULT, measure

FROZEN = HERE / "frozen.json"
SEAL = HERE / "capture.sha256"
OUTPUTS = [*audit.RAW, "metadata.json", "summary.json", "batch.svg"]


def prepare(smoke=False):
    seed, actors, warm = (cases.DEV, 32, 1) if smoke else (cases.SEED, cases.ACTORS, cases.WARM)
    rings, jobs, inputs = cases.fixtures(seed, actors)
    oracle = [cases.expected(rings, q) for q in jobs]
    return inputs, oracle, encode(audit.specification(seed, actors, warm, inputs, oracle)), warm


def print_report(report):
    for name, host in report["hosts"].items():
        scores = host["counts"]
        p95 = host["timings"]["saturated"]["total_us"]["95"]
        print(f"{name} {scores['exact']}/{scores['observations']} exact, "
              f"{scores['falseVisible']} false-visible, {scores['missed']} missed, "
              f"{scores['staleAccepted']} invalid accepted, {scores['leaks']} leaks, "
              f"128 + 32 P95 {p95 / 1000:.3f} ms per {cases.GROUP} actors")
    print(f"SENSES08 agreement={report['same']} disagreements={report['disagreements']}")


def manifest(frozen, platform, data, started):
    return {"protocolSha256": digest(frozen), "startedUtc": started, "platform": platform,
            "rawSha256": {name: digest(raw) for name, raw in data.items()}}


def seal(files):
    return (digest(encode({k: digest(v) for k, v in files.items()})) + "\n").encode()


def validate_meta(blob, frozen, data):
    meta = json.loads(blob)
    started = meta["startedUtc"]
    require(re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", started), "Capture time")
    platform = meta["platform"]
    require(set(platform) == {"system", "release", "architecture", "cpu", "osVersion", "logicalCpus", "python",
                              "toolchain", "processes"}, "Platform fields")
    require(type(platform["logicalCpus"]) is int and platform["logicalCpus"] > 0, "CPU count")
    require(re.fullmatch(r"[a-zA-Z0-9._ +()@,-]{1,160}", platform["cpu"]), "CPU model")
    chain = platform["toolchain"]
    require(set(chain) == {"sdk", "refPack", "monoJit", "godot", "tools"}, "Toolchain fields")
    for key in ("system", "release", "osVersion", "architecture", "python", "sdk", "refPack", "monoJit", "godot"):
        require(re.fullmatch(r"[a-zA-Z0-9._+-]{1,100}", (platform if key in platform else chain)[key]), key)
    require(set(chain["tools"]) == {"dotnet", "roslyn", "mono", "unityHost", "unityCompiler",
                                     "godot", "godotLauncher"}, "Tool hashes")
    require(all(re.fullmatch(r"[0-9a-f]{64}", v) for v in chain["tools"].values()), "Tool digest")
    require(set(platform["processes"]) == set(HOSTS), "Missing host")
    for info in platform["processes"].values():
        require(set(info) == {"bits", "timerHz", "runtime"} and info["bits"] in (32, 64) and
                type(info["timerHz"]) is int and info["timerHz"] > 0 and
                re.fullmatch(r"[0-9.]+", info["runtime"]), "Process fields")
    require(blob == encode(manifest(frozen, platform, data, started)), "Metadata or raw hash mismatch")


def validate(files, anchor, frozen, oracle):
    require(set(files) == set(OUTPUTS), "Unexpected output names")
    require(anchor == seal(files), "Capture digest mismatch")
    data = {name: files[name] for name in audit.RAW}
    validate_meta(files["metadata.json"], frozen, data)
    report = audit.score(data, oracle)
    audit.require_success(report)
    require(encode(report) == files["summary.json"], "Summary differs from raw measurements")
    require(chart.render(report) == files["batch.svg"], "Figure differs from raw measurements")
    return report


def read_capture():
    require(RESULT.resolve(strict=True) == RESULT and {p.name for p in RESULT.iterdir()} == set(OUTPUTS),
            "Unexpected capture directory")
    files = {}
    for name in OUTPUTS:
        path = RESULT / name
        require(path.is_file() and path.resolve() == path and 0 < path.stat().st_size <= 1_500_000,
                f"Unexpected file {name}")
        files[name] = path.read_bytes()
    return files


def create(path, data):
    with path.open("xb") as file:
        file.write(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true", help="recompute and verify the sealed capture offline")
    action.add_argument("--smoke", action="store_true", help="independent development seed, scratch only")
    action.add_argument("--rerun", action="store_true", help="repeat the frozen case set, scratch only")
    action.add_argument("--freeze", action="store_true", help="write a new case manifest once, before measurement")
    action.add_argument("--capture", action="store_true", help="record a previously frozen new study once")
    parser.add_argument("--editor", type=Path, help="Unity 2022.3 Unity.exe path, only Mono and Roslyn are run")
    parser.add_argument("--godot", type=Path, default=GODOT)
    parser.add_argument("--dotnet", default="dotnet")
    args = parser.parse_args()
    inputs, oracle, frozen, warm = prepare(args.smoke)
    if args.freeze:
        require(not SEAL.exists() and not RESULT.exists(), "Cannot change a captured study")
        create(FROZEN, frozen)
        print("Frozen case and source manifest", digest(frozen))
        return
    if not args.smoke:
        require(FROZEN.read_bytes() == frozen, "Protocol, fixture, oracle or source drift")
    if args.check:
        print_report(validate(read_capture(), SEAL.read_bytes(), frozen, oracle))
        return
    if args.editor is None:
        parser.error("Supply --editor to run Unity Mono")
    if args.capture:
        require(not RESULT.exists() and not SEAL.exists(), "Existing capture. Use --rerun for a fresh comparison.")
    started = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    work, platform, data = measure(args, inputs, warm)
    require(audit.sources() == json.loads(frozen)["sources"], "Sources changed during measurement")
    report = audit.score(data, oracle)
    print_report(report)
    audit.require_success(report)
    files = {**data, "metadata.json": encode(manifest(frozen, platform, data, started)),
             "summary.json": encode(report), "batch.svg": chart.render(report)}
    anchor = seal(files)
    validate(files, anchor, frozen, oracle)
    output = RESULT if args.capture else work / "report"
    output.mkdir()
    for name, body in files.items():
        create(output / name, body)
    create(SEAL if args.capture else work / "capture.sha256", anchor)


if __name__ == "__main__":
    main()
