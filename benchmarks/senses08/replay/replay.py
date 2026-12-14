"""Reconstruct the unmodified baseline checker in an isolated source tree."""
from hashlib import sha256
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PROTOCOL = Path("benchmarks/senses08")
RESULT = Path("benchmarks/results/2026-12-14-senses08")
FROZEN = "a1c7d113bc7d31b29bd9416da7420bc6cea2dd6747d16fe505e683d4e2ec73b4"
SEAL = "62abf0c0aed4d543efbe1f19c301a308bdf77e9d442d49ac5c74203e2c11fc24"
PINS = {
    "godot/addons/gamecue_ai/interaction.gd": "interaction.gd.txt",
    "godot/addons/gamecue_ai/perception.gd": "perception.gd.txt",
    "godot/addons/gamecue_ai/rules.gd": "rules.gd.txt",
    "packages/com.lsm.gameai/Runtime/GameCue.cs": "GameCue.cs.txt",
    "packages/com.lsm.gameai/Runtime/InteractionSession.cs": "InteractionSession.cs.txt",
    "packages/com.lsm.gameai/Runtime/Perception.cs": "Perception.cs.txt"
}


def read(file):
    if not file.is_file() or file.resolve() != file or not file.is_relative_to(ROOT):
        raise ValueError(f"Unexpected or redirected input {file.name}")
    return file.read_bytes()


def stage(dest):
    frozen = read(ROOT / PROTOCOL / "frozen.json")
    if sha256(frozen).hexdigest() != FROZEN:
        raise ValueError("Baseline source and oracle manifest changed")
    sources = json.loads(frozen)["sources"]
    if not PINS.keys() <= sources.keys():
        raise ValueError("Unknown pinned source")
    for name, expected in sources.items():
        origin = HERE / PINS[name] if name in PINS else ROOT / name
        data = read(origin)
        if sha256(data).hexdigest() != expected:
            raise ValueError("Source hash mismatch: " + name)
        out = dest / name
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
    anchor = read(ROOT / PROTOCOL / "capture.sha256")
    if anchor != (SEAL + "\n").encode():
        raise ValueError("Original measurement digest changed")
    (dest / PROTOCOL / "capture.sha256").write_bytes(anchor)
    (dest / PROTOCOL / "frozen.json").write_bytes(frozen)
    (dest / RESULT).mkdir(parents=True)
    for file in (ROOT / RESULT).iterdir():
        (dest / RESULT / file.name).write_bytes(read(file))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rerun", action="store_true", help="Time all original hosts in a private copy")
    parser.add_argument("--tests", action="store_true", help="Also run the frozen negative controls")
    parser.add_argument("--editor", type=Path)
    parser.add_argument("--godot", type=Path, default=ROOT / ".artifacts/godot-4.8/Godot_v4.8-stable_win64_console.exe")
    if (args := parser.parse_args()).rerun and args.editor is None:
        parser.error("--rerun requires --editor")
    work = ROOT / ".artifacts/senses08-fast"
    work.mkdir(parents=True, exist_ok=True)
    if work.resolve() != work:
        raise ValueError("Unexpected workspace redirection")
    with tempfile.TemporaryDirectory(dir=work, prefix="replay-") as fresh:
        folder = Path(fresh)
        stage(folder)
        python = [sys.executable, "-I", "-B"]
        runner = [*python, PROTOCOL / "run.py"]
        subprocess.run([*runner, "--check"], cwd=folder, timeout=90, check=True)
        if args.tests:
            subprocess.run([*python, PROTOCOL / "test_audit.py"], cwd=folder, timeout=90, check=True)
        if args.rerun:
            subprocess.run([*runner, "--rerun", "--editor", args.editor.resolve(), "--godot", args.godot.resolve()],
                           cwd=folder, timeout=720, check=True)


if __name__ == "__main__":
    main()
