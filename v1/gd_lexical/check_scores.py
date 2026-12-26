"""Compare the optimized head with the unmodified model on CPU. No network required."""
from argparse import ArgumentParser
import base64
import hashlib
import itertools
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import short_scores as scores


def require(value, error):
    if not value:
        raise ValueError(error)


def test_bias(source):
    weights = scores.inspect(source)
    require(weights is not None, "Head outside the supported range")
    table = list(scores.constants(weights))
    require(len(table) == 234, "Unexpected factor count")
    block = scores.BLOCK
    cases = 0
    for phase, verbs, nouns, shared, question, width in itertools.product(
            range(3), range(3), range(3), range(2), range(2), range(6)):
        shape = nouns + 3 * verbs + 9 * shared
        indices = (phase * 36 + shape * 2 + question, 108 + shape * 6 + width, 216 + phase * 6 + width)
        actual = []
        for axis in range(3):
            word = sum(table[i][axis] for i in indices)
            low = (word + 32768) % 65536 - 32768
            actual.extend([low, (word - low) >> 16])
        # Direct, unfactored reference with ordinary six-lane signed arithmetic.
        features = {1: 2, block + 4097: 1, block + 100020: 1, block + 150020: 1, 2: 2,
                    block + (3 * verbs + nouns + 1) * 4096 + 2: 1}
        for key, magnitude in zip((200000, 200001 + phase, 201000 + shape, 202000 + shape + phase * 20,
                                   203000 + shape + phase * 20 + question * 60, 204000 + shape + width * 20,
                                   205000 + width + phase * 8), (1, 2, 2, 3, 2, 1, 1), strict=True):
            features[block + key] = magnitude
        expected = [sum(weights[key][i] * weight for key, weight in features.items() if key in weights)
                    for i in range(6)]
        require(actual == expected, f"Mismatch at {phase}, {shape}, {question}, {width}")
        cases += 1
    return cases


def test_fallback(source):
    changed = source.replace("func _init()", "func _init_variant()", 1)
    require(scores.optimize(changed) == changed, "Unrecognized implementation was specialized")
    raw = re.search(r'^const RAW := \("([A-Za-z0-9+/=]+)"\)$', source, re.M)[1]
    data = bytearray(base64.b64decode(raw))
    for value in (1, 2, 0x14009):
        struct.pack_into("<I", data, 20, value)
        data[-32:] = hashlib.sha256(data[:-32]).digest()
        altered = source.replace(raw, base64.b64encode(data).decode(), 1)
        require(scores.optimize(altered) == altered, "Reserved token or role specialized")
    data[-1] ^= 1
    corrupt = source.replace(raw, base64.b64encode(data).decode(), 1)
    try:
        scores.optimize(corrupt)
    except ValueError:
        return
    raise ValueError("Broken classifier digest not detected")


def check(base, kit, engine):
    prefix = Path("Godot/addons/gamecue_reader")
    total = 0
    with tempfile.TemporaryDirectory() as directory:
        app = Path(directory)
        pairs = []
        for head in scores.HEADS:
            name = head + "_head.gd"
            original = (base / prefix / name).read_text(encoding="utf8")
            generated = (kit / prefix / name).read_text(encoding="utf8")
            require(scores.optimize(original) == generated and generated != original, name)
            total += test_bias(original)
            test_fallback(original)
            if engine:
                (app / name).write_bytes(original.encode())
                (app / ("fast_" + name)).write_bytes(generated.encode())
                pairs.append(f'[preload("{name}"), preload("fast_{name}")]')
        print(total, "unfactored bias comparisons passed across five heads")
        if not engine:
            return
        (app / "project.godot").write_bytes(b"config_version=5\n[debug]\nfile_logging/enable_file_logging=false\n")
        code = (HERE / "check_scores.gd.inc").read_text(encoding="utf8")
        (app / "scores.gd").write_bytes(code.replace("TABLES", ",\n\t".join(pairs)).encode())
        result = subprocess.run([engine.resolve(strict=True), "--headless", "--path", app, "--log-file",
                                 app / "check.log", "--script", "scores.gd"], cwd=app, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, timeout=90,
                                env={**os.environ, "APPDATA": str(app / "profile"), "XDG_DATA_HOME": str(app / "data")})
        out = result.stdout.decode("utf8", "replace")
        require(result.returncode == 0 and "ERROR:" not in out and "SCORE_PARITY " in out, out[:1200])
        print(out.strip().splitlines()[-1])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--base", type=Path, required=True, help="Pristine DevKit directory")
    cli.add_argument("--kit", type=Path, required=True, help="Candidate DevKit directory")
    cli.add_argument("--engine", type=Path)
    args = cli.parse_args()
    check(args.base, args.kit, args.engine)
