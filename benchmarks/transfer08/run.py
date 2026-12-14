"""Paired, masked gameplay command replay with the 0.7 inspection drivers."""
import argparse
import json
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
ROOT = BENCH.parent
sys.path.insert(0, str(BENCH))
import transfer_eval as ref  # noqa: E402
from transfer_eval import digest, encode, read, require, write_new  # noqa: E402

PANELS = BENCH / "panels08"
SOURCE_HASH = "6475537a93977ef19f8df61327d70e0b45f3f4cc6ce5330a8d7e84cd101be137"
PROTOCOL = {**ref.PROTOCOL, "study": "GameCue Transfer D", "versions": ["baseline", "candidate"],
            "expectedRows": 256, "worlds": 4, "language": {"zh": 128, "en": 128}}
VERSIONS = tuple(PROTOCOL["versions"])
SCRATCH = ROOT / ".artifacts" / "paired-transfers"
EDITOR = Path("C:/Program Files/Unity 2022.3.62f2c1/Editor/Unity.exe")
OFFICIAL = BENCH / "results/2026-12-14-transfer08"


def frozen():
    file = PANELS / "sources.json"
    require(digest(file) == SOURCE_HASH, "Unexpected sources or panel inventory")
    manifest = read(file)
    require(tuple(manifest["sources"]) == VERSIONS, "Missing version")
    require(all(set(manifest["sources"][v]) == set(ref.CS + ref.GD + ref.RUNNER)
                for v in VERSIONS), "Incorrect runtime source list")
    for v in VERSIONS:
        for path in ref.RUNNER:
            require(manifest["sources"][v][path] == digest(ROOT / path), "Driver changed " + path)
    return manifest


def input_pair(directory, manifest):
    # Only these two files can be opened as data on the capture path.
    for key in ("worlds.json", "masked.json"):
        require(digest(directory / key) == manifest["panels"]["D/" + key], "Unexpected inputs")
    worlds = read(directory / "worlds.json")
    turns = read(directory / "masked.json")
    require(len(worlds) == 4 and len(turns) == PROTOCOL["expectedRows"] and all(
        isinstance(t, list) and len(t) == 4 and all(type(x) is str for x in t) for t in turns
    ), "Unmasked, corrupt or incomplete inputs")
    payload = json.dumps({"worlds": worlds, "turns": turns}, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return worlds, turns, (payload + "\n").encode("utf-8")


def copy_source(directory, manifest, version):
    for name, expected in manifest["sources"][version].items():
        previous = version == "baseline" and manifest["sources"]["candidate"][name] != expected
        source = HERE / "previous" / (name + ".txt") if previous else ROOT / name
        data = source.read_bytes()
        require(sha256(data).hexdigest() == expected, "Source changed " + name)
        write_new(directory / name, data)


def capture(out, inputs, godot, unity):
    manifest = frozen()
    _, turns, payload = input_pair(inputs, manifest)
    SCRATCH.mkdir(parents=True, exist_ok=True)
    require(not out.exists(), "Choose an unused output directory")
    out.mkdir(parents=True)
    write_new(out / "input.json", payload)
    write_new(out / "protocol.json", encode(PROTOCOL))
    with TemporaryDirectory(dir=SCRATCH) as dest:
        work = Path(dest)
        for version in VERSIONS:
            copy_source(work / version / "source", manifest, version)
        for version in VERSIONS:
            path = work / version
            # Keep the unchanged compiler, drivers and clocks from Transfer C.
            # Isolate the source tree from both the other version and all labels.
            ref.ROOT = path / "source"
            try:
                env, commands = ref.prepare(path, godot, unity, payload, manifest["sources"][version])
            finally:
                ref.ROOT = ROOT
            metadata = {"version": version, "inventory": SOURCE_HASH, "environment": env,
                        "commit": manifest["commits"][version], "input": sha256(payload).hexdigest(),
                        "startedUtc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
            write_new(out / version / "metadata.json", encode(metadata))
            for host in ref.HOSTS:
                here = path / host
                log = ref.run(commands[host], here)
                lines = [s for s in log.splitlines() if s.strip()]
                if host == "godot" and lines and lines[0].startswith("Godot Engine v" + ref.GODOT):
                    lines.pop(0)
                require(lines == [f"GAMECUE_TRANSFER07 {host} rows={len(turns)}"], host + " failed " + log[:300])
                require((here / "input.json").read_bytes() == payload, "Input changed " + host)
                ref.validate_raw(read(here / (host + ".json")), host, turns)
                write_new(out / version / (host + ".json"), (here / (host + ".json")).read_bytes())
    stamp = encode(raw_hashes(out))
    write_new(out / "recording.json", stamp)
    print("Sealed 2 versions x 2 hosts x 256 decisions", sha256(stamp).hexdigest())


def raw_hashes(out):
    return {k: digest(out / k) for k in ["protocol.json", "input.json", *(
        v + "/" + f + ".json" for v in VERSIONS for f in (*ref.HOSTS, "metadata"))]}


def reopen(out, inputs, expect):
    manifest = frozen()
    worlds, masked, payload = input_pair(inputs, manifest)
    require(digest(out / "recording.json") == expect and
            (out / "recording.json").read_bytes() == encode(raw_hashes(out)), "Changed recording")
    require((out / "input.json").read_bytes() == payload and
            (out / "protocol.json").read_bytes() == encode(PROTOCOL), "Protocol mismatch")
    raw = {}
    environments = []
    for v in VERSIONS:
        meta = read(out / v / "metadata.json")
        env = meta["environment"]
        require(meta["commit"] == manifest["commits"][v] and meta["version"] == v and
                meta["input"] == sha256(payload).hexdigest() and meta["inventory"] == SOURCE_HASH,
                "Metadata mismatch")
        ref.verify_hashes(env["sha256"], ref.BINARIES, "runner binaries")
        require(env["godot"] == ref.GODOT and env["unity"].split("_")[0] == ref.UNITY,
                "Unexpected versions")
        environments.append({**env, "sha256": {name: value for name, value in env["sha256"].items()
                                               if name not in ("LSM.GameAI.dll", "TransferReplay.exe")}})
        raw[v] = {}
        for host in ref.HOSTS:
            raw[v][host] = read(out / v / (host + ".json"))
            ref.validate_raw(raw[v][host], host, masked)
    require(environments[0] == environments[1], "Different hosts")
    # No reference data loaded before all four sealed captures are verified.
    require(digest(PANELS / "D/cases.json") == manifest["panels"]["D/cases.json"], "Labels changed")
    cases = read(PANELS / "D/cases.json")
    require([row[:4] for row in cases] == masked, "Evaluation / input mismatch")
    return worlds, cases, raw


def summarize(out, inputs, expect):
    worlds, cases, raw = reopen(out, inputs, expect)
    splits = ref.breakdown(cases)
    result = {"recording": expect, "sources": SOURCE_HASH, "versions": {}, "change": {}}
    flags = {}
    for v in VERSIONS:
        flags[v] = {h: [ref.classify(c, row) for c, row in zip(cases, raw[v][h]["rows"])] for h in ref.HOSTS}
        summary = {h: ref.host_summary(worlds, cases, splits, raw[v][h], flags[v][h]) for h in ref.HOSTS}
        engine = ref.paired(*(raw[v][h]["rows"] for h in ref.HOSTS), *(flags[v][h] for h in ref.HOSTS))
        result["versions"][v] = {"hosts": summary, "engineAgreement": engine}
    for h in ref.HOSTS:
        transition = {k: [] for k in ("fixed", "regressed", "bothCorrect", "bothWrong")}
        for i, (left, right) in enumerate(zip(*(flags[v][h] for v in VERSIONS)), 1):
            outcome = (("bothWrong", "fixed"), ("regressed", "bothCorrect"))[left["correct"]][right["correct"]]
            transition[outcome].append(i)
        result["change"][h] = transition
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    op = parser.add_mutually_exclusive_group(required=True)
    op.add_argument("--capture", action="store_true")
    op.add_argument("--score", action="store_true")
    op.add_argument("--check", action="store_true")
    op.add_argument("--sources", action="store_true", help="check both SDK source sets without running the engines")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--inputs", type=Path, default=PANELS / "D")
    parser.add_argument("--godot", type=Path, default=ref.ENGINE)
    parser.add_argument("--editor", type=Path, default=EDITOR)
    parser.add_argument("--expect", help="SHA-256 of recording.json, recorded before scoring")
    args = parser.parse_args()
    if args.sources:
        manifest = frozen()
        with TemporaryDirectory() as dest:
            for v in VERSIONS:
                copy_source(Path(dest) / v, manifest, v)
        print("Verified the two transfer source sets")
        return
    if args.capture:
        require(args.out and not args.expect, "Capture needs a new --out, no labels or expected results")
        capture(args.out, args.inputs, args.godot, args.editor)
        return
    out = args.out or OFFICIAL
    expect = args.expect or (HERE / "official.sha256").read_text("ascii").strip()
    require(ref.DIGEST.fullmatch(expect), "Expected a SHA-256 commitment")
    summary = summarize(out, args.inputs, expect)
    file = out / "summary.json"
    if args.check:
        require(file.read_bytes() == encode(summary), "Changed summary")
    else:
        write_new(file, encode(summary))
    for version, result in summary["versions"].items():
        for host, stats in result["hosts"].items():
            all_rows = stats["all"]
            print(version, host, " ".join(f'{k}={all_rows[k]["hits"]}/{all_rows[k]["n"]}'
                  for k in ("exact", "activeRecall", "actionPrecision", "cancelRecall", "falseAction", "wrongAction")),
                  "P95 (us)", all_rows["askUs"]["p95"])


if __name__ == "__main__":
    main()
