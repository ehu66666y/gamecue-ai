"""Replay the frozen second 0.7 session and the responsive session in isolated projects."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import platform
import tempfile

import adaptive
import refinement
from field import HERE, ROOT, NAMES, PREVIEWS, digest, put, read, require

DEST = HERE / "results/2026-12-14-responsive"
PREVIOUS = refinement.DEST / "metadata.json"
BASELINE = "2e3392c8e1c9b8e076dba5984a20365f96cb5701"
SESSION_SHA = "c4fe00dcaedff6cdb0889d1d4edb9994051a49e04824daaf964dd66dd703f60e"
# The paired runtime was committed before the measurement record in 8f25420.
METADATA_SHA = "a85eaf578a3e5c070b1e9b3b97b699b36b44cd85a287bdcacb33ac9c52ea48a6"
NEW = ("benchmarks/cadence07.py", "godot/demo/responsive_session.gd", "godot/tests/cadence07.gd",
       "godot/addons/gamecue_ai/turn_guard.gd", "godot/addons/gamecue_ai/review_cache.gd")
ADAPTERS = ("refined", "responsive")
COLUMNS = adaptive.COLUMNS + ["cache_reused", "kv_hit"]
ORDER = [f"{tier}-{adapter}" for i, tier in enumerate(adaptive.TIERS)
         for adapter in (ADAPTERS if i % 2 == 0 else ADAPTERS[::-1])]


def frozen():
    require(digest(PREVIOUS) == METADATA_SHA, "Second-round metadata changed")
    reference = read(PREVIOUS)
    require(reference["files"]["godot/demo/refined_session.gd"] == SESSION_SHA
            and reference["models"]["threads"] == 4 and reference["fpsCap"] == 60
            and reference["columns"] == adaptive.COLUMNS, "Unexpected baseline")
    for name, sha in reference["files"].items():
        require(digest(ROOT / name) == sha, "Frozen source changed: " + name)
    return reference


def dataset(mode):
    if mode == "smoke":
        return refinement.dataset("smoke")
    if mode == "dev":
        return refinement.dataset("capture")  # Previous 320 cases only.
    require(mode == "capture", "Unknown evaluation mode")
    from holdout07c import build
    return build.probes(), build.verified


def protocol(mode, batch):
    ref = frozen()
    files = dict(ref["files"])
    files[PREVIOUS.relative_to(ROOT).as_posix()] = METADATA_SHA
    for name in NEW:
        files[name] = digest(ROOT / name)
    if mode == "capture":
        for name in ("benchmarks/holdout07c/build.py", "benchmarks/holdout07c/lock.json"):
            files[name] = digest(ROOT / name)
    require(len(batch) == (len(adaptive.SMOKE) if mode == "smoke" else 320) and all(
        len(q) == 3 and q[0] in ("zh", "en") and isinstance(q[1], str)
        and q[2] in ("loft", "cabin") for q in batch), "Invalid probe batch")
    payload = json.dumps(batch, separators=(",", ":"), ensure_ascii=False).encode("utf8")
    probe_sha = hashlib.sha256(payload).hexdigest()
    if mode == "dev":
        require(probe_sha == ref["probesSha256"], "Development probes differ from the second round")
    return {"mode": mode, "baseline": BASELINE, "samples": len(batch), "probesSha256": probe_sha,
            "files": files, "columns": COLUMNS, "order": ORDER,
            **{key: ref[key] for key in ("engine", "native", "extension", "models", "fpsCap")}}


def run_one(name, batch, meta, engine, kit):
    tier, adapter = name.split("-")
    with tempfile.TemporaryDirectory(prefix="gamecue-cadence-") as temp:
        room = Path(temp) / "room"
        refinement.stage(room, kit, tier, meta)
        source = Path(temp) / "input.json"
        put(source, batch)
        env = dict(os.environ, APPDATA=temp, LOCALAPPDATA=temp, HOME=temp, XDG_DATA_HOME=temp,
                   XDG_CONFIG_HOME=temp, XDG_CACHE_HOME=temp, GAMECUE_FIELD_INPUT=str(source),
                   GODOT_SILENCE_ROOT_WARNING="1")
        adaptive.launch(engine, room, env, ["--editor", "--quit"])
        args = ["--max-fps", "60", "--script", "res://tests/cadence07.gd"]
        if adapter == "refined":
            args += ["--", "--legacy"]
        log = adaptive.launch(engine, room, env, args)
        require(log.count("GAMECUE_ADAPTIVE ") == 1, "Missing or repeated result: " + name)
        return json.loads(log.split("GAMECUE_ADAPTIVE ", 1)[1].splitlines()[0])


def observations(name, raw, count):
    tier, adapter = name.split("-")
    rows = raw["rows"]
    require(raw["tier"] == tier and len(rows) == count
            and all(type(raw[k]) is int and raw[k] >= 0 for k in ("startupUs", "prefillUs")), name)
    for i, r in enumerate(rows):
        require(len(r) == len(COLUMNS) and r[0] in NAMES | {"timeout"}
                and all(type(r[k]) is bool for k in (3, 4, 5, 11, 12))
                and all(type(r[k]) is int and r[k] >= (-1 if k >= 8 else 0) for k in (1, 6, 7, 8, 9))
                and r[6] <= r[1] and isinstance(r[2], str) and isinstance(r[10], str),
                f"Invalid observation: {name} row {i+1}")
        require(not r[11] or (adapter == "responsive" and not r[3]), "Inconsistent review cache hit")
        require(not r[12] or (tier == "generate" and r[3] and r[9] > 0), "Unobserved KV hit")
    return rows


def metrics(rows, expected=None):
    # Count calls only where the harness observed work, never cached stage durations.
    workers = [r for r in rows if r[3]]
    cache = [r for r in rows if r[11]]
    decoders = [r for r in workers if r[9] >= 0]
    stats = {"n": len(rows), "wallUs": adaptive.timing(rows, 1), "returnUs": adaptive.timing(rows, 6),
             "setupUs": adaptive.timing(rows, 7), "workerCalls": len(workers),
             "workerWallUs": adaptive.timing(workers, 1), "encoderUs": adaptive.timing(workers, 8),
             "decoderUs": adaptive.timing(workers, 9), "cacheReused": len(cache),
             "cacheWallUs": adaptive.timing(cache, 1), "kvHits": sum(r[12] for r in decoders),
             "executed": sum(r[5] for r in rows), "timeout": sum(r[0] == "timeout" for r in rows)}
    stats["encoderCalls"] = stats["encoderUs"]["n"]
    stats["decoderCalls"] = stats["decoderUs"]["n"]
    if expected is not None:
        pairs = [(y, r[0]) for y, r in zip(expected, rows, strict=True)]
        wrong = [(y, p) for y, p in pairs if p in PREVIEWS and y != p]
        stats.update(correct=sum(y == p for y, p in pairs), wrongPreview=len(wrong),
                     wrongTarget=sum(y in PREVIEWS for y, _ in wrong),
                     falsePreview=sum(y not in PREVIEWS for y, _ in wrong),
                     missedPreview=sum(y in PREVIEWS and p not in PREVIEWS for y, p in pairs),
                     cancelN=expected.count("cancel"), cancelCorrect=pairs.count(("cancel", "cancel")),
                     unexpectedCancel=sum(y != "cancel" and p == "cancel" for y, p in pairs))
    return stats


def score(rows, cases, groups, probes):
    if cases is None:
        return {"all": metrics(rows)}
    # Preserve the original task-family and error breakdowns for GDScript's first 11 fields.
    core = [r[:11] for r in rows]
    for r, original in zip(core, rows):
        if original[11] or not original[3]:
            r[8:10] = [-1, -1]
    stats = adaptive.report(cases, groups, core)
    expected = [c[2] for c in cases]
    stats["all"] = metrics(rows, expected)
    stats["review_probe"] = metrics([rows[i] for i in probes], [expected[i] for i in probes])
    stats["wrongTargets"] = dict(sorted(Counter(
        f"{y} -> {r[0]}" for y, r in zip(expected, rows)
        if y in PREVIEWS and r[0] in PREVIEWS and y != r[0]).items()))
    return stats


def summarize(folder):
    meta = read(folder / "metadata.json")
    mode = meta["mode"]
    require(mode == "capture" or folder.resolve() != DEST.resolve(), "Independent destination only")
    batch, labels = dataset(mode)
    expected = protocol(mode, batch)
    require(all(meta[k] == v for k, v in expected.items()), "Source, inputs or runtime changed")
    cases = groups = None
    probes = []
    if labels:
        cases, groups = labels()
        require(len(cases) == len(groups) == len(batch) and all(
            c[0] == q[0] and c[1] == q[1] and c[2] in NAMES for c, q in zip(cases, batch)),
            "Mismatched labels and ordered probes")
        if mode == "capture":
            require(all(type(g.get("review_probe")) is bool for g in groups), "Missing review_probe tags")
            probes = [i for i, g in enumerate(groups) if g["review_probe"]]
            require(len(probes) == 64 and all(c[3] == q[2] for c, q in zip(cases, batch)),
                    "Unexpected review subset or mismatched layouts")
    out = {"mode": mode, "metadataSha256": digest(folder / "metadata.json"), "runs": {}, "paired": {}}
    for tier in adaptive.TIERS:
        answers = []
        for adapter in ADAPTERS:
            name = tier + "-" + adapter
            path = folder / (name + ".json")
            rows = observations(name, read(path), len(batch))
            stats = score(rows, cases, groups, probes)
            stats["sha256"] = digest(path)
            out["runs"][name] = stats
            if labels:
                answers.append([c[2] == r[0] for c, r in zip(cases, rows)])
        if labels:
            counts = Counter(("both" if old else "gained") if new else ("lost" if old else "neither")
                             for old, new in zip(*answers))
            out["paired"][tier] = {k: counts[k] for k in ("both", "gained", "lost", "neither")}
    return out


def check(folder):
    summary = summarize(folder)
    require(summary == read(folder / "summary.json"), "Raw records disagree with stored summary")
    print("Verified", summary["mode"])
    for name, run in summary["runs"].items():
        for key in ("all", "review_probe"):
            part = run.get(key)
            if not part or not part["n"]:
                continue
            print(name, key, "n", part["n"], "wallP95Us", part["wallUs"]["p95"],
                  "returnP95Us", part["returnUs"]["p95"], "worker", part["workerCalls"],
                  "encoder", part["encoderCalls"], "decoder", part["decoderCalls"],
                  "cache", part["cacheReused"], "kvHits", part["kvHits"], "executed", part["executed"])
            if "correct" in part:
                print(f"  accuracy {part['correct']}/{part['n']} ({part['correct']/part['n']:.2%})",
                      "wrongPreview", part["wrongPreview"], "wrongTarget", part["wrongTarget"],
                      f"cancel {part['cancelCorrect']}/{part['cancelN']}", "timeout", part["timeout"])
        require(run["all"]["executed"] == 0, "Unconfirmed execution: " + name)


def capture(mode, target, engine, kit):
    require(not target.exists(), "Use a fresh output directory")
    engine = engine.resolve(strict=True)
    frozen()
    refinement.verify_runtime(engine, kit, False)
    batch, _ = dataset(mode)
    meta = protocol(mode, batch)
    meta.update(platform=platform.platform(), cpu=platform.processor(), logical=os.cpu_count())
    target.mkdir(parents=True, exist_ok=False)
    put(target / "metadata.json", meta)
    for name in ORDER:
        raw = run_one(name, batch, meta, engine, kit)
        rows = observations(name, raw, len(batch))
        with (target / (name + ".json")).open("x", encoding="utf8", newline="\n") as f:
            json.dump(raw, f, ensure_ascii=False, separators=(",", ":"))
            f.write("\n")
        print("Recorded", name, rows if mode == "smoke" else len(rows), flush=True)
    put(target / "summary.json", summarize(target))
    check(target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group(required=True)
    for option in ("check", "smoke", "dev", "capture"):
        choice.add_argument("--" + option, dest="mode", action="store_const", const=option)
    parser.add_argument("--engine", type=Path, default=refinement.ENGINE)
    parser.add_argument("--kit", type=Path, default=refinement.KIT)
    parser.add_argument("--out", type=Path, help="Existing evidence to check or fresh destination for capture")
    args = parser.parse_args()
    folder = (args.out or DEST).resolve()
    if args.mode in ("smoke", "dev") and folder == DEST.resolve():
        parser.error("Select a new --out directory for development or smoke runs")
    if args.mode == "check":
        check(folder)
    else:
        capture(args.mode, folder, args.engine, args.kit)
