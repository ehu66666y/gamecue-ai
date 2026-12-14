"""Distil authored local dialogue into a small bilingual scene controller.

This module never reads benchmark questions. Run --build to compile new
training material or --check to reproduce the shipped tables offline.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import re

if __package__:
    from .scene_words import TOKEN, tokens, vocabulary
    from .scene_checks import GUARDS, guard
    from .scene_policy import resolve
    from .scene_focus import focus
    from .scene_phrases import compose
else:
    from scene_words import TOKEN, tokens, vocabulary
    from scene_checks import GUARDS, guard
    from scene_policy import resolve
    from scene_focus import focus
    from scene_phrases import compose

ROOT = Path(__file__).resolve().parents[2]
DIRECTORY = Path(__file__).with_name("data") / "scene"
GD = ROOT / "godot/addons/gamecue_ai/scene_data.gd"
CS = ROOT / "packages/com.lsm.gameai/Runtime/SceneData.cs"

# The projection never learns the ID of an object or an engine callback.
LABELS = ("cancel", "none", "clarify", "unknown", "breakfast", "forecast", "joke", "hello",
          "named", "relative", "exit", "wood")
NAMED = ("red", "blue", "left", "right")
RELATIVE = ("actor_near", "player_near", "actor_far", "player_far")
ROLE = {label: "named" if label in NAMED else "relative" if label in RELATIVE else label
        for label in LABELS[:8] + NAMED + RELATIVE + LABELS[-2:]}
AUX = ("owner", "remote", "invert")
QUANTUM = 48
WORDS = vocabulary()
MAX_LENGTH = max(len(phrase.split(" ")) for phrase in WORDS)
TRIE = {}
for phrase, concept in WORDS.items():
    node = TRIE
    for token in phrase.split(" "):
        node = node.setdefault(token, {})
    node[""] = concept


def read_examples(directory=DIRECTORY):
    unique, records = set(), []
    for language in ("zh", "en"):
        for i, row in enumerate((directory / (language + ".tsv")).read_text(encoding="utf8").splitlines(), 1):
            label, text = row.split("\t")
            fingerprint = "".join(x for x in text.casefold() if x.isalnum())
            if (not text or text != text.strip() or len(text.encode("utf-16-le")) > 512 or label not in ROLE
                    or any(c in text for c in "<>\t") or not fingerprint or fingerprint in unique):
                raise ValueError(f"{language} training example {i} is invalid or repeated.")
            unique.add(fingerprint)
            records.append((language, text, label))
    return records


def scan(parts):
    tags = []
    i = 0
    while i < len(parts):
        node = TRIE
        end, tag = i + 1, ""
        for j in range(i, min(len(parts), i + MAX_LENGTH)):
            node = node.get(parts[j])
            if node is None:
                break
            if "" in node:
                end, tag = j + 1, node[""]
        if tag and tag != "filler":
            tags.extend(tag.split())
        i = end
    return tags


def features(parts, tags):
    keys = set()
    last = "^"
    for w in parts:
        keys.add(w)
        keys.add(last + " " + w)
        last = w
    keys.add(last + " $")
    last, prev = "^", "^"
    for tag in tags:
        t = "colour" if tag in ("blue", "red") else "side" if tag in ("left", "right") else tag
        keys.add("#" + t)
        keys.add("#" + last + " " + t)
        keys.add("~" + prev + " " + t)
        prev, last = last, t
    keys.add("#" + last + " $")
    return keys


def scale(key):
    if key.startswith("#"):
        return 3 if " " not in key else 2
    return 1


def _fit(records, classes):
    # Averaged multiclass margin updates. Fixed order per epoch, integral
    # inference, no BLAS or random model initialization.
    examples = []
    df = Counter()
    for _, text, label in records:
        parts = tokens(text)
        keys = features(parts, scan(parts))
        examples.append((keys, classes.index(label)))
        df.update(keys)
    terms = sorted(k for k, count in df.items() if count >= (2 if k.startswith("#") else 3))
    index = {k: i for i, k in enumerate(terms)}
    def vector(keys):
        return [(index[k], scale(k)) for k in sorted(keys) if k in index]
    data = [(vector(ks), y) for ks, y in examples]
    n, width = len(terms), len(classes)
    weights = [[0.0] * width for _ in range(n)]
    totals = [[0.0] * width for _ in range(n)]
    rng = random.Random(67213)
    epochs = 22
    for _ in range(epochs):
        rng.shuffle(data)
        for x, y in data:
            logits = [0.0] * width
            for j, value in x:
                w = weights[j]
                for i in range(width):
                    logits[i] += w[i] * value
            best = max((i for i in range(width) if i != y), key=logits.__getitem__)
            loss = 1 + logits[best] - logits[y]
            if loss > 0:
                tau = min(.08, loss / (1.0 + 2 * sum(v * v for _, v in x)))
                for j, value in x:
                    weights[j][y] += tau * value
                    weights[j][best] -= tau * value
        for acc, w in zip(totals, weights):
            for i, x in enumerate(w):
                acc[i] += x
    result = {}
    for term, scores in zip(terms, totals):
        row = [round(QUANTUM * scale(term) * v / epochs) for v in scores]
        if any(row):
            if max(map(abs, row)) > 127:
                raise ValueError("Reduce quantization scale")
            result[term] = row
    return result


def fit(records):
    primary = [(lang, text, ROLE[y]) for lang, text, y in records]
    distance = [(lang, text, y) for lang, text, y in records if y in RELATIVE]
    speaker = [(lang, text, y.startswith("player")) for lang, text, y in distance]
    far = [(lang, text, y.endswith("far")) for lang, text, y in distance]
    contrast = []
    for lang, text, y in records:
        if y not in NAMED:
            continue
        same_axis = NAMED[:2] if y in NAMED[:2] else NAMED[2:]
        mentioned = [t for t in scan(tokens(text)) if t in same_axis]
        if mentioned:
            contrast.append((lang, text, y != mentioned[-1]))
    binary = (False, True)
    matrices = [_fit(primary, LABELS)] + [_fit(part, binary) for part in (speaker, far, contrast)]
    heads = {}
    for k in sorted(set().union(*matrices)):
        row = matrices[0].get(k, [0] * len(LABELS)).copy()
        for extra in matrices[1:]:
            row.append(extra.get(k, [0, 0])[1])
        heads[k] = row
    return heads


def predict(text, weights):
    pieces = tokens(text)
    tags = scan(pieces)
    scores = [0] * (len(LABELS) + len(AUX))
    for feature in features(pieces, tags):
        row = weights.get(feature)
        if row:
            for i, value in enumerate(row):
                scores[i] += value
    order = sorted(range(len(LABELS)), key=scores.__getitem__, reverse=True)
    return tags, LABELS[order[0]], scores[order[0]] - scores[order[1]], dict(zip(LABELS + AUX, scores))


CHECKS = {key: re.compile(pattern) for key, pattern in GUARDS.items()}


def inspect_line(text, weights):
    """Reference for validated single lines. No live object resolution."""
    clean = " ".join(text.lower().replace("’", "'").replace("‘", "'").split())
    clean = (clean.replace("dont ", "don't ").replace("cant ", "can't ").replace("i'ma ", "i will ")
             .replace("plz", "please").replace("i ll ", "i'll "))
    tags, label, gap, scores = predict(clean, weights)
    first, last = {}, {}
    for index, tag in enumerate(tags, 1):
        last[tag] = index
        first.setdefault(tag, index)

    def hit(signal):
        return CHECKS[signal].search(clean) is not None

    features_at = (label, gap, lambda names: max(last.get(n, 0) for n in names.split()),
                   lambda names: min((first[n] for n in names.split() if n in first), default=0),
                   lambda names: max(scores[n] for n in names.split()))
    key = focus(resolve(*features_at), *features_at, hit)
    final = compose(guard(key, gap, hit), *features_at, hit)
    return label, gap, final


def compile_outputs():
    if __package__:
        from .scene_compile import compile_data
    else:
        from scene_compile import compile_data
    examples = read_examples()
    weights = fit(examples)
    print(f"{len(examples)} training rows, {len(WORDS)} terms, {len(weights)} features, "
          f"{len(weights) * (len(LABELS) + len(AUX))} int8 weights")
    return zip((GD, CS), compile_data(weights, TOKEN, LABELS, AUX, WORDS, QUANTUM, (t for _, t, _ in examples)), strict=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--build", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for path, text in compile_outputs():
        raw = text.encode("utf8")
        if args.build:
            path.write_bytes(raw)
        if raw != path.read_bytes():
            raise SystemExit(f"Stale generated file {path.relative_to(ROOT)}")
        print(path.relative_to(ROOT), len(raw), hashlib.sha256(raw).hexdigest())
