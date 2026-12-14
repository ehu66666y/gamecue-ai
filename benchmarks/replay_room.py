"""Verify the original Rain House and Field recordings without changing the live game."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CABIN = "benchmarks/results/2026-12-13-cabin/"
FIELD = "benchmarks/results/2026-12-13-field/"
PINS = {
    "godot/addons/gamecue_ai/interaction.gd",
    "godot/addons/gamecue_ai/client.gd", "godot/addons/gamecue_ai/bundle.gd",
    "godot/addons/gamecue_ai/frame_policy.gd", "godot/addons/gamecue_ai/specialists.gd",
    "godot/addons/gamecue_ai/smart_object.gd", "godot/demo/cabin_world.gd",
}

# Authenticate the two source lists before following any path they contain.
SEALED = {
    CABIN + "records.json": "410d8422595539ac112b535311d4941500cb85c92df4bb739e07a868fb1ec0e9",
    CABIN + "initial.json": "d14a162035862a8c9cd56624f108690c2fe00c8805d51a2a9eeeb345ef1aa558",
    CABIN + "followup.json": "4871e1f29c1a2e0bb84a0e55f17447e1aa9604bf6197e282b676c9e831179b64",
    FIELD + "environment.json": "832546d50cc3eecfe8ce711e83a68e4ec566b4fa911c365c18345c98788fb865",
    FIELD + "summary.json": "b5ab2ebc0062a3910ffcb831d04ef0b45d2ae67476b557c633076df8ae1004d7",
    "benchmarks/cabin.py": "8c3f06dc180539b677485d0b0b65ef90bbf8c6cd028fd0813212bbc43e6da599",
    "benchmarks/field_chart.py": "a393e6466899787b7d1210e7fa8885c78dd4291ecde6a7b911e097c1a8b1bb9c",
}


def stage(folder):
    def copy(name, expected=None):
        if Path(name).is_absolute() or ".." in Path(name).parts:
            raise ValueError("Invalid replay path: " + name)
        source = ROOT / name
        if name in PINS:
            source = ROOT / "benchmarks/pinned/grounded" / (source.name + ".txt")
        if source.resolve(strict=True) != source or not source.is_file():
            raise ValueError("Redirected replay input: " + name)
        raw = source.read_bytes()
        if expected and sha256(raw).hexdigest() != expected:
            raise ValueError("Archive SHA-256 mismatch: " + name)
        target = folder / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            stream.write(raw)

    for name, seal in SEALED.items():
        copy(name, seal)
    sources = {}
    for name, key in ((CABIN + "records.json", "sources"), (FIELD + "environment.json", "files")):
        for path, seal in json.loads((folder / name).read_bytes())[key].items():
            if sources.setdefault(path, seal) != seal:
                raise ValueError("Conflicting recorded hashes: " + path)
    for name, seal in sources.items():
        copy(name, seal)
    for name in (CABIN + "initial-recipe.json", CABIN + "initial-world.gd", "benchmarks/cabin-followup.json",
                 "benchmarks/results/2026-12-13-specialists/live/limits.json",
                 FIELD + "accepted.json", FIELD + "field.svg", FIELD + "trials.csv",
                 "docs/figures/field-en.svg", "docs/figures/field-zh.svg"):
        copy(name)
    for tier in ("offline", "intent", "generate"):
        for adapter in ("candidate", "baseline"):
            for trial in (1, 2, 3):
                copy(f"{FIELD}{tier}-{adapter}-{trial}.json")


def check():
    with tempfile.TemporaryDirectory(prefix="gamecue-room-") as temp:
        stage(Path(temp))
        for script in ("cabin", "field", "field_chart"):
            subprocess.run([sys.executable, "-EsSB", f"benchmarks/{script}.py", "--check"], cwd=temp, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", required=True)
    parser.parse_args()
    check()
