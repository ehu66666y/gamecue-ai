"""Fit one cosmetic gesture profile from local CSV demonstrations with Python 3.10+."""
import argparse
import csv
from hashlib import sha256
import io
import math
from pathlib import Path
import random
import re
import struct

FEATURES = ["emphasis", "pace", "fatigue", "familiarity", "energy", "nuance"]
TARGETS = ["peak", "attack_ms", "hold_ms", "release_ms", "lean"]
BOUNDS = [(0.05, 1), (40, 360), (0, 480), (60, 560), (0, 1)]
INPUTS, HIDDEN, OUTPUTS, SCALE = 6, 8, 5, 64
HEADER = b"GCG1" + bytes((INPUTS, HIDDEN, OUTPUTS, SCALE))
SPLIT = HIDDEN * (INPUTS + 1)
COUNT = SPLIT + OUTPUTS * (HIDDEN + 1)
MAX_BYTES = 1 << 20
MAX_TAKES = 512


def quantize(x):
    """Use the same binary32 input as a Unity float, then round half up in binary64."""
    return int(struct.unpack("<f", struct.pack("<f", x))[0] * 255.0 + 0.5)


def _number(token, name, line, bounds=(0, 1)):
    if len(token) > 32 or not re.fullmatch(r"(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)", token):
        raise ValueError(f"line {line}, {name}: expected a decimal")
    value = float(token)
    if not bounds[0] <= value <= bounds[1] or (name.endswith("_ms") and not value.is_integer()):
        unit = " whole milliseconds" if name.endswith("_ms") else ""
        raise ValueError(f"line {line}, {name}: expected {bounds[0]}..{bounds[1]}{unit}")
    return value


def _read(path):
    with path.open("rb") as source:
        data = source.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("CSV exceeds 1 MiB")
    table = csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    header = next(table, None)
    summaries = header == FEATURES + TARGETS
    if not summaries and header != ["take", *FEATURES, "ms", "weight"]:
        raise ValueError("expected the summary or sampled take header in the documented order")
    takes = {}
    for row in table:
        line = table.line_num
        if len(row) != len(header):
            raise ValueError(f"line {line}: missing or extra columns")
        if summaries:
            if len(takes) >= MAX_TAKES:
                raise ValueError("too many demonstrations")
            x = tuple(quantize(_number(v, key, line)) for key, v in zip(FEATURES, row))
            y = tuple(_number(v, key, line, limits) for key, v, limits in zip(TARGETS, row[6:], BOUNDS))
            takes[line] = x, y
        else:
            tag = row[0]
            if not re.fullmatch("[A-Za-z0-9_-]{1,64}", tag):
                raise ValueError(f"line {line}: invalid take ID")
            if tag not in takes and len(takes) >= MAX_TAKES:
                raise ValueError("too many demonstrations")
            x = tuple(quantize(_number(v, key, line)) for key, v in zip(FEATURES, row[1:]))
            fixed, keys = takes.setdefault(tag, (x, []))
            ms = int(_number(row[-2], "time_ms", line, (0, 1400)))
            weight = _number(row[-1], "weight", line)
            if fixed != x or len(keys) >= 512 or (ms <= keys[-1][0] if keys else ms != 0):
                raise ValueError(f"line {line}: check context, key count, and increasing times from zero")
            keys.append((ms, weight))
    if len({x for x, _ in takes.values()}) < 8:
        raise ValueError("provide at least eight distinct demonstration contexts")
    if summaries:
        return list(takes.values())
    return [(x, _summarize(tag, keys)) for tag, (x, keys) in takes.items()]


def _summarize(tag, keys):
    """Fit a single clean rise, plateau and fall. Preserve explicit peak keys."""
    peak = max(value for _, value in keys)
    if len(keys) < 5 or peak < 0.05 or keys[0][1] != 0 or keys[-1][1] != 0:
        raise ValueError(f"{tag}: expected at least five keys, neutral endpoints, and peak >= 0.05")
    top = [ms for ms, value in keys if value == peak]
    a, h, r = top[0], top[-1] - top[0], keys[-1][0] - top[-1]
    if not (40 <= a <= 360 and h <= 480 and 60 <= r <= 560):
        raise ValueError(f"{tag}: attack, hold or release outside the profile range")
    slopes = []
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if (t0 < top[-1] and v1 < v0) or (t1 > top[0] and v1 > v0):
            raise ValueError(f"{tag}: split multiple pulses and clean noisy samples before fitting")
        if 0 < t1 < a or top[-1] < t1 < keys[-1][0]:
            slopes.append((t1 / a if t1 < a else (keys[-1][0] - t1) / r, v1 / peak))
    if not slopes:
        raise ValueError(f"{tag}: add a key between neutral and peak")

    def loss(lean):
        total = 0.0
        for t, target in slopes:
            u = t + (1.6 * lean - 0.8) * t * (1.0 - t)
            total += (u * u * (3.0 - 2.0 * u) - target) ** 2
        return total

    return peak, a, h, r, min((i / 100 for i in range(101)), key=loss)


def read(path):
    try:
        return _read(path)
    except (ValueError, csv.Error) as exc:
        raise ValueError(f"{path.name}: {exc}") from exc


def fit(rows):
    """Full-batch Adam on a 6 -> 8 ReLU -> 5 regression network, then signed Q6."""
    samples = [
        ([2 * u / 255 - 1 for u in x] + [1.0],
         [(v - lo) / (hi - lo) for v, (lo, hi) in zip(y, BOUNDS)])
        for x, y in rows
    ]
    rng = random.Random(19171)
    w = [rng.uniform(-0.27, 0.27) for _ in range(COUNT)]
    for j in range(6, SPLIT, 7):
        w[j] = 0.35
    for j in range(SPLIT + 8, COUNT, 9):
        w[j] = 0.4
    first, second = [0.0] * COUNT, [0.0] * COUNT
    for epoch in range(1, 161):
        grad = [0.0] * COUNT
        for x, targets in samples:
            hidden = [max(0.0, sum(w[j + k] * x[k] for k in range(7)))
                      for j in range(0, SPLIT, 7)] + [1.0]
            back = [0.0] * HIDDEN
            for i, y in enumerate(targets):
                j = SPLIT + i * 9
                diff = sum(w[j + k] * hidden[k] for k in range(9)) - y
                for k in range(HIDDEN):
                    grad[j + k] += diff * hidden[k]
                    back[k] += diff * w[j + k]
                grad[j + HIDDEN] += diff
            for i in range(HIDDEN):
                if hidden[i] > 0:
                    for k in range(7):
                        grad[i * 7 + k] += back[i] * x[k]
        rate = 0.018 * math.sqrt(1 - 0.999 ** epoch) / (1 - 0.9 ** epoch)
        for j, g in enumerate(grad):
            g = g / len(samples) + 0.0001 * w[j]
            first[j] = 0.9 * first[j] + 0.1 * g
            second[j] = 0.999 * second[j] + 0.001 * g * g
            w[j] -= rate * first[j] / (math.sqrt(second[j]) + 1e-8)
    weights = [min(127, max(-127, round(v * SCALE))) for v in w]
    # Correct the mean offset introduced by rounding. Use training rows only.
    for i in range(OUTPUTS):
        j = SPLIT + 9 * i
        error = 0.0
        for x, y in samples:
            h = [max(0.0, sum(weights[p + k] * x[k] for k in range(7)) / SCALE)
                 for p in range(0, SPLIT, 7)] + [1.0]
            error += y[i] * SCALE - sum(weights[j + k] * h[k] for k in range(9))
        weights[j + 8] = min(127, max(-127, weights[j + 8] + round(error / len(samples))))
    body = HEADER + struct.pack(f"{COUNT}b", *weights)
    return body + sha256(body).digest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--out", type=Path, required=True, help="unused .bytes file")
    args = parser.parse_args()
    try:
        if args.out.exists():
            parser.error("choose an unused output")
        rows = read(args.csv)
        model = fit(rows)
        with args.out.open("xb") as dest:
            dest.write(model)
        print(f"{len(rows)} demonstrations, {len(model)} bytes, SHA256 {sha256(model).hexdigest()}")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
