"""Reference inference and synthetic evaluation. The fit never receives the held-out rows."""
from hashlib import sha256
from statistics import mean, median
import struct

import train
import synthetic

TICKS = [*range(0, 1401, 16), 1400]
EXPECTED_MODEL = "86fe7338cf05efbdd0ca47cf53916d38abeeda549d59eef3fe678ba72267fd01"


def accent(seed, sequence, pulse=0):
    phase = (32768 + seed * 27719 + (sequence - 1) * 40503 + pulse * 16001) % 65536
    return round(phase / 257)


def predict(model, x):
    """Decode the int8 network directly as two integer matrix products."""
    first = list(struct.iter_unpack("<7b", model[8:64]))
    second = list(struct.iter_unpack("<9b", model[64:109]))

    def dot(a, b):
        return sum(u * v for u, v in zip(a, b, strict=True))

    plus_bias = [2 * u - 255 for u in x] + [255]
    mid = [max(0, dot(row, plus_bias)) for row in first] + [255 * 64]
    scale = 255 * 64 ** 2
    y = [min(scale, max(0, dot(row, mid))) for row in second]
    q = [(v * span + scale // 2) // scale for v, span in zip(y, (950, 320, 480, 500, 1000))]
    return (q[0] + 50) / 1000, q[1] + 40, q[2], q[3] + 60, q[4] / 1000


def curve(shape, age, initial=0.0):
    peak, a, h, r, lean = shape
    if age >= a + h + r:
        return 0.0
    if age < a:
        t = age / a
    elif age < a + h:
        return peak
    else:
        t = (a + h + r - age) / r
        initial = 0
    u = t + (lean * 1.6 - 0.8) * t * (1 - t)
    return initial + (peak - initial) * (u * u * (3 - 2 * u))


def benchmark(model, training, heldout):
    # One fixed curve for every context, optimized for absolute error on the training frames.
    template = [median(curve(y, t) for _, y in training) for t in TICKS]
    errors, constant, heads = [], [], [[] for _ in range(5)]
    for x, y in heldout:
        est = predict(model, x)
        for tick, baseline in zip(TICKS, template):
            target = curve(y, tick)
            errors.append(abs(target - curve(est, tick)))
            constant.append(abs(target - baseline))
        for group, actual, fitted in zip(heads, y, est):
            group.append(abs(actual - fitted))
    if not mean(errors) < mean(constant) * 0.5:
        raise ValueError("the included model failed to halve held-out frame error")
    return {
        "training": len(training), "heldout": len(heldout), "frames": len(errors),
        "mae": round(mean(errors), 8), "fixed_curve_mae": round(mean(constant), 8),
        "reduction_percent": round(100 * (1 - mean(errors) / mean(constant)), 2),
        "output_mae": {k: round(mean(group), 6) for k, group in zip(train.TARGETS, heads)}
    }


def prepare(data):
    for split in ("train", "heldout"):
        if synthetic.make(split) != (data / (split + ".csv")).read_text("utf8"):
            raise ValueError(f"{split} fixture drift")
    training = train.read(data / "train.csv")
    model = train.fit(training)
    if sha256(model).hexdigest() != EXPECTED_MODEL:
        raise ValueError("the model no longer matches the disclosed training run")
    custom_rows = train.read(data / "keyframes.csv")
    if len(custom_rows) != 8 or custom_rows[0][1][:4] != (0.11, 220, 80, 300):
        raise ValueError("keyframe extraction mismatch")
    custom = train.fit(custom_rows)
    heldout = train.read(data / "heldout.csv")
    if set(x for x, _ in training).intersection(x for x, _ in heldout):
        raise ValueError("reused context in evaluation")
    for i, (x, _) in enumerate(heldout):
        if x[5] != accent(17, i + 1):
            raise ValueError("unreachable evaluation context")
    return model, custom, heldout, benchmark(model, training, heldout)


def reject_bad_inputs(data, scratch):
    summaries = (data / "train.csv").read_text("utf8")
    frames = (data / "keyframes.csv").read_text("utf8")
    lines = summaries.splitlines()
    invalid = [
        "wrong\n" + summaries, summaries + lines[0], "\n".join(lines[:8]),
        "\n".join([lines[0]] + [lines[1]] * 8),
        "\n".join(lines + [lines[1]] * 321), "x" * (2 ** 20 + 1),
        summaries.replace("0.56983", "NaN", 1), summaries.replace("0.56983", "Inf", 1),
        summaries.replace("0.56983", "-0.1", 1), summaries.replace("0.56983", "1.2", 1),
        summaries.replace(",121,", ",121.5,", 1), summaries.replace(",121,", ",39,", 1),
        frames.replace(",110,0.04", ",0,0.04", 1),
        frames.replace(",110,0.04", ",110,0.15", 1).replace(",300,0.11", ",300,0.14", 1),
        frames.replace(",110,0.04", ",110,0.09", 1).replace(",300,0.11", ",300,0.05", 1)
              .replace(",450,0.04", ",450,0.09", 1),
        frames.replace(",0,0\n", ",0,0.1\n", 1), frames.replace("quiet01,0.1", "quiet01,0.3", 1)
    ]
    path = scratch / "malformed.csv"
    for i, payload in enumerate(invalid):
        if payload in (frames, summaries):
            raise ValueError("malformed fixture failed to change its input")
        path.write_text(payload, "utf8")
        try:
            train.read(path)
        except ValueError:
            continue
        raise ValueError(f"accepted malformed demonstration {i}")
    return len(invalid)
