"""Time the Rain House reach review on two public smoke prompts. No task labels or holdout run."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import tempfile

from adaptive import BASE, COLUMNS, DEST, EXT, MODELS, NAMES, ROOT, SMOKE, digest, launch, read, require, timing

METADATA = DEST / "metadata.json"
RECORDED = DEST / "review.json"
ENGINE = ROOT / ".artifacts/godot-4.8/Godot_v4.8-stable_win64_console.exe"
KIT = ROOT / ".artifacts/companion06/room"
NATIVE = Path("addons/gamecue_ai/native")
ORDER = ("intent-adaptive", "generate-adaptive", "generate-legacy")
# Alternate languages, then exchange layouts. One complete cycle is discarded
# from steady-state statistics. Preserve its raw observations in the archive.
CYCLE = SMOKE[:2] + [[lang, text, "loft" if layout == "cabin" else "cabin"]
                     for lang, text, layout in SMOKE[:2]]
WARMUP, TRIALS = 4, 32


def configuration():
    meta = read(METADATA)
    ref = read(BASE / "environment.json")
    require(all(meta[k] == ref[k] for k in ("engine", "native", "models"))
            and meta["extension"] == EXT and meta["fpsCap"] == 60 and meta["models"]["threads"] == 4
            and meta["columns"] == COLUMNS and not meta["smoke"], "Different runtime protocol")
    for name, sha in meta["files"].items():
        if name.startswith("godot/") or name in ("benchmarks/adaptive.py", "benchmarks/field.py"):
            require(digest(ROOT / name) == sha, "Changed source: " + name)
    return {"metadataSha256": digest(METADATA), "scriptSha256": digest(Path(__file__)),
            "engine": meta["engine"], "native": meta["native"], "extension": EXT, "models": meta["models"],
            "fpsCap": meta["fpsCap"], "columns": COLUMNS, "order": list(ORDER),
            "cycle": CYCLE, "warmup": WARMUP, "measured": TRIALS}


def verify_kit(config):
    require(digest(ENGINE) == config["engine"], "Different Godot executable")
    manifest = read(KIT / "gamecue/bundle.json")
    require(manifest == config["models"], "Bundle differs from recorded settings")
    for k, sha in MODELS.items():
        model = KIT / "gamecue" / (k + ".gguf")
        require(manifest[k]["file"] == model.name and model.stat().st_size == manifest[k]["bytes"]
                and digest(model) == sha == manifest[k]["sha256"], "Model mismatch: " + k)
    libs = {p.name: digest(p) for p in (KIT / NATIVE).glob("*.dll")}
    require(libs == config["native"] and digest(KIT / NATIVE / "gamecue.gdextension") == EXT,
            "Native runtime mismatch")


def capture(config, name):
    tier, adapter = name.split("-")
    with tempfile.TemporaryDirectory(dir=ROOT / ".artifacts", prefix="review07-") as temp:
        project = Path(temp) / "room"
        shutil.copytree(ROOT / "godot", project, ignore=shutil.ignore_patterns(".godot", "gamecue", "native"))
        source = Path(temp) / "input.json"
        source.write_text(json.dumps(CYCLE * ((WARMUP + TRIALS) // len(CYCLE)), ensure_ascii=False), "utf8")
        env = dict(os.environ, APPDATA=temp, LOCALAPPDATA=temp, HOME=temp, GAMECUE_FIELD_INPUT=str(source),
                   GODOT_SILENCE_ROOT_WARNING="1")
        (project / NATIVE).mkdir()
        for file in [*config["native"], "gamecue.gdextension"]:
            shutil.copyfile(KIT / NATIVE / file, project / NATIVE / file)
        bundle = project / "gamecue"
        bundle.mkdir()
        manifest = dict(config["models"])
        if tier == "intent":
            del manifest["generate"]
        for k in MODELS.keys() & manifest.keys():
            shutil.copyfile(KIT / "gamecue" / (k + ".gguf"), bundle / (k + ".gguf"))
        (bundle / "bundle.json").write_text(json.dumps(manifest), "utf8")
        launch(ENGINE, project, env, ["--editor", "--quit"])
        args = ["--max-fps", "60", "--script", "res://tests/adaptive_field.gd"]
        if adapter == "legacy":
            args += ["--", "--legacy"]
        log = launch(ENGINE, project, env, args)
        return json.loads(log.split("GAMECUE_ADAPTIVE ", 1)[1].splitlines()[0])


def summarize(name, data):
    rows = data["rows"]
    require(data["tier"] == name.split("-")[0] and len(rows) == WARMUP + TRIALS
            and all(type(data[k]) is int and data[k] >= 0 for k in ("startupUs", "prefillUs")), name)
    for row in rows:
        require(len(row) == len(COLUMNS) and row[0] in NAMES | {"timeout"}
                and all(type(row[i]) is bool for i in (3, 4, 5))
                and all(type(row[i]) is int and row[i] >= (-1 if i >= 8 else 0) for i in (1, 6, 7, 8, 9))
                and row[6] <= row[1] and all(isinstance(row[i], str) for i in (2, 10)), "Invalid row: " + name)
        require(not row[5], "Unconfirmed execution: " + name)
    measured = rows[WARMUP:]
    # Wall includes the host's next-frame polling delay. A negative stage time
    # denotes an unobserved stage. The legacy adapter does not export stage spans.
    stats = {COLUMNS[i]: timing(measured, i) for i in (1, 6, 7, 8, 9)}
    stats.update(worker=sum(r[3] for r in measured), executed=sum(r[5] for r in measured),
                 outcomes=dict(Counter(r[0] for r in measured)), reasons=dict(Counter(r[10] for r in measured)))
    stats["byLanguage"] = {lang: timing(measured[offset::2], 1) for offset, lang in enumerate(("zh", "en"))}
    return stats


def fingerprint(runs):
    return hashlib.sha256(json.dumps(runs, sort_keys=True, separators=(",", ":")).encode("utf8")).hexdigest()


def check(record):
    require(record["config"] == configuration() and set(record["runs"]) == set(ORDER),
            "Protocol or source drift")
    require(fingerprint(record["runs"]) == record["runsSha256"], "Timing record drift")
    for name in ORDER:
        stats = summarize(name, record["runs"][name])
        require(record["summary"][name] == stats, "Summary mismatch: " + name)
        print(name, json.dumps(stats, ensure_ascii=False))


def measure(target):
    require(not target.exists(), "Use a new output path")
    config = configuration()
    verify_kit(config)
    runs = {name: capture(config, name) for name in ORDER}
    record = {"config": config, "platform": platform.platform(), "cpu": platform.processor(),
              "logical": os.cpu_count(), "runs": runs, "runsSha256": fingerprint(runs),
              "summary": {name: summarize(name, data) for name, data in runs.items()}}
    check(record)
    raw = json.dumps(record, ensure_ascii=False, separators=(",", ":")).encode("utf8") + b"\n"
    require(len(raw) < 100_000, "Unexpectedly large record")
    with target.open("xb") as dest:
        dest.write(raw)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="Verify saved results without starting an engine")
    mode.add_argument("--capture", action="store_true", help="Replay the two public prompts with the pinned local kit")
    parser.add_argument("--out", type=Path, default=RECORDED, help="Record to verify or new output file")
    args = parser.parse_args()
    if args.check:
        check(read(args.out))
    else:
        measure(args.out)
