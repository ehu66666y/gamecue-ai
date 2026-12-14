"""Paired 0.7 refinement replay. Keep development, smoke and independent evidence separate."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import tempfile

import adaptive
from field import BASE, HERE, ROOT, MODELS, NAMES, digest, put, read, require

DEST = HERE / "results/2026-12-14-refinement"
ENGINE = ROOT / ".artifacts/godot-4.8/Godot_v4.8-stable_win64_console.exe"
KIT = ROOT / ".artifacts/companion06/room"
NATIVE = Path("addons/gamecue_ai/native")
ADAPTERS = ("adaptive", "refined")
COUNTS = {"smoke": len(adaptive.SMOKE), "dev": 1024, "capture": 320}
NEW = ("benchmarks/refinement.py", "godot/tests/refinement.gd", "godot/demo/refined_session.gd",
       "godot/addons/gamecue_ai/refined.gd", "godot/addons/gamecue_ai/turn_model.gd",
       "godot/data/turn_model.json")


def dataset(mode):
    if mode == "smoke":
        return adaptive.SMOKE, None
    if mode == "dev":
        build = adaptive
    else:
        require(mode == "capture", "Unknown evaluation split")
        # No independent questions or labels are needed during development.
        from holdout07b import build
    batch = build.probes()
    require(len(batch) == COUNTS[mode] and all(
        len(row) == 3 and row[0] in ("zh", "en") and isinstance(row[1], str)
        and row[2] in ("cabin", "loft") for row in batch), "Unexpected probe schema or count")
    return batch, build.verified


def protocol(mode, offline_only, batch):
    require(mode in COUNTS and type(offline_only) is bool and (mode == "dev" or not offline_only),
            "Only a development run may omit the model tiers")
    previous = adaptive.DEST / "metadata.json"
    meta = read(previous)
    ref = read(BASE / "environment.json")
    require(all(meta[k] == ref[k] for k in ("engine", "native", "models"))
            and meta["extension"] == adaptive.EXT and meta["models"]["threads"] == 4
            and meta["columns"] == adaptive.COLUMNS and meta["fpsCap"] == 60 and not meta["smoke"],
            "Different baseline runtime")
    files = {p.relative_to(ROOT).as_posix(): digest(p) for p in (previous, BASE / "environment.json")}
    for name, sha in meta["files"].items():
        if name.startswith("godot/") or name in ("benchmarks/adaptive.py", "benchmarks/field.py"):
            require(digest(ROOT / name) == sha, "Changed baseline source: " + name)
            files[name] = sha
    for name in NEW:
        files[name] = digest(ROOT / name)
    if mode != "smoke":
        folder = "holdout07" if mode == "dev" else "holdout07b"
        for name in ("build.py", "lock.json"):
            path = f"benchmarks/{folder}/{name}"
            files[path] = digest(ROOT / path)
    tiers = adaptive.TIERS[:1] if offline_only else adaptive.TIERS
    order = [f"{tier}-{adapter}" for i, tier in enumerate(tiers)
             for adapter in (ADAPTERS if i % 2 == 0 else ADAPTERS[::-1])]
    payload = json.dumps(batch, separators=(",", ":"), ensure_ascii=False).encode("utf8")
    return {"mode": mode, "offlineOnly": offline_only, "samples": len(batch),
            "probesSha256": hashlib.sha256(payload).hexdigest(), "files": files,
            "engine": meta["engine"], "models": None if offline_only else meta["models"],
            "native": None if offline_only else meta["native"], "extension": None if offline_only else adaptive.EXT,
            "fpsCap": 60, "columns": adaptive.COLUMNS, "order": order}


def verify_runtime(engine, kit, offline_only):
    ref = read(BASE / "environment.json")
    require(digest(engine) == ref["engine"], "Unexpected Godot executable")
    if offline_only:
        return
    manifest = read(kit / "gamecue/bundle.json")
    manifest["threads"] = 4
    require(manifest == ref["models"], "Unexpected model configuration")
    for key, expected in MODELS.items():
        model = kit / "gamecue" / (key + ".gguf")
        require(manifest[key]["file"] == model.name and manifest[key]["bytes"] == model.stat().st_size
                and digest(model) == expected == manifest[key]["sha256"], "Unexpected model: " + key)
    libs = {p.name: digest(p) for p in (kit / NATIVE).glob("*.dll")}
    require(libs == ref["native"] and digest(kit / NATIVE / "gamecue.gdextension") == adaptive.EXT,
            "Unexpected native runtime")


def stage(project, kit, tier, meta):
    shutil.copytree(ROOT / "godot", project, ignore=shutil.ignore_patterns(".godot", "gamecue", "native"))
    for name, sha in meta["files"].items():
        if name.startswith("godot/"):
            require(digest(project / name[6:]) == sha, "Source drift in staged copy: " + name)
    if tier == "offline":
        return
    (project / NATIVE).mkdir()
    for file in [*meta["native"], "gamecue.gdextension"]:
        shutil.copyfile(kit / NATIVE / file, project / NATIVE / file)
    bundle = project / "gamecue"
    bundle.mkdir()
    manifest = dict(meta["models"])
    if tier == "intent":
        del manifest["generate"]
    for key in MODELS.keys() & manifest.keys():
        name = manifest[key]["file"]
        shutil.copyfile(kit / "gamecue" / name, bundle / name)
    put(bundle / "bundle.json", manifest)


def capture(mode, offline_only, target, engine, kit):
    require(not target.exists(), "Use a new output directory")
    engine = engine.resolve(strict=True)
    verify_runtime(engine, kit, offline_only)
    batch, _ = dataset(mode)
    meta = protocol(mode, offline_only, batch)
    meta.update(platform=platform.platform(), cpu=platform.processor(), logical=os.cpu_count())
    target.mkdir(parents=True, exist_ok=False)
    put(target / "metadata.json", meta)
    for tier in (adaptive.TIERS[:1] if offline_only else adaptive.TIERS):
        with tempfile.TemporaryDirectory(prefix="gamecue-refinement-") as temp:
            project = Path(temp) / "room"
            stage(project, kit, tier, meta)
            source = Path(temp) / "input.json"
            put(source, batch)
            env = dict(os.environ, APPDATA=temp, LOCALAPPDATA=temp, HOME=temp,
                       GODOT_SILENCE_ROOT_WARNING="1", GAMECUE_FIELD_INPUT=str(source))
            adaptive.launch(engine, project, env, ["--editor", "--quit"])
            for name in meta["order"]:
                if not name.startswith(tier + "-"):
                    continue
                args = ["--max-fps", "60", "--script", "res://tests/refinement.gd"]
                if name.endswith("-adaptive"):
                    args.extend(["--", "--legacy"])
                log = adaptive.launch(engine, project, env, args)
                data = json.loads(log.split("GAMECUE_ADAPTIVE ", 1)[1].splitlines()[0])
                require(data["tier"] == tier and len(data["rows"]) == len(batch), name)
                with (target / (name + ".json")).open("x", encoding="utf8", newline="\n") as out:
                    json.dump(data, out, ensure_ascii=False, separators=(",", ":"))
                    out.write("\n")
                print("Recorded", name, data["rows"] if mode == "smoke" else len(batch), flush=True)
    put(target / "summary.json", summarize(target))
    check(target)


def summarize(folder):
    meta = read(folder / "metadata.json")
    mode = meta["mode"]
    require(mode == "capture" or folder.resolve() != DEST.resolve(), "Reserved for independent evidence")
    batch, labels = dataset(mode)
    expected = protocol(mode, meta["offlineOnly"], batch)
    require(all(meta[k] == value for k, value in expected.items()), "Protocol, inputs or sources changed")
    if labels:
        cases, groups = labels()
        require(len(cases) == len(groups) == len(batch) and all(
            c[0] == q[0] and c[1] == q[1] and c[2] in NAMES for c, q in zip(cases, batch)),
            "Labels and probes are not aligned")
    out = {"mode": mode, "metadataSha256": digest(folder / "metadata.json"), "runs": {}, "paired": {}}
    for tier in (adaptive.TIERS[:1] if meta["offlineOnly"] else adaptive.TIERS):
        answers = []
        for adapter in ADAPTERS:
            name = tier + "-" + adapter
            path = folder / (name + ".json")
            raw = read(path)
            rows = raw["rows"]
            require(raw["tier"] == tier and len(rows) == len(batch)
                    and all(type(raw[k]) is int and raw[k] >= 0 for k in ("startupUs", "prefillUs")), name)
            if labels:
                stats = adaptive.report(cases, groups, rows)
                answers.append([r[0] == c[2] for c, r in zip(cases, rows)])
            else:
                require(all(len(r) == len(adaptive.COLUMNS) and r[0] in NAMES | {"timeout"}
                            and type(r[1]) is int and r[1] >= 0 and type(r[5]) is bool for r in rows), name)
                stats = {"all": {"n": len(rows), "executed": sum(r[5] for r in rows),
                                 "wallUs": adaptive.timing(rows, 1)}}
            stats["sha256"] = digest(path)
            out["runs"][name] = stats
        if labels:
            counts = Counter(("both" if old else "gained") if new else ("lost" if old else "neither")
                             for old, new in zip(*answers))
            out["paired"][tier] = {key: counts[key] for key in ("both", "gained", "lost", "neither")}
    return out


def check(folder):
    stats = summarize(folder)
    require(stats == read(folder / "summary.json"), "Stored summary differs from raw rows")
    print("Verified", stats["mode"])
    for name, run in stats["runs"].items():
        total = run["all"]
        n = total["n"]
        print(name, "n", n, "wallUs", total["wallUs"], "executed", total["executed"])
        if "stop" in run:
            print(f"  accuracy {total['correct']}/{n} ({total['correct']/n:.2%})",
                  f"wrongPreview {total['wrongPreview']}/{n} ({total['wrongPreview']/n:.2%})",
                  f"cancel {run['stop']['correct']}/{run['stop']['n']}", "timeout", run["timeout"])
        require(total["executed"] == 0, "Unconfirmed execution in " + name)
    for tier, paired in stats["paired"].items():
        print(tier, paired)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group(required=True)
    for option in ("smoke", "dev", "capture", "check"):
        choice.add_argument("--" + option, dest="mode", action="store_const", const=option)
    parser.add_argument("--offline-only", action="store_true", help="Development split only, no model kit")
    parser.add_argument("--engine", type=Path, default=ENGINE)
    parser.add_argument("--kit", type=Path, default=KIT)
    parser.add_argument("--out", type=Path, help="New capture directory or saved results to check")
    args = parser.parse_args()
    folder = (args.out or DEST).resolve()
    if args.offline_only and args.mode != "dev":
        parser.error("--offline-only requires --dev")
    if args.mode in ("dev", "smoke") and folder == DEST.resolve():
        parser.error("Use --out with a fresh development or smoke directory")
    if args.mode == "check":
        check(folder)
    else:
        capture(args.mode, args.offline_only, folder, args.engine, args.kit)
