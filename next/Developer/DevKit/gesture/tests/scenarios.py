"""Build a boundary and playback trace independently of either engine implementation."""
from hashlib import sha256
import struct

import evaluate as ev
import train

FEATURES = (0.8, 0.6, 0.1, 0.7, 0.8)
LIMIT = 2 ** 63 - 1


def profiles(model, custom):
    def signed(body):
        return body + sha256(body).digest()

    return {
        "embedded": model, "custom": custom, "empty": b"", "short": model[:-1], "long": model + b"\0",
        "version": signed(b"GCG2" + model[4:-32]), "width": signed(model[:5] + b"\x07" + model[6:-32]),
        "damaged": model[:8] + bytes([model[8] ^ 1]) + model[9:],
        "illegal": signed(model[:8] + b"\x80" + model[9:-32]),
        "high": signed(model[:8] + b"\x7f" * 101), "low": signed(model[:8] + b"\x81" * 101)
    }


def create(models, heldout):
    cases, expected = [], bytearray()

    def record(action, value, active, ready=True):
        cases.append(",".join(map(str, action)))
        expected.extend(struct.pack("<f??", value, active, ready))

    def sample(t, value, active, rev=1):
        record(("sample", rev, t), value, active)

    def start(seq, t, values=FEATURES, n=1, revision=1):
        return ("start", revision, seq, t, *values, n)

    def pulse(seq=1, i=0, values=FEATURES, model="embedded", seed=0):
        x = tuple(train.quantize(z) for z in values) + (ev.accent(seed, seq, i),)
        return ev.predict(models[model], x)

    # Every held-out curve goes through the public player API, including its accent generator.
    record(("new", 1, 17, "default"), 1, False)
    for i, (x, _) in enumerate(heldout):
        shape = ev.predict(models["embedded"], x)
        t0 = i * 1500
        record(start(i + 1, t0, [round(v / 255, 7) for v in x[:5]]), 1, True)
        for t in ev.TICKS:
            sample(t0 + t, ev.curve(shape, t), t < sum(shape[1:4]))

    # Snapshot custom weights, walk every millisecond and include extreme signed byte values.
    for name in ("embedded", "custom", "high", "low"):
        record(("new", 1, 0, name), 1, False)
        record(start(1, 0), 1, True)
        shape = pulse(model=name)
        for t in range(1401):
            sample(t, ev.curve(shape, t), t < sum(shape[1:4]))
    for name in ("empty", "short", "long", "version", "width", "damaged", "illegal", "default"):
        rev = -1 if name == "default" else 1
        record(("new", rev, 0, name), 0, False, False)
        record(start(1, 0, revision=rev), 0, False, False)
        record(("sample", rev, 70), 0, False, False)
        record(("reset", 2), 0, False, False)

    # A rejection never consumes a sequence, jumps the clock or starts a pose.
    record(("new", 1, 0, "default"), 1, False)
    for action in (start(0, 0), start(-1, 0), start(1, -1), start(1, 60, n=0), start(1, 60, n=4),
                   start(1, 60, revision=2), ("release", 1, 60, 90), ("reset", 1)):
        record(action, 0, False)
    for index in range(5):
        for bad in ("nan", "inf", -0.01, 1.01):
            values = list(FEATURES)
            values[index] = bad
            record(start(1, 60, values), 0, False)
    record(start(1, 0, n=3), 1, True)
    sample(0, 0, True)
    first = ev.curve(pulse(), 80)
    sample(80, first, True)
    sample(80, first, True)
    sample(79, 0, True)
    for action in (start(1, 80), start(2, 79), ("release", 2, 80, 90), ("release", 1, 70, 90),
                   ("release", 1, 80, 0), ("release", 1, 80, 561), ("reset", 0)):
        record(action, 0, True)
    # Start while moving and release while moving. Neither transition can pop.
    record(start(2, 80, n=3), 1, True)
    sample(80, first, True)
    cut = ev.curve(pulse(seq=2), 38, first)
    sample(118, cut, True)
    record(("release", 1, 118, 90), 1, True)
    sample(118, cut, True)
    record(("release", 1, 163, 400), 1, True)
    sample(163, cut * 0.5, True)
    sample(208, 0, False)
    sample(250, 0, False)
    record(start(3, 250), 1, True)
    record(("release", 1, 250, 1), 1, False)
    record(start(4, 250), 1, True)
    sample(280, ev.curve(pulse(seq=4), 30), True)
    record(("stop",), 0, False)
    record(("stop",), 0, False)
    sample(280, 0, False)
    record(start(4, 300), 0, False)
    record(start(5, 300), 1, True)
    sample(330, 0, False, rev=2)
    sample(340, 0, False)
    record(start(6, 340), 1, True)
    record(("reset", 2), 1, False)
    record(start(7, 340), 0, False)
    record(start(1, 339, revision=2), 0, False)
    record(start(1, 340, revision=2), 1, True)
    sample(420, first, True, rev=2)
    sample(16000, 0, False, rev=2)

    # Dense and sparse sampling must agree through two pulse boundaries near Int64.MaxValue.
    seq, seed = 2147483647, -2147483648
    shapes = [pulse(seq, i, seed=seed) for i in range(3)]
    if len(set(shapes)) != 3:
        raise ValueError("variation lost")
    for step in (1, 631):
        record(("new", 1, seed, "default"), 1, False)
        record(start(seq, LIMIT - 4200, n=3), 1, True)
        for t in sorted({*range(0, 4201, step), 4200}):
            elapsed = t
            for shape in shapes:
                length = sum(shape[1:4])
                if elapsed < length:
                    sample(LIMIT - 4200 + t, ev.curve(shape, elapsed), True)
                    break
                elapsed -= length
            else:
                sample(LIMIT - 4200 + t, 0, False)
    return cases, bytes(expected)
