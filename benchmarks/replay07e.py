"""Recheck the five historical v0.7 policies and their paired records offline."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
RESULTS = "benchmarks/results/2026-12-14-grounded/"
REPEATS = "benchmarks/results/2026-12-14-cadence/repeats.json"
PINS = {
    "godot/addons/gamecue_ai/interaction.gd",
    "godot/addons/gamecue_ai/client.gd", "godot/addons/gamecue_ai/bundle.gd",
    "godot/addons/gamecue_ai/frame_policy.gd", "godot/addons/gamecue_ai/specialists.gd",
    "packages/com.lsm.gameai/Runtime/InteractionSession.cs",
    "godot/addons/gamecue_ai/plugin.cfg",
    "godot/addons/gamecue_ai/adaptive.gd",
    "godot/addons/gamecue_ai/smart_object.gd",
    "godot/addons/gamecue_ai/studio.gd",
    "godot/demo/cabin.gd",
    "godot/demo/cabin_world.gd",
    "godot/demo/adaptive_session.gd",
    "packages/com.lsm.gameai/Components/GameCueCompanion.cs",
    "packages/com.lsm.gameai/Runtime/ScopedTurns.cs",
}

# These exact summaries authenticate the original metadata, file lists and runs.
# The original validators still recompute the metrics and check the protocols.
SUMMARIES = {
    "": "86de76e5ba779ebea1aa465eee8db4a1a8d5958466a2441b82f13e925fcf45ff",
    "unity/": "2864a88e2fc624aa423f614fbeda884fdb8c83b8433be31ce0362f56ad816e4f",
    "interruptions/": "dabb9eff32e928e37513f918ec297d18c5abd2a8f56e951eee03e6ea17cb01c1",
}
PAIRED_SHA = "0aa21626331c0a6e8dc685842d8cf392ec57074b7427edd0e8ed2d105d07b60d"
COMPARISON_SHA = "66f23b772d4c791d857712402cff7f810da8df776363ade811ed4c1d20cb4153"
REPEATS_SHA = "06040997e7e8b33fde3d37cc3acdd7f0cb87ac37c407a76724d5a27ebc72279b"


def stage(folder):
    # Populate an empty tree by following sealed lists, never a checkout glob.
    # In particular, unity07.py must discover exactly the original Runtime/*.cs.
    copied = {}

    def copy(name, expected):
        out = folder / name
        if name in copied:
            if copied[name] != expected:
                raise ValueError("Conflicting recorded hashes for " + name)
            return out
        if not out.is_relative_to(folder) or ".." in Path(name).parts:
            raise ValueError("Invalid archived path: " + name)
        source = ROOT / name
        if name in PINS:
            source = ROOT / "benchmarks/pinned/grounded" / (source.name + ".txt")
        if not source.is_file() or source.resolve() != source:
            raise ValueError("Missing or redirected archive input: " + str(source))
        raw = source.read_bytes()
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError("Archive SHA-256 mismatch: " + str(source))
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("xb") as handle:
            handle.write(raw)
        copied[name] = expected
        return out

    for suffix, sha in SUMMARIES.items():
        base = RESULTS + suffix
        summary = json.loads(copy(base + "summary.json", sha).read_bytes())
        metadata = json.loads(copy(base + "metadata.json", summary["metadataSha256"]).read_bytes())
        for name, expected in metadata["files"].items():
            copy(name, expected)
        for run, stats in summary["runs"].items():
            copy(base + run + ".json", stats["sha256"])
    copy(RESULTS + "paired.csv", PAIRED_SHA)
    copy(RESULTS + "unity/comparison.json", COMPARISON_SHA)

    # adaptive.py imports the first builder even when scoring a later round.
    adaptive = json.loads((folder / "benchmarks/results/2026-12-14-adaptive/metadata.json").read_bytes())
    first = "benchmarks/holdout07/build.py"
    copy(first, adaptive["files"][first])

    # Both input locks were verified against the capture metadata above.
    holdout = json.loads((folder / "benchmarks/holdout07e/lock.json").read_bytes())
    for name, sha in holdout["sha256"].items():
        copy("benchmarks/holdout07e/" + name, sha)
    for name, prior in holdout["prior"].items():
        copy("benchmarks/" + name, prior["sha256"])
    interrupts = json.loads((folder / "benchmarks/interrupt07/lock.json").read_bytes())
    copy("benchmarks/interrupt07/cases.json", interrupts["cases_sha256"])

    config = json.loads(copy(REPEATS, REPEATS_SHA).read_bytes())["config"]
    copy("benchmarks/review_repeats.py", config["scriptSha256"])
    copy("benchmarks/review_threads.py", config["threadDriverSha256"])
    for name, expected in config["sources"].items():
        copy("godot/" + name, expected)


    # Earlier measurements used mixed-type array ordering before the shared
    # numeric distance fix. Recheck their original code in the same sealed tree.
    manifest = copy("benchmarks/pinned/grounded/previous.json",
                    "1a18e7da243c2b9ad0d3639652f7a03d6ff350519b636c01126cf74f806396b8")
    for name, expected in json.loads(manifest.read_bytes()).items():
        copy(name, expected)


def check(require_targets):
    workspace = ROOT / ".artifacts"
    workspace.mkdir(exist_ok=True)
    failed = []
    with tempfile.TemporaryDirectory(prefix="replay07e-", dir=workspace) as tmp:
        stage(Path(tmp))
        for script in ("adaptive", "adaptive_chart", "review07", "refinement", "refinement_report",
                       "cadence07", "review_threads", "review_repeats", "paired07", "cadence_threads",
                       "scope07", "grounded07", "unity07", "interruptions07"):
            print(f"Checking archived {script}", flush=True)
            args = [sys.executable, "-EsSB", f"benchmarks/{script}.py", "--check"]
            if require_targets and script in ("grounded07", "interruptions07", "scope07"):
                args.append("--require-targets")
            if subprocess.run(args, cwd=tmp).returncode:
                failed.append(script)
    if failed:
        raise SystemExit("Archived checks failed: " + ", ".join(failed))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", required=True)
    parser.add_argument("--require-targets", action="store_true",
                        help="Also enforce the original Grounded and interruption thresholds")
    check(parser.parse_args().require_targets)
