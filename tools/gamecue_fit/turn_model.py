"""Fit a five-way speech-act classifier for the Godot turn model. Standard library only."""
import argparse
from collections import Counter
import csv
import json
import math
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "examples/turns/intent.csv"
PROFILE = ROOT / "godot/data/turn_model.json"
LABELS = ("request", "history", "cancel", "clarify", "aside")
MAX_FEATURES = 1280
MAX_PROFILE = 98304
TOKEN = re.compile(r"[A-Za-z0-9]+|[\u3400-\u4dbf\u4e00-\u9fff]|[?!]")


def tokens(text):
    if (not isinstance(text, str) or len(text) > 256 or len(text.encode("utf-16-le")) > 512
            or any(c in text for c in ("<", ">", "```"))
            or re.search(r"[\x00-\x1f\x7f-\x9f\u2028-\u202e\u2066-\u2069]", text)):
        return ()
    text = text.replace("？", "?").replace("！", "!")
    words = tuple(t.lower() for t in TOKEN.findall(text))
    return words if any(w not in ("?", "!") for w in words) else ()


def features(words):
    if not words:
        return ()
    result = set(words)
    result.add("^ " + words[0])
    result.add(words[-1] + " $")
    result.update(a + " " + b for a, b in zip(words, words[1:]))
    return tuple(sorted(key for key in result if len(key) <= 48))


def read_rows(path):
    """Keep each scene in one split. Reject repeats even across punctuation and case."""
    if path.stat().st_size > 4 * 1024 * 1024:
        raise ValueError("CSV exceeds 4 MiB.")
    parts = {"train": [], "validation": []}
    scenes, seen = {}, set()
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.reader(file, strict=True)
        if next(reader, None) != ["split", "scene", "language", "label", "text"]:
            raise ValueError("Expected split,scene,language,label,text.")
        for row in reader:
            if len(row) != 5 or len(seen) >= 10000:
                raise ValueError(f"Row {reader.line_num}: expected five fields and at most 10000 rows.")
            split, scene, lang, label, text = row
            words = tokens(text)
            key = tuple(w for w in words if w not in ("?", "!"))
            if (split not in parts or not re.fullmatch("[a-z0-9_-]{1,48}", scene)
                    or lang not in ("zh", "en") or label not in LABELS or not key):
                raise ValueError(f"Row {reader.line_num}: invalid split, scene, language, label or text.")
            if scenes.setdefault(scene, split) != split:
                raise ValueError(f"Row {reader.line_num}: scene crosses splits.")
            if key in seen:
                raise ValueError(f"Row {reader.line_num}: duplicate utterance.")
            seen.add(key)
            parts[split].append((lang, label, text))
    for split, rows in parts.items():
        if {label for _, label, _ in rows} != set(LABELS):
            raise ValueError(f"{split} needs all five labels.")
    return parts


def softmax(logits):
    peak = max(logits)
    scores = [math.exp(x - peak) for x in logits]
    total = sum(scores)
    return [x / total for x in scores]


def fit(training):
    """Select vocabulary, fit normalized binary features and quantize on training rows only."""
    samples = [(LABELS.index(label), features(tokens(text))) for _, label, text in sorted(training)]
    freq = Counter(key for _, keys in samples for key in keys)
    vocab = sorted((k for k in freq if freq[k] >= 2), key=lambda k: (-freq[k], k))[:MAX_FEATURES]
    lookup = {k: i for i, k in enumerate(vocab)}
    rows = []
    for label, keys in samples:
        ids = [lookup[k] for k in keys if k in lookup]
        if ids:
            rows.append((label, ids, 1 / math.sqrt(len(ids))))
    if len({y for y, _, _ in rows}) != len(LABELS):
        raise ValueError("Every class needs examples with recurring words or characters.")
    classes = range(len(LABELS))
    weights = [[0.0] * len(LABELS) for _ in vocab]
    # Fixed-order full-batch cross-entropy with L2 regularization. No random initialization.
    for epoch in range(100):
        step = 32.0 / math.sqrt(1 + epoch / 60.0)
        grad = [[0.0] * len(LABELS) for _ in vocab]
        for label, ids, norm in rows:
            error = softmax([sum(weights[i][j] for i in ids) * norm for j in classes])
            error[label] -= 1
            for i in ids:
                for j in classes:
                    grad[i][j] += error[j] * norm
        for w, g in zip(weights, grad):
            for j in classes:
                w[j] -= step * (g[j] / len(rows) + 0.00015 * w[j])
    scale = round(max(abs(v) for w in weights for v in w) / 127.0, 12)
    if scale <= 0:
        raise ValueError("No usable class separation.")
    quant = {key: [max(-127, min(127, round(x / scale))) for x in w]
             for key, w in zip(vocab, weights)}
    return {"version": 1, "labels": list(LABELS), "scale": scale, "weights": quant}


def predict(profile, text):
    if not profile:
        return {}
    table = profile["weights"]
    rows = [table[k] for k in features(tokens(text)) if k in table]
    if not rows:
        return {}
    factor = profile["scale"] / math.sqrt(len(rows))
    scores = softmax([sum(column) * factor for column in zip(*rows)])
    top, second = sorted(range(len(LABELS)), key=scores.__getitem__, reverse=True)[:2]
    return {"label": LABELS[top], "score": scores[top], "margin": scores[top] - scores[second]}


def evaluate(profile, rows):
    # Rows are expected classes, columns are predictions followed by abstentions.
    matrix = [[0] * (len(LABELS) + 1) for _ in LABELS]
    languages = {}
    for lang, expected, text in rows:
        answer = predict(profile, text).get("label")
        matrix[LABELS.index(expected)][LABELS.index(answer) if answer else -1] += 1
        group = languages.setdefault(lang, {"correct": 0, "total": 0})
        group["total"] += 1
        group["correct"] += int(answer == expected)
    correct = sum(matrix[i][i] for i in range(len(LABELS)))
    return {"correct": correct, "total": len(rows), "false_requests": sum(r[0] for r in matrix[1:]),
            "abstained": sum(r[-1] for r in matrix), "languages": languages, "confusion": matrix}


def serialize(profile):
    data = (json.dumps(profile, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                       allow_nan=False) + "\n").encode("utf-8")
    if len(data) > MAX_PROFILE:
        raise ValueError("Profile exceeds the Godot size limit.")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=DATA)
    parser.add_argument("--out", type=Path, default=PROFILE)
    parser.add_argument("--check", action="store_true", help="Compare without writing any files.")
    args = parser.parse_args()
    try:
        parts = read_rows(args.csv)
        model = fit(parts["train"])
        payload = serialize(model)
        if args.check:
            if args.out.read_bytes() != payload:
                raise ValueError("Profile differs from the deterministic export.")
        else:
            with args.out.open("xb") as out:
                out.write(payload)
        print(json.dumps({"ok": True, "bytes": len(payload), "features": len(model["weights"]),
                          "labels": LABELS, **{s: evaluate(model, r) for s, r in parts.items()}}))
    except (OSError, ValueError, csv.Error) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
