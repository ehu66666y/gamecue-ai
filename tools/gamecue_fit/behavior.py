"""Fit and evaluate the four independent Godot behavior heads using only the standard library."""
import argparse
import csv
import json
import math
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
EXAMPLES = ROOT / "examples/behavior"
PROFILE = ROOT / "godot/data/behavior.json"
CUES = ("need", "look_back", "pause", "retry")
AXES = ("intensity", "urgency", "spatialDelta")
CENTERS = (0.5, 0.5, 0.0)
# The four interaction terms depend on the order of the first four groups.
WORDS = [
    ["稍微", "一点儿", "一点点", "slightly", "a little", "a bit"],
    ["再多", "很多", "much", "a lot", "very"],
    ["近", "靠拢", "closer", "nearer", "toward me", "towards me"],
    ["远", "退后", "后退", "further", "farther", "step back", "back away"],
    ["轻一点", "轻轻", "轻点", "gentle", "gently", "softly"],
    ["用力", "使劲", "大力", "harder", "firmly", "forcefully"],
    ["赶紧", "快点", "快些", "快一点", "快快", "hurry", "quickly", "faster"],
    ["现在", "马上", "立刻", "立即", "now", "immediately", "right away"],
    ["慢慢", "慢点", "慢一点", "慢些", "不着急", "slowly", "slower", "take your time", "no rush"],
    ["小心", "谨慎", "careful", "carefully"],
    ["!", "！"],
]


def wording(text):
    english = " " + " ".join(re.findall("[a-z0-9]+", text.lower())) + " "
    out = [int(any((" " + w + " " in english) if w.isascii() and w[0].isalpha()
                   else w in text for w in group)) for group in WORDS]
    out += [out[i] * out[j] for i in (0, 1) for j in (2, 3)]
    return out


def behavior(stream):
    pairs = [entry.split(":") for entry in stream.split("|")]
    if not 2 <= len(pairs) <= 32 or any(len(p) != 2 or not re.fullmatch("[0-9]{1,4}", p[0])
                                       or p[1] not in CUES for p in pairs):
        raise ValueError("Expected 2–32 time:cue pairs.")
    times = [int(p[0]) for p in pairs]
    if times[0] != 0 or times != sorted(times) or times[-1] > 3000:
        raise ValueError("Events must start at zero and be ordered within three seconds.")
    ids = [CUES.index(p[1]) for p in pairs]
    # Presence, adjacent transitions, terminal cue, elapsed span and rapid bursts.
    features = [0] * 24
    for i, cue in enumerate(ids):
        features[cue] = 1
        if i:
            features[4 + 4 * ids[i-1] + cue] = 1
    features[20 + ids[-1]] = 1
    return features + [times[-1] / 3000, int(times[-1] < 150)]


def read_rows(path, events):
    fields = ["split", "events", "wantHelp"] if events else ["split", "text", *AXES]
    groups = {"train": [], "validation": []}
    seen = set()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        csv_rows = csv.reader(stream, strict=True)
        if next(csv_rows, None) != fields:
            raise ValueError(f"Expected columns {fields}")
        for row in csv_rows:
            if len(row) != len(fields) or row[0] not in groups:
                raise ValueError(f"Invalid split or width on row {csv_rows.line_num}")
            split, source, *labels = row
            key = " ".join(source.lower().split())
            # Godot Rules.plain counts UTF-16 units, including both units of non-BMP characters.
            if (not key or len(source.encode("utf-16-le")) // 2 > (512 if events else 160)
                    or not source.isprintable() or any(token in source for token in ("<", ">", "```"))):
                raise ValueError(f"Invalid input on row {csv_rows.line_num}")
            if events:
                x = behavior(source)
                key = "|".join(f"{int(ms)}:{cue}" for ms, cue in (p.split(":") for p in source.split("|")))
            else:
                x = wording(source)
            if key in seen:
                raise ValueError(f"Duplicate input or split leakage on row {csv_rows.line_num}")
            seen.add(key)
            y = [float(value) for value in labels]
            if any(not (-1 if i == 2 else 0) <= v <= 1 for i, v in enumerate(y)) or (events and y[0] not in (0, 1)):
                raise ValueError(f"Invalid label on row {csv_rows.line_num}")
            groups[split].append((x, y))
    if not all(groups.values()) or (events and any({y[0] for _, y in rows} != {0, 1} for rows in groups.values())):
        raise ValueError("Provide both splits and both classes for each event split.")
    return groups


def dot(x, w):
    return sum(a*b for a, b in zip(x, w, strict=True))


def fit(rows, axis, binary):
    # Full-batch logistic loss for invitations, regularized least squares for each axis.
    w = [0.0] * len(rows[0][0])
    bias = 0.0 if binary else CENTERS[axis]
    # Imported CSVs can activate every feature in every row. Bound the Hessian
    # by its feature trace, including the learned intercept for logistic loss.
    penalty = 0.003
    trace = sum(dot(x, x) for x, _ in rows) / len(rows)
    curvature = (0.25 * (trace + 1) if binary else trace) + penalty
    step = min(0.55, 1.8 / curvature)
    for _ in range(450):
        grad = [0.0] * len(w)
        intercept = 0.0
        for x, y in rows:
            score = dot(x, w) + bias
            error = (1 / (1 + math.exp(-max(-40, min(40, score)))) if binary else score) - y[axis]
            intercept += error
            for j, value in enumerate(x):
                grad[j] += error * value
        for j in range(len(w)):
            w[j] -= step * (grad[j] / len(rows) + penalty * w[j])
        if binary:
            bias -= step * intercept / len(rows)
    scale = max(1e-8, max(map(abs, w)) / 127)
    return {"weights": [round(v / scale) for v in w], "scale": round(scale, 10), "bias": round(bias, 8)}


def score(head, features):
    return head["bias"] + head["scale"] * dot(head["weights"], features)


def modulate(profile, features):
    return [max(-1 if i == 2 else 0, min(1, score(profile["axes"][axis], features)))
            for i, axis in enumerate(AXES)]


def train(events, phrases):
    # No validation row reaches fitting. Recompute metrics using exported int8 coefficients.
    profile = {"version": 1, "lexicon": WORDS, "help": fit(events["train"], 0, True),
               "axes": {axis: fit(phrases["train"], i, False) for i, axis in enumerate(AXES)}}
    report = {}
    for split in ("train", "validation"):
        tp = fp = tn = fn = 0
        for x, y in events[split]:
            answer = score(profile["help"], x) >= 0.5  # fixed logit threshold
            tp += int(answer and y[0] == 1)
            fp += int(answer and y[0] == 0)
            tn += int(not answer and y[0] == 0)
            fn += int(not answer and y[0] == 1)
        mistakes = [[abs(a-b) for a, b in zip(modulate(profile, x), y, strict=True)] for x, y in phrases[split]]
        report[split] = {"events": len(events[split]), "tp": tp, "fp": fp, "tn": tn, "fn": fn,
                         "phrases": len(mistakes), "mae": {k: round(sum(row[i] for row in mistakes)/len(mistakes), 6)
                                                           for i, k in enumerate(AXES)}}
    return profile, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--events", type=Path, default=EXAMPLES / "events.csv")
    parser.add_argument("--phrases", type=Path, default=EXAMPLES / "phrases.csv")
    parser.add_argument("--out", type=Path, default=PROFILE)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    try:
        profile, report = train(read_rows(args.events, True), read_rows(args.phrases, False))
        payload = (json.dumps(profile, ensure_ascii=False, allow_nan=False, indent=2) + "\n").encode()
        if args.check:
            if args.out.read_text(encoding="utf-8") != payload.decode():
                raise ValueError("Profile differs from the exported fit.")
        else:
            with args.out.open("xb") as stream:
                stream.write(payload)
        print(json.dumps({"ok": True, **report}))
    except (ValueError, OSError, csv.Error) as error:
        print(json.dumps({"ok": False, "error": str(error)}))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
