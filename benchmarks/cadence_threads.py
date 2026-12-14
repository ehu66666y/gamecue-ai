"""Development replay after disclosure of all 320 turns. Compare 4 vs 8 native threads.

This is a performance retest, not fresh validation. The third-round responsive
driver, model weights, turn order and frame cap stay fixed. Each turn starts
from a new offer, with one model startup and prefill per process.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import tempfile

import cadence07 as cadence
import review_threads as matrix
from field import PREVIEWS, put
from holdout07c import build
from review_threads import ROOT, digest, fingerprint, read, require

RECORDED = matrix.RECORDED.with_name("long-turns.json")
REFERENCE = cadence.DEST / "metadata.json"
REFERENCE_SHA = "c042f20ed4587b6571be379979d7bd599986e2901bfd555e5418b080af525fff"
MATRIX_SHA = "6d555de4e345dd2b5af17cd59aaa12bb72e6ab47dc975e878da0447a914b8aa5"
REVISION = "c55950e03099ba94c407149d2a0b01f01f0bbc0f"
# Two UI dependencies differed between the two-prompt microbenchmark and round 3.
SCENE = {
    "addons/gamecue_ai/studio.gd": "b1e25cbb063662d3992c265421507d457e52d44ce3829f3b65596124e38a14cc",
    "demo/cabin.gd": "43514e4495e4c4fae0aea02a6ece55b4d2ef7316d835dd1bb7726f4e29f6ad0e",
}
ORDER = (4, 8)


def protocol(batch):
    require(digest(REFERENCE) == REFERENCE_SHA, "Changed third-round metadata")
    ref = read(REFERENCE)
    base = matrix.protocol()
    require(base["scriptSha256"] == MATRIX_SHA and ref["mode"] == "capture"
            and base["baseManifest"] == ref["models"] and ref["models"]["threads"] == 4
            and base["console"] == ref["engine"] and base["native"] == ref["native"]
            and base["extension"] == ref["extension"] and base["fpsCap"] == ref["fpsCap"] == 60
            and ref["columns"] == cadence.COLUMNS, "Mismatched reference runtime")
    sources = base["sources"] | SCENE
    for path, sha in ref["files"].items():
        if path.startswith("godot/"):
            name = path[6:]
            require(sources.get(name, sha) == sha, "Conflicting Godot digest: " + name)
            sources[name] = sha
        elif path.endswith(".py") or path.startswith("benchmarks/holdout07c/"):
            require(digest(ROOT / path) == sha, "Scoring source changed: " + path)
    payload = json.dumps(batch, separators=(",", ":"), ensure_ascii=False).encode("utf8")
    require(len(batch) == ref["samples"] == 320
            and hashlib.sha256(payload).hexdigest() == ref["probesSha256"], "Probe drift")
    return {
        "purpose": "Post-disclosure performance retest on 320 public inputs, no holdout claim",
        "revision": REVISION, "referenceSha256": REFERENCE_SHA, "matrixSha256": MATRIX_SHA,
        "scriptSha256": digest(Path(__file__)), "probesSha256": ref["probesSha256"],
        "samples": len(batch), "tier": "generate", "adapter": "responsive",
        "order": list(ORDER), "fpsCap": ref["fpsCap"], "columns": ref["columns"],
        "sources": sources, "editor": base["editor"], "console": base["console"],
        "native": base["native"], "extension": base["extension"], "baseManifest": ref["models"],
        "percentile": "nearest rank", "missingStageUs": -1,
        "wallUs": "ask through final callback, excluding setup, startup and prefill",
        "returnUs": "time for ask to return, including inline decisions",
    }


def copy_source(name, target, sha):
    source = ROOT / "godot" / name
    if name not in SCENE or (source.is_file() and digest(source) == sha):
        matrix.copy_verified(source, target, sha)
        return
    # Read the original scene from the local commit when the working UI has
    # moved on. Never load a modified script or change the checkout.
    raw = subprocess.check_output(["git", "--no-lazy-fetch", "cat-file", "blob",
                                   REVISION + ":godot/" + name], cwd=ROOT, timeout=15)
    require(hashlib.sha256(raw).hexdigest() == sha, "Frozen scene unavailable: " + name)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(raw)
    require(digest(target) == sha, "Scene copy mismatch: " + name)


def run_one(folder, config, batch, threads):
    project = folder / "room"
    for name, key in ((matrix.EDITOR, "editor"), (matrix.CONSOLE, "console")):
        matrix.copy_verified(ROOT / ".artifacts/godot-4.8" / name, folder / name, config[key])
    (folder / "_sc_").touch()
    for name, sha in config["sources"].items():
        copy_source(name, project / name, sha)
    for name, sha in (config["native"] | {"gamecue.gdextension": config["extension"]}).items():
        matrix.copy_verified(matrix.KIT / matrix.NATIVE / name, project / matrix.NATIVE / name, sha)
    base = config["baseManifest"]
    require(read(matrix.KIT / "gamecue/bundle.json") == base, "Different source manifest")
    for role in ("intent", "generate"):
        info = base[role]
        path = Path("gamecue") / (role + ".gguf")
        require(info["file"] == path.name and (matrix.KIT / path).stat().st_size == info["bytes"],
                "Different model role or size")
        matrix.copy_verified(matrix.KIT / path, project / path, info["sha256"])

    manifest = base | {"threads": threads}
    bundle = project / "gamecue/bundle.json"
    put(bundle, manifest)
    put(folder / "cycle.json", batch)
    matrix.launch(project, folder / "editor", ["--editor", "--quit"])
    require(read(bundle) == manifest and read(folder / "cycle.json") == batch, "Changed staged inputs")
    log = matrix.launch(project, folder / "play",
                        ["--max-fps", "60", "--script", "res://tests/cadence07.gd"])
    marker = "GAMECUE_ADAPTIVE "
    require(log.count(marker) == 1, "Missing or repeated record")
    raw = json.loads(log.split(marker, 1)[1].splitlines()[0])
    require(read(bundle) == manifest, "Changed manifest during replay")
    return {"manifest": manifest, "threads": threads, **raw}


def subsets(cases, groups):
    review = [i for i, g in enumerate(groups) if g["review_probe"]]
    return {"all": list(range(len(cases))), "review_probe": review,
            "positive": [i for i in review if groups[i]["anchor"] == "mei"],
            "control": [i for i in review if groups[i]["anchor"] != "mei"],
            "action": [i for i, c in enumerate(cases) if c[2] in PREVIEWS],
            "cancel": [i for i, c in enumerate(cases) if c[2] == "cancel"]}


def summarize(config, threads, run, cases, indices):
    require(run["threads"] == threads and run["manifest"] == (config["baseManifest"] | {"threads": threads}),
            "A setting other than thread count changed")
    rows = cadence.observations("generate-responsive", run, len(cases))
    require(not any(row[5] for row in rows), "Unconfirmed execution observed")
    result = {"startupUs": run["startupUs"], "prefillUs": run["prefillUs"]}
    for key, ix in indices.items():
        sample = [rows[i] for i in ix]
        expected = [cases[i][2] for i in ix]
        stats = cadence.metrics(sample, expected)
        # A preview of the wrong object cannot count as a successful recall.
        stats.update(wallTotalUs=sum(r[1] for r in sample),
                     workerTotalUs=sum(r[1] for r in sample if r[3]),
                     actionN=sum(y in PREVIEWS for y in expected),
                     actionCorrect=sum(y in PREVIEWS and y == r[0] for y, r in zip(expected, sample)),
                     cancelPreview=sum(y == "cancel" and r[0] in PREVIEWS for y, r in zip(expected, sample)),
                     controlChoseMei=sum(rows[i][0] == ("blue" if cases[i][3] == "cabin" else "red")
                                         for i in ix if i in indices["control"]))
        result[key] = stats
    return result


def paired(runs, cases, indices):
    a, b = (runs[str(t)]["rows"] for t in ORDER)
    result = {}
    for key, ix in indices.items():
        old = {i for i in ix if a[i][0] == cases[i][2]}
        new = {i for i in ix if b[i][0] == cases[i][2]}
        shared = [i for i in ix if a[i][3] and b[i][3]]
        result[key] = {"gained": len(new - old), "lost": len(old - new),
                       "changedLabel": sum(a[i][0] != b[i][0] for i in ix),
                       "workerBoth": len(shared),
                       "changedDispatch": sum(a[i][3] != b[i][3] for i in ix),
                       "sharedWorkerWallDeltaUs": sum(b[i][1] - a[i][1] for i in shared)}
    return result


def check(record):
    config = protocol(build.probes())
    cases, groups = build.verified()
    indices = subsets(cases, groups)
    runs = record["runs"]
    require(record["config"] == config and set(runs) == set(record["summary"]) == {"4", "8"},
            "Protocol mismatch")
    require(record["sha256"] == fingerprint([config, record["environment"], runs]), "Record drift")
    for threads in ORDER:
        key = str(threads)
        stats = summarize(config, threads, runs[key], cases, indices)
        require(stats == record["summary"][key], "Summary mismatch: " + key)
        print(key, json.dumps(stats["all"], separators=(",", ":")))
    require(record["paired"] == paired(runs, cases, indices), "Paired count mismatch")


def capture(target):
    require(not target.exists(), "Choose a new output file")
    batch = build.probes()
    config = protocol(batch)
    cases, groups = build.verified()
    indices = subsets(cases, groups)
    env = {"platform": platform.platform(), "machine": platform.machine(), "cpu": platform.processor(),
           "logicalCpuCount": os.cpu_count(), "python": platform.python_version()}
    workspace = ROOT / ".artifacts/latency07c"
    workspace.mkdir(parents=True, exist_ok=True)
    runs, stats = {}, {}
    for threads in ORDER:
        key = str(threads)
        with tempfile.TemporaryDirectory(dir=workspace, prefix="long-turns-") as temp:
            runs[key] = run_one(Path(temp), config, batch, threads)
        stats[key] = summarize(config, threads, runs[key], cases, indices)
        print("Captured", key, stats[key]["all"]["workerWallUs"], flush=True)
    record = {"config": config, "environment": env, "runs": runs, "summary": stats,
              "paired": paired(runs, cases, indices), "sha256": fingerprint([config, env, runs])}
    check(record)
    target.parent.mkdir(parents=True, exist_ok=True)
    put(target, record)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    command = parser.add_mutually_exclusive_group(required=True)
    command.add_argument("--capture", action="store_true", help="Replay the verified local Windows kit")
    command.add_argument("--check", action="store_true", help="Recompute the paired summary without Godot or models")
    parser.add_argument("--out", type=Path, default=RECORDED)
    args = parser.parse_args()
    if args.capture:
        capture(args.out)
    else:
        check(read(args.out))
