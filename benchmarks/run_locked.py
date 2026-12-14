"""Materialize the exact source of the pre-registered run, independent of the current checkout."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / "benchmarks/transfer.lock.json"
LOCK_DIGEST = "d83ab0d5d93499e579fe759a3f3ae6527d7eed1f2fcbf7ac54bd6f86a497e6b4"


def stage(dest):
    raw = LOCK.read_bytes()
    if hashlib.sha256(raw).hexdigest() != LOCK_DIGEST:
        raise ValueError("The approved transfer lock changed.")
    names = json.loads(raw)["files"]
    for name in [*names, "benchmarks/transfer.lock.json", "LICENSE", "NOTICE"]:
        source = ROOT / name
        # Keep the measured client, voting and timeout behavior, even after live updates.
        if name in {"godot/addons/gamecue_ai/client.gd", "godot/addons/gamecue_ai/specialists.gd",
                    "native/runtime.cpp",
                    "tools/gamecue_fit/driver.gd", "tools/gamecue_fit/measure.py", "tools/gamecue_fit/runner.py"}:
            source = ROOT / "benchmarks/fixtures" / ("transfer-" + source.name)
        elif name == "godot/addons/gamecue_ai/bundle.gd":
            source = ROOT / "benchmarks/pinned/grounded/bundle.gd.txt"
        contents = source.read_bytes()
        if name in names and hashlib.sha256(contents).hexdigest() != names[name]:
            raise ValueError(f"Frozen input changed: {name}")
        target = dest / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(contents)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        stage(root)
        sys.exit(subprocess.call([sys.executable, "-B", root / "benchmarks/transfer.py", *sys.argv[1:]]))
