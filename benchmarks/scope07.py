"""Three sessions on the same Rain House turns. Run out of tree or verify saved evidence offline."""
import argparse
import csv
import hashlib
import io
from itertools import combinations
import json
import math
import os
from pathlib import Path
import platform
import tempfile

import adaptive
import cadence07 as cadence
import refinement
from field import HERE, NAMES, PREVIEWS, ROOT, digest, put, read, require

DEST = HERE / "results/2026-12-14-scope"
PREVIOUS = cadence.DEST / "metadata.json"
REFERENCE_SHA = "c042f20ed4587b6571be379979d7bd599986e2901bfd555e5418b080af525fff"
DRIVER = "godot/tests/cadence07.gd"
NEW = ("benchmarks/scope07.py", "godot/tests/scope07.gd", "godot/tests/scope07.gd.uid",
       "godot/demo/scoped_session.gd", "godot/addons/gamecue_ai/scope.gd")
ADAPTERS = ("refined", "responsive", "scoped")
ORDER = [f"{tier}-{adapter}" for i, tier in enumerate(adaptive.TIERS)
         for adapter in ADAPTERS[i:] + ADAPTERS[:i]]
FLAGS = {"refined": ["--", "--legacy"], "responsive": [], "scoped": ["--", "--scoped"]}
TARGETS = {"accuracy": 0.90, "actionAccuracy": 0.90, "cancelAccuracy": 0.98, "wrongPreview": 0,
           "executed": 0, "timeout": 0, "inlineP95Us": 1000, "workerP95Us": 20000}


def dataset(mode):
    if mode == "smoke":
        return cadence.dataset("smoke")
    if mode == "dev":
        return cadence.dataset("capture")  # Public third round, never the new questions.
    require(mode == "capture", "Unknown mode")
    from holdout07d import build
    return build.probes(), build.verified


def staged_driver(source):
    original = b"var host: RefCounted = Baseline.new() if legacy else Candidate.new()"
    factory = b'var host: RefCounted = preload("res://tests/scope07.gd").create(legacy)'
    require(source.count(original) == 1, "Unexpected session constructor")
    return source.replace(original, factory)


def protocol(mode, batch):
    cadence.frozen()
    require(digest(PREVIOUS) == REFERENCE_SHA, "Third-round metadata drift")
    ref = read(PREVIOUS)
    require(ref["mode"] == "capture" and ref["models"]["threads"] == 4 and ref["fpsCap"] == 60
            and ref["columns"] == cadence.COLUMNS, "Changed third-round protocol")
    files = dict(ref["files"])
    for name, sha in files.items():
        require(digest(ROOT / name) == sha, "Changed baseline: " + name)
    files[PREVIOUS.relative_to(ROOT).as_posix()] = REFERENCE_SHA
    for name in NEW:
        files[name] = digest(ROOT / name)
    if mode == "capture":
        for name in ("benchmarks/holdout07d/build.py", "benchmarks/holdout07d/lock.json"):
            files[name] = digest(ROOT / name)
    require(len(batch) == (len(adaptive.SMOKE) if mode == "smoke" else 320)
            and all(len(q) == 3 and q[0] in ("zh", "en") and isinstance(q[1], str)
                    and q[2] in ("cabin", "loft") for q in batch), "Invalid probe schema")
    payload = json.dumps(batch, separators=(",", ":"), ensure_ascii=False).encode("utf8")
    batch_sha = hashlib.sha256(payload).hexdigest()
    if mode != "smoke":
        require((mode == "dev") == (batch_sha == ref["probesSha256"]), "Unexpected data split")
    return {"mode": mode, "samples": len(batch), "probesSha256": batch_sha, "order": ORDER,
            "files": files, "targets": TARGETS,
            "stagedDriverSha256": hashlib.sha256(staged_driver((ROOT / DRIVER).read_bytes())).hexdigest(),
            **{k: ref[k] for k in ("columns", "engine", "native", "extension", "models", "fpsCap")}}


def run_one(name, batch, meta, engine, kit):
    tier, adapter = name.split("-")
    with tempfile.TemporaryDirectory(prefix="gamecue-scope-") as temp:
        room = Path(temp) / "room"
        refinement.stage(room, kit, tier, meta)
        # Only change the constructor in the disposable copy. No edits to either session.
        driver = room / "tests/cadence07.gd"
        driver.write_bytes(staged_driver(driver.read_bytes()))
        require(digest(driver) == meta["stagedDriverSha256"], "Staged driver mismatch")
        source = Path(temp) / "input.json"
        put(source, batch)
        env = dict(os.environ, APPDATA=temp, LOCALAPPDATA=temp, HOME=temp, XDG_DATA_HOME=temp,
                   XDG_CONFIG_HOME=temp, XDG_CACHE_HOME=temp, GAMECUE_FIELD_INPUT=str(source),
                   GODOT_SILENCE_ROOT_WARNING="1")
        adaptive.launch(engine, room, env, ["--editor", "--quit"])
        flags = ["--max-fps", str(meta["fpsCap"]), "--script", "res://tests/cadence07.gd"]
        log = adaptive.launch(engine, room, env, flags + FLAGS[adapter])
        actual = [s for s in log.splitlines() if s.startswith("GAMECUE_SCOPE_ADAPTER ")]
        require(actual == [f"GAMECUE_SCOPE_ADAPTER res://demo/{adapter}_session.gd"], "Wrong session: " + name)
        require(log.count("GAMECUE_ADAPTIVE ") == 1, "Missing or repeated record: " + name)
        raw = json.loads(log.split("GAMECUE_ADAPTIVE ", 1)[1].splitlines()[0])
        return {**raw, "adapter": adapter}


def observations(name, raw, count):
    tier, adapter = name.split("-")
    require(raw["adapter"] == adapter, "Unexpected adapter")
    # Scoped inherits the responsive trace format and the same cache constraints.
    trace = "responsive" if adapter == "scoped" else adapter
    return cadence.observations(f"{tier}-{trace}", raw, count)


def subsets(cases, groups, batch):
    require(len(cases) == len(groups) == len(batch) and all(
        [c[0], c[1], c[3]] == q and c[2] in NAMES for c, q in zip(cases, batch))
        and all(type(g["review_probe"]) is bool for g in groups), "Misaligned label or input")
    review = [i for i, g in enumerate(groups) if g["review_probe"]]
    parts = {"all": list(range(len(cases))),
             "action": [i for i, c in enumerate(cases) if c[2] in PREVIEWS],
             "cancel": [i for i, c in enumerate(cases) if c[2] == "cancel"],
             "review_probe": review,
             "positive": [i for i in review if groups[i]["anchor"] == "mei"],
             "control": [i for i in review if groups[i]["anchor"] != "mei"]}
    require([len(ix) for ix in parts.values()] == [320, 160, 64, 64, 32, 32], "Unexpected subgroup sizes")
    for i in review:
        nearest = "blue" if cases[i][3] == "cabin" else "red"
        require((cases[i][2] == nearest) == (i in parts["positive"]), "Unexpected review anchor")
    return parts


def measures(rows, labels=None):
    stats = cadence.metrics(rows, labels)
    dispatched = [r for r in rows if r[3]]
    observed = sum(r[8] >= 0 or r[9] >= 0 for r in dispatched)
    stats.update(inlineWallUs=adaptive.timing([r for r in rows if not r[3]], 1),
                 dispatchRate=len(dispatched) / len(rows), observedModelRows=observed,
                 observedModelRate=observed / len(rows), wallTotalUs=sum(r[1] for r in rows))
    if labels is not None:
        stats.update(accuracy=stats["correct"] / len(rows),
                     cancelPreview=sum(y == "cancel" and r[0] in PREVIEWS for y, r in zip(labels, rows)),
                     retainedMissedCancels=sum(y == "cancel" and r[0] != y and r[4]
                                               for y, r in zip(labels, rows)))
    return stats


def assess(stats):
    total = stats["all"]
    values = {"accuracy": total.get("accuracy"), "actionAccuracy": stats.get("action", {}).get("accuracy"),
              "cancelAccuracy": stats.get("cancel", {}).get("accuracy"),
              "inlineP95Us": total["inlineWallUs"].get("p95"), "workerP95Us": total["workerWallUs"].get("p95"),
              **{k: total.get(k) for k in ("wrongPreview", "executed", "timeout")}}
    output = {}
    for key, target in TARGETS.items():
        actual = values[key]
        minimum = key.lower().endswith("accuracy")
        status = "NA"
        if actual is not None:
            passed = actual >= target if minimum else actual <= target
            status = "pass" if passed else "fail"
        output[key] = {"actual": actual, "op": ">=" if minimum else "<=", "target": target, "status": status}
    return output


def score(raw, rows, cases, groups, parts):
    if cases is None:
        result = {"all": measures(rows)}
    else:
        # Keep round-three breakdowns, including the original family and error counts.
        result = cadence.score(rows, cases, groups, parts["review_probe"])
        for key, ix in parts.items():
            result[key] = measures([rows[i] for i in ix], [cases[i][2] for i in ix])
        result["control"]["choseMei"] = sum(
            rows[i][0] == ("blue" if cases[i][3] == "cabin" else "red") for i in parts["control"])
    result.update(startupUs=raw["startupUs"], prefillUs=raw["prefillUs"], targets=assess(result))
    return result


def paired(tier, runs, cases, parts):
    for before, after in combinations(ADAPTERS, 2):
        a, b = (runs[f"{tier}-{adapter}"] for adapter in (before, after))
        for key, ix in parts.items():
            old = {i for i in ix if a[i][0] == cases[i][2]}
            new = {i for i in ix if b[i][0] == cases[i][2]}
            gained, lost = len(new - old), len(old - new)
            n = gained + lost
            # Exact two-sided McNemar conditional on discordant pairs. No multiplicity correction.
            p = min(1.0, 2 * sum(math.comb(n, j) for j in range(min(gained, lost) + 1)) / (2 ** n))
            errors = {}
            for suffix, rows in (("before", a), ("after", b)):
                errors["wrong_previews_" + suffix] = sum(
                    rows[i][0] in PREVIEWS and rows[i][0] != cases[i][2] for i in ix)
                errors["retained_missed_cancels_" + suffix] = sum(
                    cases[i][2] == "cancel" and rows[i][0] != "cancel" and rows[i][4] for i in ix)
            yield {"tier": tier, "before": before, "after": after, "group": key, "n": len(ix),
                   "correct_before": len(old), "correct_after": len(new),
                   "gained": gained, "lost": lost, "both_right": len(old & new),
                   "both_wrong": len(ix) - len(old | new), "exact_p_unadjusted": p,
                   "changed_dispatch": sum(a[i][3] != b[i][3] for i in ix),
                   "changed_label": sum(a[i][0] != b[i][0] for i in ix), **errors}


def summarize(folder):
    meta = read(folder / "metadata.json")
    mode = meta["mode"]
    require(mode == "capture" or folder.resolve() != DEST.resolve(), "Wrong destination for this split")
    batch, labels = dataset(mode)
    require(all(meta[k] == v for k, v in protocol(mode, batch).items()), "Protocol changed")
    cases = groups = parts = None
    if labels:
        cases, groups = labels()
        parts = subsets(cases, groups, batch)
    out = {"mode": mode, "metadataSha256": digest(folder / "metadata.json"), "runs": {}, "paired": []}
    rows = {}
    for name in ORDER:
        path = folder / (name + ".json")
        raw = read(path)
        rows[name] = observations(name, raw, len(batch))
        stats = score(raw, rows[name], cases, groups, parts)
        out["runs"][name] = stats | {"sha256": digest(path)}
    if labels:
        for tier in adaptive.TIERS:
            out["paired"].extend(paired(tier, rows, cases, parts))
    return out


def table(pairs):
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=list(pairs[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(pairs)
    return stream.getvalue().encode("utf8")


def check(folder, strict=False):
    out = summarize(folder)
    require(out == read(folder / "summary.json"), "Summary mismatch")
    if out["paired"]:
        require(table(out["paired"]) == (folder / "paired.csv").read_bytes(), "Paired CSV mismatch")
    failed = []
    for name, stats in out["runs"].items():
        total = stats["all"]
        status = stats["targets"]
        misses = [k for k, v in status.items() if v["status"] == "fail"]
        unavailable = [k for k, v in status.items() if v["status"] == "NA"]
        print(name, "correct", total.get("correct", "NA"), "/", total["n"],
              "workers", total["workerCalls"], "model rows", total["observedModelRows"],
              "decoder", total["decoderCalls"], "inline p95 us", status["inlineP95Us"]["actual"],
              "worker p95 us", status["workerP95Us"]["actual"],
              "failed", ",".join(misses) or "-", "NA", ",".join(unavailable) or "-")
        failed.extend(misses)
    require("executed" not in failed, "Unconfirmed execution observed")
    require(not strict or not failed, "Unmet targets: " + ", ".join(sorted(set(failed))))


def capture(mode, target, engine, kit, strict=False):
    require(not target.exists(), "Use a fresh directory")
    require(mode == "capture" or target.resolve() != DEST.resolve(), "Choose a separate development directory")
    engine, kit = engine.resolve(strict=True), kit.resolve(strict=True)
    refinement.verify_runtime(engine, kit, False)
    batch, _ = dataset(mode)
    meta = protocol(mode, batch)
    meta.update(platform=platform.platform(), cpu=platform.processor(), logical=os.cpu_count())
    target.mkdir(parents=True, exist_ok=False)
    put(target / "metadata.json", meta)
    for name in ORDER:
        raw = run_one(name, batch, meta, engine, kit)
        observations(name, raw, len(batch))
        with (target / (name + ".json")).open("x", encoding="utf8", newline="\n") as stream:
            json.dump(raw, stream, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
            stream.write("\n")
        print("Recorded", name, len(batch), flush=True)
    summary = summarize(target)
    put(target / "summary.json", summary)
    if summary["paired"]:
        with (target / "paired.csv").open("xb") as stream:
            stream.write(table(summary["paired"]))
    check(target, strict)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    for option in ("smoke", "dev", "capture", "check"):
        action.add_argument("--" + option, dest="mode", action="store_const", const=option)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--engine", type=Path, default=refinement.ENGINE)
    parser.add_argument("--kit", type=Path, default=refinement.KIT)
    parser.add_argument("--require-targets", action="store_true", help="Fail if any measured target is missed")
    args = parser.parse_args()
    folder = (args.out or DEST).resolve()
    if args.mode == "check":
        check(folder, args.require_targets)
    else:
        capture(args.mode, folder, args.engine, args.kit, args.require_targets)
