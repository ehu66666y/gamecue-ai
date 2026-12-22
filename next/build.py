"""Build the portable 0.9.7 development kit from checked-in source, without downloads."""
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


def assemble(binary=None, *, study17=False):
    # Do not glob an existing inbox, locally prepared assets or generated folders.
    index = json.loads((HERE / "files.json").read_bytes())
    pinned = json.loads((HERE / "reader/runtime.json").read_bytes())
    # Reconstruct the earlier measurement without recompiling the fixed
    # reader against the old answers. Its original ledger remains mandatory.
    history = HERE / "history/preview17"
    replacements = {}
    if study17:
        raw = (history / "replaced.json").read_bytes()
        if sha256(raw).hexdigest() != "04791382944ca991ee7b62176836f627fb03217546b477cea104b361745f26cf":
            raise ValueError("Changed historical file list")
        replacements = json.loads(raw)
        for name, previous in replacements.items():
            index[name] = previous
            if name.startswith("DevKit/") and name[7:] in pinned:
                pinned[name[7:]] = previous
    parts = {}
    for name, expected in index.items():
        source, relative = (history, name + ".snapshot") if name in replacements else (SOURCE, name)
        path = (source / relative).resolve(strict=True)
        if not path.is_relative_to(source) or path.relative_to(source).as_posix() != relative:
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
    ledger = ("08aa691398168d5d43c13b58191f7666857dc367359986e5b91dcfd6dc14647a" if study17 else
              "a1985404ecbf96612ce8a6346bbd68a463a6a7dfc81680131bba627739b46566")
    if sha256(parts["SHA256SUMS.txt"]).hexdigest() != ledger:
        raise ValueError("Kit differs from the tested build")
    return parts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="A new folder for the developer kit")
    parser.add_argument("--binary", type=Path, help="Optional copy of the same checksum-pinned GC09 head")
    parser.add_argument("--study17", action="store_true", help="Reproduce the archived reader before the 0.9.7 repairs")
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Choose a fresh destination")
    files = assemble(args.binary, study17=args.study17)
    args.out.mkdir(parents=True)
    for name, raw in files.items():
        file = args.out / name
        file.parent.mkdir(exist_ok=True, parents=True)
        with file.open("xb") as dst:
            dst.write(raw)
    print(len(files), "files", sha256(files["SHA256SUMS.txt"]).hexdigest())
