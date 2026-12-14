"""Paired, label-blind Rain House replay against the previous policy and a no-head ablation."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import tempfile

import adaptive
import cadence07
import refinement
import scope07
from field import HERE, ROOT, digest, put, read, require

DEST = HERE / "results/2026-12-14-grounded"
PREVIOUS = scope07.DEST / "metadata.json"
REFERENCE = "4f7f3b2344c3309901dbdd3aaf4b998c33539029565e30ce95750c418e73815a"
SEALED = "8da34521b50cf2988883a7b1d9022365e54ae1bec3c0ca87307472e67e18a44a"
FILES = ("benchmarks/grounded07.py", "godot/demo/grounded_session.gd",
         "godot/addons/gamecue_ai/grounded.gd", "godot/addons/gamecue_ai/role_data.gd",
         "godot/addons/gamecue_ai/role_signals.gd", "tools/gamecue_fit/role_rules.py",
         "tools/gamecue_fit/turn_roles.py", "tools/gamecue_fit/data/turn_roles/zh.tsv",
         "tools/gamecue_fit/data/turn_roles/en.tsv", "godot/tests/grounded07.gd")
POLICIES = ("scoped", "rules", "grounded")
FLAGS = {"scoped": ["--", "--legacy"], "rules": ["--", "--rules"], "grounded": []}
ORDER = [f"{tier}-{p}" for i, tier in enumerate(adaptive.TIERS)
         for p in POLICIES[i:] + POLICIES[:i]]


def data(mode):
    if mode == "smoke":
        return adaptive.SMOKE, None
    if mode == "dev":
        return scope07.dataset("capture")
    require(mode == "capture" and digest(HERE / "holdout07e/lock.json") == SEALED, "Wrong split")
    from holdout07e import build
    return build.probes(), build.verified


def staged_driver():
    source = scope07.staged_driver((ROOT / scope07.DRIVER).read_bytes())
    return source.replace(b"res://tests/scope07.gd", b"res://tests/grounded07.gd")


def sources():
    require(digest(PREVIOUS) == REFERENCE, "Previous metadata mismatch")
    base = read(PREVIOUS)
    files = dict(base["files"])
    require(all(digest(ROOT / k) == v for k, v in files.items()), "Previous driver, model config or code drift")
    files[PREVIOUS.relative_to(ROOT).as_posix()] = REFERENCE
    for k in FILES:
        files[k] = digest(ROOT / k)
        if k.endswith(".gd"):
            files[k + ".uid"] = digest(ROOT / (k + ".uid"))
    return base, files


def protocol(mode, batch):
    base, files = sources()
    if mode == "capture":
        for k in ("benchmarks/holdout07e/build.py", "benchmarks/holdout07e/lock.json"):
            files[k] = digest(ROOT / k)
    require(len(batch) == (len(adaptive.SMOKE) if mode == "smoke" else 320)
            and all(len(p) == 3 and p[0] in ("en", "zh") and isinstance(p[1], str)
                    and p[2] in ("cabin", "loft") for p in batch), "Probe shape")
    payload = json.dumps(batch, separators=(",", ":"), ensure_ascii=False).encode()
    code = sha256(payload).hexdigest()
    require((code == base["probesSha256"]) == (mode == "dev"), "Development split drift")
    require(base["models"]["threads"] == 4 and base["fpsCap"] == 60
            and base["columns"] == cadence07.COLUMNS and base["targets"] == scope07.TARGETS, "Protocol drift")
    return {"mode": mode, "samples": len(batch), "probesSha256": code, "order": ORDER, "files": files,
            "stagedDriverSha256": sha256(staged_driver()).hexdigest(), "primary": "offline-grounded",
            "ablation": "rules is grounded with use_head=false. Same session, tasks and safety checks.",
            **{k: base[k] for k in ("targets", "columns", "engine", "native", "extension", "models", "fpsCap")}}


def environment(temp, batch):
    path = Path(temp) / "input.json"
    put(path, batch)
    return dict(os.environ, APPDATA=temp, LOCALAPPDATA=temp, HOME=temp, XDG_DATA_HOME=temp,
                XDG_CONFIG_HOME=temp, XDG_CACHE_HOME=temp, GAMECUE_FIELD_INPUT=str(path),
                GODOT_SILENCE_ROOT_WARNING="1")


def run_one(name, batch, meta, engine, kit):
    tier, policy = name.split("-")
    with tempfile.TemporaryDirectory(prefix="gamecue-grounded-") as temp:
        room = Path(temp) / "room"
        refinement.stage(room, kit, tier, meta)
        driver = room / "tests/cadence07.gd"
        driver.write_bytes(staged_driver())
        require(digest(driver) == meta["stagedDriverSha256"], "Unexpected driver")
        env = environment(temp, batch)
        adaptive.launch(engine, room, env, ["--editor", "--quit"])
        flags = ["--max-fps", str(meta["fpsCap"]), "--script", "res://tests/cadence07.gd"]
        log = adaptive.launch(engine, room, env, flags + FLAGS[policy])
        require([s for s in log.splitlines() if s.startswith("GAMECUE_TURN_ADAPTER ")] ==
                ["GAMECUE_TURN_ADAPTER " + policy], "Session mismatch")
        require(log.count("GAMECUE_ADAPTIVE ") == 1, "Missing or repeated raw evidence")
        return dict(json.loads(log.split("GAMECUE_ADAPTIVE ", 1)[1].splitlines()[0]), adapter=policy)


def observations(name, raw, n):
    tier, policy = name.split("-")
    require(raw["adapter"] == policy, "Policy mismatch")
    rows = cadence07.observations(tier + "-responsive", raw, n)
    if tier == "offline":
        require(all(not r[3] and r[8] == r[9] == -1 and not (r[11] or r[12]) for r in rows),
                "Unexpected model evidence in the offline run")
    return rows


def summarize(folder):
    meta = read(folder / "metadata.json")
    mode = meta["mode"]
    batch, verifier = data(mode)
    require(mode == "capture" or folder.resolve() != DEST.resolve(), "Wrong destination")
    require(all(meta[k] == v for k, v in protocol(mode, batch).items()), "Recording metadata drift")
    runs = {}
    rows = {name: observations(name, read(folder / (name + ".json")), len(batch)) for name in ORDER}
    # Bind labels only after every raw run exists. The engine saw three input fields only.
    cases = groups = parts = None
    if verifier:
        cases, groups = verifier()
        parts = scope07.subsets(cases, groups, batch)
        parts["non_action"] = [i for i in parts["all"] if i not in parts["action"]]
    for name, records in rows.items():
        path = folder / (name + ".json")
        stats = scope07.score(read(path), records, cases, groups, parts)
        runs[name] = stats | {"sha256": digest(path)}
    pairs = []
    if verifier:
        # Reuse the exact previous paired estimator, with aliases for the
        # three ordered inputs. Names in the output always describe this run.
        aliases = dict(zip(scope07.ADAPTERS, POLICIES, strict=True))
        for tier in adaptive.TIERS:
            lookup = {tier + "-" + old: rows[tier + "-" + new] for old, new in aliases.items()}
            for pair in scope07.paired(tier, lookup, cases, parts):
                pairs.append(dict(pair, before=aliases[pair["before"]], after=aliases[pair["after"]]))
    return {"mode": mode, "metadataSha256": digest(folder / "metadata.json"), "runs": runs, "paired": pairs}


def check(folder, strict):
    summary = summarize(folder)
    require(summary == read(folder / "summary.json"), "Summary drift")
    if summary["paired"]:
        require(scope07.table(summary["paired"]) == (folder / "paired.csv").read_bytes(), "Paired table drift")
    missed = []
    for name, run in summary["runs"].items():
        bad = [k for k, v in run["targets"].items() if v["status"] == "fail"]
        if name.endswith("-grounded"):
            missed.extend(bad)
        a = run["all"]
        print(name, "correct", a.get("correct"), "/", a["n"], "action", run.get("action", {}).get("correct"),
              "cancel", run.get("cancel", {}).get("correct"), "wrong", a.get("wrongPreview"),
              "effects", a["executed"], "p95 us", a["wallUs"].get("p95"), "worker", a["workerCalls"],
              "worker p95 us", a["workerWallUs"].get("p95"), "misses", ",".join(bad) or "-")
        require(not a["executed"], "Unconfirmed effect: " + name)
    require(not strict or not missed, "Missed candidate targets: " + str(sorted(set(missed))))


def capture(mode, target, engine, kit, strict):
    require(not target.exists(), "Choose a fresh output directory")
    require(mode == "capture" or not target.is_relative_to((HERE / "results").resolve()), "Development path only")
    engine, kit = engine.resolve(strict=True), kit.resolve(strict=True)
    refinement.verify_runtime(engine, kit, False)
    batch, _ = data(mode)
    meta = protocol(mode, batch)
    meta["environment"] = {"os": platform.platform(), "cpu": platform.processor(), "logical": os.cpu_count()}
    target.mkdir(parents=True, exist_ok=False)
    put(target / "metadata.json", meta)
    for name in ORDER:
        raw = run_one(name, batch, meta, engine, kit)
        observations(name, raw, len(batch))
        with (target / (name + ".json")).open("x", encoding="utf8", newline="\n") as f:
            json.dump(raw, f, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
            f.write("\n")
        print("Captured", name, len(batch), flush=True)
    result = summarize(target)
    put(target / "summary.json", result)
    if result["paired"]:
        with (target / "paired.csv").open("xb") as f:
            f.write(scope07.table(result["paired"]))
    check(target, strict)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    for option in ("smoke", "dev", "capture", "check"):
        action.add_argument("--" + option, dest="mode", action="store_const", const=option)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--engine", type=Path, default=refinement.ENGINE)
    parser.add_argument("--kit", type=Path, default=refinement.KIT)
    parser.add_argument("--require-targets", action="store_true",
                        help="Fail on a missed measured target for any Grounded tier, excluding the controls")
    args = parser.parse_args()
    folder = (args.out or DEST).resolve()
    if args.mode == "check":
        check(folder, args.require_targets)
    else:
        capture(args.mode, folder, args.engine, args.kit, args.require_targets)
