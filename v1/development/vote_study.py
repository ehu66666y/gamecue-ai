"""A deliberately context-free, forced-choice baseline on open development data.

Measure what agreement between three embedding models buys *by itself*.
No target prediction, cancellation detector, game callback or permissions.
"""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "relay"))
from voice_cases import freeze
from relay_cases import require

PANEL = {
    "bge-zh": "faf21cebcff4e4df96edcc79780f63ee31aaea76252317801642f4f23e7823c3",
    "bge-en": "b6a17ea36a2961f946861c805c5e94e2726ca3eb943868d79ee3f9cb75eef14a",
    "nomic": "ea7ff2c98912f3d021b6b76ae7a0f6df055f4fb36d09c5ccc10b165da62265e2",
}
FIXTURE = "b2a5e8e68beabaf1db27b5199e61f949683be2aed588970aed08c86067997eca"
FORMAT = "gamecue.effect-vote.v1"


def encode(value):
    return (json.dumps(value, allow_nan=False, ensure_ascii=False, sort_keys=True,
                       separators=(",", ":")) + "\n").encode("utf8")


def strip_names(text, room, language):
    nouns = sorted({n.lower() for item in room["items"] for n in (item["label"], *item["names"])},
                   key=lambda term: (-len(term), term))
    expr = "|".join(r"(?<![a-z])" + re.escape(t) + r"(?![a-z])" if t.isascii() else re.escape(t)
                    for t in nouns)
    view = re.sub(expr, "it" if language == "en" else "它", text.lower())
    return view.replace("the it", "it").replace("that it", "it").strip()


def tasks():
    spec, pin = freeze()
    require(pin == FIXTURE, "Unexpected development fixture")
    rooms = {obj["id"]: obj for obj in spec["worlds"]}
    inputs, answers = [], []
    for row in spec["rows"]:
        sid, lang, text = row["inputs"][:3]
        room = rooms[sid]
        options = {verb: sorted(t for t in variants if t.isascii() == (lang == "en"))
                   for verb, variants in sorted(room["verbs"].items())}
        require(len(options) == 4 and min(map(len, options.values())) >= 3, "Insufficient bank")
        inputs.append((row["ref"], options, (text, strip_names(text, room, lang))))
        answers.append(row["truth"][:2])
    return inputs, answers


def score_model(inputs, vectors):
    for ref, choices, views in inputs:
        def affinity(terms, text):
            scores = [math.fsum(a*b for a, b in zip(vectors[text], vectors[t], strict=True)) for t in terms]
            return math.fsum(sorted(scores, reverse=True)[:3]) / 3
        yield [round(math.fsum(affinity(terms, q) for q in views) / len(views), 9)
               for terms in choices.values()]


def capture(args, inputs):
    # The host and tools come from the ledger-checked developer kit. Import
    # executable modules from a private build, never from a model directory.
    import tempfile
    sys.path.insert(0, str(HERE.parent))
    import build
    files = build.assemble(args.binary.resolve(strict=True))
    samples = sorted({t for _, options, _ in inputs for names in options.values() for t in names} |
                     {text for _, _, pair in inputs for text in pair})
    work = args.cache.resolve()
    work.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        dev = Path(folder) / "Developer"
        build.write(files, dev)
        build.verify(files, dev)
        sys.path.insert(0, str(dev / "performance/delivery"))
        import build_table as delivery
        models, stamp = delivery.active_sources(args.state.resolve(strict=True))
        require(set(PANEL.values()) == set(models), "Use the three fixed development encoders, never the transfer model")
        host = delivery.host.Host(args.engine, args.runtime, work)
        scores, shapes = {}, {}
        with delivery.cache.transaction(work) as database:
            for name, pin in PANEL.items():
                source, prefix = models[pin]
                require(not prefix and delivery.host.inspect_model(source) == pin, "Changed vector space")
                bank = delivery.cache.Vectors(database, host, source, pin, {"prefix": ""}, 4)
                vectors = {}
                for start in range(0, len(samples), 128):
                    vectors.update(bank.fetch(samples[start:start+128]))
                scores[name] = list(score_model(inputs, vectors))
                shapes[name] = bank.shape["dimension"]
                print(name, shapes[name], "dimensions", bank.encoded, "encoded", bank.hits, "reused")
        require(delivery.active_sources(args.state.resolve(strict=True)) == (models, stamp), "Model swap in flight")
    header = dict(format=FORMAT, fixture=FIXTURE, panel=PANEL, vectors=len(samples), dimensions=shapes,
                  sampleSHA256=sha256(encode(samples)).hexdigest(), threads=4, prefix="")
    return [header, *[[ref, list(options), *[scores[name][index] for name in PANEL]]
                      for index, (ref, options, _) in enumerate(inputs)]]


def summarize(data, inputs, answers):
    header = data[0]
    samples = sorted({t for _, options, _ in inputs for names in options.values() for t in names} |
                     {text for _, _, pair in inputs for text in pair})
    require(len(data) == len(inputs) + 1 and header == dict(
        format=FORMAT, fixture=FIXTURE, panel=PANEL, vectors=len(samples),
        dimensions={"bge-zh": 512, "bge-en": 384, "nomic": 768}, threads=4, prefix="",
        sampleSHA256=sha256(encode(samples)).hexdigest()), "Changed vote study header")
    metrics = {k: Counter() for k in (*PANEL, "mean", "majority", "unanimous", "unanimous_gap_0.08")}
    errors = []
    for (ref, options, _), row, (want, key) in zip(inputs, data[1:], answers, strict=True):
        name, labels, *group = row
        require(name == ref and labels == list(options) and len(group) == 3 and
                all(len(a) == 4 and all(type(t) in (float, int) and abs(t) <= 1.000001 for t in a)
                    for a in group), "Unexpected results in " + ref)

        def choose(scores):
            top = max(scores)
            return labels[scores.index(top)] if scores.count(top) == 1 else None

        choices = {k: choose(s) for k, s in zip(PANEL, group, strict=True)}
        mean = [math.fsum(column) / 3 for column in zip(*group, strict=True)]
        votes = list(choices.values())
        winner, count = Counter(votes).most_common(1)[0]
        choices["mean"] = choose(mean)
        choices["majority"] = winner if count >= 2 else None
        choices["unanimous"] = winner if count == 3 else None
        gap = sorted(mean)[-1] - sorted(mean)[-2]
        choices["unanimous_gap_0.08"] = choices["unanimous"] if gap >= 0.08 else None
        for policy, vote in choices.items():
            if not vote:
                metrics[policy]["abstentions"] += 1
                continue
            outcome = ("on_" + want if want != "preview" else "right_verb" if key == vote else "wrong_verb")
            metrics[policy][outcome] += 1
            if policy == "unanimous" and outcome != "right_verb":
                errors.append([ref, want, key, vote])
    return {"counts": metrics, "agreementErrors": errors, "denominators": Counter(t[0] for t in answers),
            "scoresSHA256": sha256(b"".join(map(encode, data))).hexdigest()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("capture", "verify"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--pin")
    for name in ("binary", "engine", "runtime", "state", "cache"):
        parser.add_argument("--" + name, type=Path)
    args = parser.parse_args()
    inputs, answers = tasks()
    source = args.out / "votes.jsonl"
    report = args.out / "report.json"
    if args.mode == "capture":
        if args.out.exists() or not all((args.binary, args.engine, args.runtime, args.state, args.cache)):
            parser.error("Capture needs binary, engine, runtime, state, cache and a new output path")
        data = capture(args, inputs)
        summary = summarize(data, inputs, answers)
        args.out.mkdir(parents=True, exist_ok=False)
        source.write_bytes(b"".join(map(encode, data)))
        report.write_bytes(encode(summary))
    else:
        raw = source.read_bytes()
        require(sha256(raw).hexdigest() == args.pin, "Unrecognized vote study")
        data = [json.loads(line) for line in raw.splitlines()]
        summary = summarize(data, inputs, answers)
        require(summary["scoresSHA256"] == args.pin and report.read_bytes() == encode(summary),
                "Changed scores, summary or answer key")
    print(summary["scoresSHA256"], dict(summary["counts"]["unanimous"]))


if __name__ == "__main__":
    main()
