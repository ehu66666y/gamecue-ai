"""Round seven. Compare two separately built versions of Scene on the same offline inputs."""

import argparse
from contextlib import contextmanager
from functools import partial
from hashlib import sha256
from io import BytesIO
import os
from pathlib import Path
import re
import subprocess
import tempfile
from unittest.mock import patch

import interruptions07
import scene07 as scene
import unity07
from field import HERE, ROOT, digest, put, read, require
from scene07 import (dataset as dev_dataset, driver as scene_driver, failures as scene_failures,
                     observations as scene_observations, overlap as dev_overlap, paths as scene_paths,
                     protocol as scene_protocol, turns_score as scene_score)

DEST = HERE / "results/2026-12-14-revision"
WORK = ROOT / ".artifacts/revision07"
LOCK = HERE / "revision07-lock.json"
SPLITS = ("holdout07g", "interrupt07c")
BASE = "355956c112e8e7404f82dd2cd7d171358ac06cd5"
MANIFEST = scene.DEST / "metadata.json"
MANIFEST_SHA = "eea8a63858fcfbaf37b2749a73f8a31dfd2bda4ecae278b9175a2149988971a9"
POLICIES = ("baseline", "scene")
ORDER = ("godot-baseline", "godot-scene", "mono-scene", "mono-baseline")
RUNTIME = ("godot/", "packages/", "tests/")
DEVELOPMENT = HERE / "revision07-development.json"
CHANGES = {"godot/addons/gamecue_ai/smart_object.gd", "godot/demo/cabin_world.gd", "godot/demo/adaptive_session.gd",
           "godot/addons/gamecue_ai/scene_turns.gd", "godot/addons/gamecue_ai/scene_data.gd",
           "packages/com.lsm.gameai/Runtime/SceneIntent.cs", "packages/com.lsm.gameai/Runtime/SceneData.cs"}
RAW = {("turns", "godot"): {"adapter", "tier", "startupUs", "prefillUs"},
       ("turns", "mono"): {"run", "processWallUs", "setupUs", "rulesUs", "firstGreetingUs"},
       ("interruptions", "godot"): {"frames", "policy"}, ("interruptions", "mono"): {"policy"}}


def previous():
    require(digest(MANIFEST) == MANIFEST_SHA, "Historical Scene source manifest changed")
    return read(MANIFEST)


def locks(mode):
    if mode == "dev":
        return None
    require(mode == "capture", "Invalid split")
    # Check the builders before importing either of them.
    lock = read(LOCK)
    for panel in SPLITS:
        for name in ("build.py", "lock.json"):
            require(digest(HERE / panel / name) == lock[panel][name], "Changed " + panel + "/" + name)
    require(digest(DEVELOPMENT) == lock["development"], "Changed development fingerprints")
    return lock["blindSha256"]


def paths(mode):
    yield "benchmarks/revision07.py"
    for name in scene_paths("dev"):
        if mode == "dev" or not name.startswith("benchmarks/holdout07d/"):
            yield name
    for module in sorted((ROOT / "tools/gamecue_fit").glob("scene_*.py")):
        if module.stem not in scene.FIT.split():
            yield module.relative_to(ROOT).as_posix()
    if mode == "capture":
        yield LOCK.relative_to(ROOT).as_posix()
        yield DEVELOPMENT.relative_to(ROOT).as_posix()
        for panel in SPLITS:
            yield f"benchmarks/{panel}/lock.json"
            yield f"benchmarks/{panel}/build.py"


def dataset(mode):
    if mode == "dev":
        return dev_dataset(mode)
    from holdout07g import build as turns
    from interrupt07c import build as stops
    probes, cases = turns.probes(), stops.verified()
    require(len(probes) == 320 and all(len(q) == 3 and q[0] in ("zh", "en") and q[1]
            and not set("\t\r\n").intersection(q[1]) and q[2] in ("cabin", "loft") for q in probes),
            "Invalid turn projection")
    require(sha256(scene.encoded(probes) + b"\n").hexdigest() == read(LOCK)["blindProbesSha256"],
            "Host inputs differ from the frozen blind review projection")
    batch = interruptions07.inputs(cases)
    require(len(cases) == 176 and len(batch) == 272, "Interruption quota drift")
    return {"turns": probes, "interruptions": batch}, turns.verified, cases


def overlap(mode, probes, cases):
    if mode == "dev":
        return dev_overlap(mode, probes, cases)
    from holdout07g import build

    def keys(text):
        return tuple(sha256(k.encode()).hexdigest() for k in build.keys(text))

    panels = [[keys(q[1]) for q in rows] for rows in (probes, cases)]
    require(all(len({k[0] for k in rows}) == len(rows) for rows in panels), "Duplicate test strings")
    result = {}

    def compare(name, index, size):
        report = result[name] = {"rows": size}
        for kind, rows in zip(scene.PANELS, panels, strict=True):
            report[kind] = [i for i, (x, _) in enumerate(rows, 1) if x in index[0]]
            report["masked" + kind.title()] = [i for i, (x, m) in enumerate(rows, 1)
                                               if x not in index[0] and m in index[1]]

    for name in scene.TRAINING:
        training = [keys(line.split("\t")[1]) for lang in ("zh", "en")
                    for line in (ROOT / f"tools/gamecue_fit/data/{name}/{lang}.tsv").read_text("utf8").splitlines()]
        compare(name, tuple(map(set, zip(*training))), len(training))
    secondary = [row for group in read(DEVELOPMENT).values() for row in group]
    compare("secondaryDevelopment", tuple(map(set, zip(*secondary, strict=True))), len(secondary))
    compare("prior", build.reference(), sum(n for n, _ in build.PRIOR.values()))
    shared = tuple(set(a) & set(b) for a, b in zip(*(zip(*panel) for panel in panels), strict=True))
    compare("otherPanel", shared, None)
    return result


def protocol(mode, batches, cases, blind):
    meta = scene_protocol(mode, batches, cases, blind)
    old = previous()
    for name, seal in old["files"].items():
        if name.startswith(("benchmarks/holdout07f/", "benchmarks/interrupt07b/", "tools/gamecue_fit/scene_")):
            continue
        require(name in CHANGES or meta["files"].get(name) == seal, "Unrelated source change: " + name)
    require(meta["projectSha256"] == old["projectSha256"] and meta["compilerFlags"] == old["compilerFlags"]
            and all(h == old["stagedDriverSha256"][key.split("/")[0] + "/scene"]
                    for key, h in meta["stagedDriverSha256"].items()), "Changed historical Scene driver")
    meta["baseline"] = {"commit": BASE, "manifestSha256": MANIFEST_SHA,
                        "files": {k: v for k, v in old["files"].items() if k.startswith(RUNTIME)}}
    meta["targets"]["accuracy"] = ">=0.95"
    meta["scoring"] = "Same Scene adapter and inputs, two source trees. First pass only, per host. No pooling."
    return meta


def stage_baseline(work, files):
    """Read pinned Git blobs locally. Neither a checkout nor a network fetch is necessary."""
    request = "".join(f"{BASE}:{name}\n" for name in files).encode()
    result = subprocess.run(["git", "--no-replace-objects", "cat-file", "--batch"], cwd=ROOT, input=request,
                            env=dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL=""),
                            capture_output=True, check=True, timeout=60)
    blobs = BytesIO(result.stdout)
    for name, seal in files.items():
        header = blobs.readline().split()
        require(len(header) == 3 and header[1] == b"blob", f"Missing Git object {BASE}:{name}")
        data = blobs.read(int(header[2]))
        require(blobs.read(1) == b"\n" and sha256(data).hexdigest() == seal, "Wrong Git blob: " + name)
        target = work / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    require(not blobs.read(), "Unexpected Git output")
    (work / "godot/project.godot").write_bytes(scene.PROJECT)


def observations(folder, panel, name, raw, batch):
    host = name.split("-")[0]
    require(set(raw) == RAW[panel, host] | {"rows", "trial", "metadataSha256"}
            and raw["trial"] == panel + "/" + name and raw["metadataSha256"] == digest(folder / "metadata.json"),
            "Observation belongs to a different run: " + panel + "/" + name)
    return scene_observations(panel, host + "-scene", raw, batch)


def turns_score(rows, cases, parts):
    report = scene_score(rows, cases, parts)
    for split in ("all", "unseen"):
        if split in report:
            total = report[split]
            total["shortfall"] = {str(p): max(0, (p * total["n"] + 99) // 100 - total["correct"]) for p in (90, 95, 99)}
    return report


def failures(turns, stops):
    missed = [k for k in scene_failures(turns, stops) if k != "accuracy"]
    if turns["all"]["shortfall"]["95"]:
        missed.insert(0, "accuracy")
    if "unseen" in turns and turns["unseen"]["shortfall"]["95"]:
        missed.append("unseenAccuracy")
    return missed


@contextmanager
def experiment(mode, folder):
    # Keep the original scorers, column validators, paired tests and archive checks.
    # These aliases exist only inside this standalone experiment, never in Scene.
    with patch.multiple(scene, ORDER=ORDER, POLICIES=POLICIES, BLIND=locks(mode), paths=paths, dataset=dataset,
                        overlap=overlap, driver=lambda panel, _: scene_driver(panel, "scene"), protocol=protocol,
                        observations=partial(observations, folder), turns_score=turns_score, failures=failures):
        yield


def runtime(meta):
    env = meta["environment"]
    pinned = previous()["environment"]["sha256"]
    require(env["baselineSha256"] == pinned, "Baseline build differs from the published Scene binaries")
    hashes = env["sha256"]
    require(set(hashes) == set(pinned) and all(re.fullmatch("[a-f0-9]{64}", h) for h in hashes.values())
            and all(hashes[k] == pinned[k] for k in ("Unity.exe", "mono.exe", "csc.dll")),
            "Changed Unity toolchain or missing binaries")


def record(mode, folder, editor, engine, blind):
    require(not folder.exists(), "Choose a fresh evidence directory")
    require(mode == "capture" or folder.is_relative_to((ROOT / ".artifacts").resolve()), "Dev belongs in .artifacts")
    engine = engine.resolve(strict=True)
    require(engine.name == next(iter(scene.GODOT)) and all(digest(engine.with_name(k)) == v
            for k, v in scene.GODOT.items()), "Expected the pinned Godot 4.8 launcher and engine")
    WORK.mkdir(parents=True, exist_ok=True)
    with experiment(mode, folder), tempfile.TemporaryDirectory(dir=WORK) as temp:
        if blind:
            require(mode == "capture" and digest(blind) == scene.BLIND, "Unsealed blind review")
        batches, _, cases = dataset(mode)
        meta = protocol(mode, batches, cases, bool(blind))
        trees = {k: Path(temp) / k for k in POLICIES}
        stage_baseline(trees["baseline"], meta["baseline"]["files"])
        scene.stage(trees["scene"], meta)
        builds = {}
        for key, tree in trees.items():
            staged = {k: tree / getattr(unity07, k).relative_to(ROOT) for k in ("PACKAGE", "RUNNER", "CATALOG")}
            with patch.multiple(unity07, ROOT=tree, **staged):
                builds[key] = unity07.compile_runner(editor, tree)
        old, new = (builds[k][2] for k in POLICIES)
        require(all(old[k] == v for k, v in new.items() if k != "sha256"), "Changed runtime between builds")
        meta["environment"] = new | {"baselineSha256": old["sha256"]}
        runtime(meta)
        folder.mkdir(parents=True, exist_ok=False)
        put(folder / "metadata.json", meta)
        seal = digest(folder / "metadata.json")
        for item in meta["order"]:
            panel, name = item.split("/")
            host, version = name.split("-")
            batch, work = batches[panel], trees[version]
            if host == "godot":
                raw = scene.godot(engine, work, panel, "scene", batch, meta)
            else:
                mono, exe, _ = builds[version]
                with patch.object(unity07, "CATALOG", work / unity07.CATALOG.relative_to(ROOT)):
                    raw = (unity07.run_one(mono, exe, "scene-1", batch) if panel == "turns"
                           else interruptions07.managed(mono, exe, "scene", batch))
            raw.update(trial=item, metadataSha256=seal)
            path = folder / (item + ".json")
            path.parent.mkdir(exist_ok=True)
            with path.open("xb") as stream:
                stream.write(scene.encoded(raw) + b"\n")
            scene.observations(panel, name, raw, batch)
            print("Recorded", item, len(batch), flush=True)
        if blind:
            with (folder / "blind.json").open("xb") as stream:
                stream.write(blind.read_bytes())
        put(folder / "summary.json", scene.summarize(folder))


def check(folder, strict=False, archive=None):
    meta = read(folder / "metadata.json")
    runtime(meta)
    with experiment(meta["mode"], folder):
        summary = scene.check(folder, archive=archive)
    for host in scene.HOSTS:
        total = summary["turns"][host + "-scene"]["all"]
        print(host, "more correct turns to 90% / 95% / 99%:", *(total["shortfall"][k] for k in ("90", "95", "99")))
    missed = {h: summary["missedTargets"][h + "-scene"] for h in scene.HOSTS}
    require(not strict or not any(missed.values()), "Scene missed targets: " + str(missed))
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    for option in ("dev", "capture", "check"):
        action.add_argument("--" + option, dest="mode", action="store_const", const=option)
    parser.add_argument("--out", type=Path, help="Fresh recording folder or existing evidence to verify")
    parser.add_argument("--engine", type=Path, default=scene.refinement.ENGINE)
    parser.add_argument("--editor", type=Path, help="Unity 2022.3.62f2c1 executable location, never launched")
    parser.add_argument("--blind", type=Path, help="Optional frozen blind review, copied after all recordings")
    parser.add_argument("--archive", metavar="SUMMARY_SHA256", help="Verify published evidence after source changes")
    parser.add_argument("--require-targets", action="store_true", help="Require 95%% and every safety and latency gate")
    args = parser.parse_args()
    target = (args.out or DEST).resolve()
    if args.mode != "capture" and args.blind:
        parser.error("--blind is only used with --capture")
    if args.mode != "check":
        if args.archive or not args.editor or (args.mode == "dev" and not args.out):
            parser.error("Recording requires --editor, development requires --out, --archive is check-only")
        record(args.mode, target, args.editor, args.engine, args.blind)
    check(target, args.require_targets, args.archive)
