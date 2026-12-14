"""Compare native thread counts on the two public Rain House prompts. No holdout or network."""
import argparse
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
KIT = ROOT / ".artifacts/companion06/room"
NATIVE = Path("addons/gamecue_ai/native")
EDITOR = "Godot_v4.8-stable_win64.exe"
CONSOLE = "Godot_v4.8-stable_win64_console.exe"
METADATA = HERE / "results/2026-12-14-adaptive/metadata.json"
RECORDED = HERE / "results/2026-12-14-cadence/threads.json"
REFERENCE = "b460ef7ce834df682add952d670a6beff2ddd8214b67b85ff354120bbe64b046"
EDITOR_SHA = "8c7728414c31641c0ce9411dc0e00f2f06915890d7fbf94e63b6592379ee491c"
# Frozen additions to the earlier adaptive runtime. The benchmark driver is the only edited copy.
EXTRA = {
    "addons/gamecue_ai/behavior_heads.gd": "dbc05d6330f430b215cb1362805a25970b2b2d062c61f64709d7f1859ae8e095",
    "addons/gamecue_ai/crowd.gd": "c6d02c197979447e50f631d128a0a0f8346e904b367ec8efb622f114d5e80d16",
    "addons/gamecue_ai/plugin.cfg": "9a09366f1bef5acf9a0009de48fe6d07901da4c3f5791b9cc18c6f81e6ee5a0e",
    "addons/gamecue_ai/studio.gd": "915ab7d1fe3ca76f303ec8b3911214e23657db6018a07504bc0d4b4562066b99",
    "addons/gamecue_ai/studio_plugin.gd": "1476b27bbc08170a924eb01912c76c250289d4c1fb62a87b53ec27fd90af41d5",
    "demo/cabin.gd": "5e411746d8e98558696442230504ea230e6f88ce847db3c42d1b0509869c6f51",
    "demo/cabin.tscn": "cda9bf1d99b7bfa54768571b06d03105f95dc0d799fad4069679dfc1447c4a79",
    "demo/cabin_art.gd": "14d6af22b250000586a0eaab0ad93720747ecab729d7baea572aef8231df6996",
    "demo/crowd.gd": "2d7612fe94fe2d64e4d5c098baaeade2de62183594f5fcc59fb136f140ccb0c9",
    "demo/crowd.tscn": "88a3ac8f1a698e2624d71294237003431f27878e77cc5cda4286f8a705167ab8",
    "demo/crowd_scenario.gd": "bcaadbbb60a44e9b728aec38d6f1933337e8ca28436158e0cb869f59483343e1",
    "demo/delivery.gd": "02edf621729c87fe72a5f73e471d5d104efb4e988119768b12abd553a104dd09",
    "demo/ferry.gd": "9d98a4d98e2131d3f8af0f194aa9faab6ed4e86b89b291172b1a94b195ff7866",
    "demo/ferry.tscn": "931492450ca9721c58fa4a8b925da07867deaecbba57753784537a25c9179440",
    "demo/guide.gd": "b83e6db4d96c67b985b835cf436291e97ce610e943b287559bcf16d3975e6c71",
    "demo/refined_session.gd": "c4fe00dcaedff6cdb0889d1d4edb9994051a49e04824daaf964dd66dd703f60e",
    "addons/gamecue_ai/refined.gd": "e0b91604502cf217ee5d46c6ff3a1721238f9517ac25de69deea6269cf3ee17f",
    "addons/gamecue_ai/turn_model.gd": "54bd0af8894b5bd285f726edaaf45f776be624781dd1950cb0c0151074caf0dd",
    "data/turn_model.json": "428a60673b1451cf534954dca43c9c7e8341d71c69f7949ee59adeea5c766557",
}
ORDER = (4, 6, 8)
WARMUP, TRIALS = 4, 48
CYCLE = [["zh", "拿把伸手就够得着的", "cabin"], ["en", "Easiest to reach", "loft"],
         ["zh", "拿把伸手就够得着的", "loft"], ["en", "Easiest to reach", "cabin"]]
SPANS = ("wallUs", "returnUs", "setupUs", "encoderUs", "decoderUs")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def fingerprint(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def protocol():
    require(digest(METADATA) == REFERENCE, "Changed reference metadata")
    ref = read(METADATA)
    files = {p[6:]: h for p, h in ref["files"].items()
             if p.startswith("godot/") and p != "godot/tests/field.gd"}
    return {"referenceSha256": REFERENCE, "scriptSha256": digest(Path(__file__)), "sources": files | EXTRA,
            "editor": EDITOR_SHA, "console": ref["engine"], "native": ref["native"], "extension": ref["extension"],
            "baseManifest": ref["models"], "order": list(ORDER), "cycle": CYCLE,
            "fpsCap": 60, "warmup": WARMUP, "measured": TRIALS, "columns": ref["columns"] + ["kv"],
            "missingStageUs": -1, "percentile": "nearest rank", "kit": "generate"}


def copy_verified(source, target, sha):
    require(source.is_file() and source.resolve() == source.absolute() and digest(source) == sha,
            "Unverified input " + source.name)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)
    require(digest(target) == sha, "Copy mismatch " + target.name)


def prepare(config, folder):
    project = folder / "room"
    for name, sha in ((EDITOR, config["editor"]), (CONSOLE, config["console"])):
        copy_verified(ROOT / ".artifacts/godot-4.8" / name, folder / name, sha)
    (folder / "_sc_").touch()
    for path, sha in config["sources"].items():
        copy_verified(ROOT / "godot" / path, project / path, sha)
    for name, sha in (config["native"] | {"gamecue.gdextension": config["extension"]}).items():
        copy_verified(KIT / NATIVE / name, project / NATIVE / name, sha)
    base = config["baseManifest"]
    require(read(KIT / "gamecue/bundle.json") == base and base["threads"] == 4, "Wrong reference model kit")
    for role in ("intent", "generate"):
        info = base[role]
        path = Path("gamecue") / (role + ".gguf")
        require(info["file"] == path.name and (KIT / path).stat().st_size == info["bytes"], "Wrong role")
        copy_verified(KIT / path, project / path, info["sha256"])

    # Keep adaptive_field's timings. Only swap the session and report extra metadata after timing.
    driver = project / "tests/adaptive_field.gd"
    code = driver.read_text("utf8")
    for old, new in [
            ("res://demo/adaptive_session.gd", "res://demo/refined_session.gd"),
            ("var decoder := -1", 'var decoder := -1\n\t\tvar kv := ""'),
            ('if stage.stage=="decoder":', 'if stage.stage=="kv":\n\t\t\t\tkv = stage.result\n\t\t\tif stage.stage=="decoder":'),
            ('decoder,trace.get("reason","")]', 'decoder,trace.get("reason",""),kv]'),
            ('"rows":rows', '"rows":rows,"cpu":OS.get_processor_name(),"engine":Engine.get_version_info().string')]:
        require(code.count(old) == 1, "Driver drift")
        code = code.replace(old, new)
    driver.write_text(code, encoding="utf8", newline="\n")
    (folder / "cycle.json").write_text(json.dumps(CYCLE * ((WARMUP + TRIALS) // 4), ensure_ascii=False), "utf8")
    return project


def launch(project, profile, flags):
    profile.mkdir()
    folder = project.parent
    env = dict(os.environ, APPDATA=str(profile), LOCALAPPDATA=str(profile), HOME=str(profile),
               GAMECUE_FIELD_INPUT=str(folder / "cycle.json"))
    result = subprocess.run([folder / CONSOLE, "--headless", "--path", project, *flags], cwd=project,
                            env=env, capture_output=True, timeout=180, encoding="utf8", errors="replace",
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    log = result.stdout + result.stderr
    if result.returncode or "ERROR:" in log:
        raise RuntimeError("\n".join(line for line in log.splitlines() if "ERROR:" in line)[-1800:] or log[-1200:])
    return log


def timing(values):
    samples = sorted(v for v in values if v >= 0)
    n = len(samples)
    if not n:
        return {"n": 0}
    return {"n": n, **{f"p{q}": samples[math.ceil(q * n / 100) - 1] for q in (50, 95, 99)}, "max": samples[-1]}


def group(rows):
    return {**{key: timing(row[key] for row in rows) for key in SPANS},
            "workers": sum(row["worker"] for row in rows),
            "decoderObserved": sum(row["decoderUs"] >= 0 for row in rows),
            "executed": sum(row["executed"] for row in rows),
            "outcomes": dict(Counter(row["actual"] for row in rows)),
            "kv": dict(Counter(row["kv"] or "unobserved" for row in rows)),
            "reasons": dict(Counter(row["reason"] for row in rows))}


def summary(config, run):
    require(run["tier"] == "generate" and len(run["rows"]) == WARMUP + TRIALS
            and all(type(run[k]) is int and run[k] >= 0 for k in ("startupUs", "prefillUs")),
            "Unexpected kit or row count")
    data = []
    for raw in run["rows"]:
        row = dict(zip(config["columns"], raw, strict=True))
        require(all(type(row[k]) is bool for k in ("worker", "retained", "executed"))
                and all(isinstance(row[k], str) for k in ("source", "actual", "reason", "kv"))
                and all(type(row[k]) is int and row[k] >= (-1 if k in ("encoderUs", "decoderUs") else 0)
                        for k in SPANS) and row["returnUs"] <= row["wallUs"], "Invalid observation")
        require(not row["executed"], "Unconfirmed execution")
        require(row["kv"] in ("", "prefix", "prefill") and
                (row["decoderUs"] < 0 or (row["worker"] and row["kv"])), "Missing decoder evidence")
        data.append(row)
    # A missing decoder span is never charged as a fast zero. Expired reviews may lose their trace.
    data = data[WARMUP:]
    return group(data) | {"byLanguage": {"zh": group(data[::2]), "en": group(data[1::2])}}


def check(record):
    config = protocol()
    require(record["config"] == config and set(record["runs"]) == {str(t) for t in ORDER}, "Protocol mismatch")
    require(record["sha256"] == fingerprint([config, record["environment"], record["runs"]]), "Record drift")
    for threads in ORDER:
        key = str(threads)
        run = record["runs"][key]
        require(run["threads"] == threads and run["cpu"] == record["runs"]["4"]["cpu"]
                and run["engine"] == record["runs"]["4"]["engine"], "Different environment")
        stats = summary(config, run)
        require(record["summary"][key] == stats, "Summary mismatch")
        print(threads, json.dumps({k: stats[k] for k in (*SPANS, "workers", "decoderObserved", "executed")}))


def capture(target):
    require(not target.exists(), "Choose a new output path")
    config = protocol()
    workspace = ROOT / ".artifacts/latency07c"
    workspace.mkdir(parents=True, exist_ok=True)
    runs, stats = {}, {}
    env = {"platform": platform.platform(), "machine": platform.machine(), "logicalCpuCount": os.cpu_count(),
           "python": platform.python_version()}
    with tempfile.TemporaryDirectory(dir=workspace, prefix="matrix-") as path:
        project = prepare(config, Path(path))
        for threads in ORDER:
            key = str(threads)
            manifest = config["baseManifest"] | {"threads": threads}
            (project / "gamecue/bundle.json").write_text(json.dumps(manifest), encoding="utf8")
            if threads == ORDER[0]:
                launch(project, project.parent / "editor", ["--editor", "--quit"])
            log = launch(project, project.parent / key, ["--max-fps", "60", "--script", "res://tests/adaptive_field.gd"])
            run = json.loads(log.split("GAMECUE_ADAPTIVE ", 1)[1].splitlines()[0])
            run["threads"] = threads
            runs[key] = run
            stats[key] = summary(config, run)
            print("Captured", key, stats[key]["decoderUs"], flush=True)
    record = {"config": config, "environment": env, "runs": runs, "summary": stats,
              "sha256": fingerprint([config, env, runs])}
    check(record)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("x", encoding="utf8", newline="\n") as stream:
        json.dump(record, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    command = parser.add_mutually_exclusive_group(required=True)
    command.add_argument("--capture", action="store_true", help="Run all three thread counts on the verified Windows kit")
    command.add_argument("--check", action="store_true", help="Verify raw records and recompute summaries without Godot")
    parser.add_argument("--out", type=Path, default=RECORDED)
    args = parser.parse_args()
    if args.capture:
        capture(args.out)
    else:
        check(read(args.out))
