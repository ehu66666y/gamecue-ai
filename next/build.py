"""Build the portable 1.0 development kit from checked-in source, without downloads."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "Developer"
sys.path.insert(0, str(HERE.parent / "preview/reader"))
import fit


def manifest(files):
    return "".join(sha256(raw).hexdigest() + "  " + path + "\n"
                   for path, raw in sorted(files.items())).encode("utf8")


def assemble(binary=None):
    # Do not glob an existing inbox, locally prepared assets or generated folders.
    index = json.loads((HERE / "files.json").read_bytes())
    pinned = json.loads((HERE / "reader/runtime.json").read_bytes())
    parts = {}
    for name, expected in index.items():
        path = (SOURCE / name).resolve(strict=True)
        if not path.is_relative_to(SOURCE) or path.relative_to(SOURCE).as_posix() != name:
            raise ValueError("Invalid kit entry " + name)
        data = path.read_bytes()
        if sha256(data).hexdigest() != expected:
            raise ValueError("Changed source " + name)
        parts[name] = data

    if binary is None:
        data, summary = fit.capsule([HERE.parent / "benchmarks" / key for key in fit.CORPORA])
        print("Rebuilt GC09", summary)
    else:
        data = binary.read_bytes()
    for name in ("CSharp/Resources/GameCueLab.bytes", "Godot/addons/gamecue_reader/speech.bin"):
        parts["DevKit/" + name] = data
    sdk = {n.removeprefix("DevKit/"): b for n, b in parts.items() if n.startswith("DevKit/")}
    for name, expected in pinned.items():
        if sha256(sdk[name]).hexdigest() != expected:
            raise ValueError("Does not match the measured runtime " + name)
    parts["DevKit/SHA256SUMS.txt"] = manifest(sdk)
    parts["SHA256SUMS.txt"] = manifest(parts)
    if sha256(parts["SHA256SUMS.txt"]).hexdigest() != "80acead4c54ab9c2d544fc70088a585cd06b21af646aa40a6f19882dbe7b15af":
        raise ValueError("Kit differs from the tested build")
    return parts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="A new folder for the developer kit")
    parser.add_argument("--binary", type=Path, help="Optional copy of the same checksum-pinned GC09 head")
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Choose a fresh destination")
    files = assemble(args.binary)
    args.out.mkdir(parents=True)
    for name, raw in files.items():
        file = args.out / name
        file.parent.mkdir(exist_ok=True, parents=True)
        with file.open("xb") as dst:
            dst.write(raw)
    print(len(files), "files", sha256(files["SHA256SUMS.txt"]).hexdigest())
