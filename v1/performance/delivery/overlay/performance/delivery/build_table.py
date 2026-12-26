"""Build a local, data-only vocal delivery hint table. No runtime encoder required."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import sys
import tempfile
import unicodedata

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "autofit"))
sys.path.insert(0, str(ROOT / "adaptation"))
import encoder_cache as cache
import encoder_host as host
import storage

MARKER = re.compile(r"[A-Za-z0-9_.-]{1,32}")
DIGEST = re.compile(r"[0-9a-f]{64}")


def require(ok, label):
    if not ok:
        raise ValueError(label)


def local(value):
    path = Path(value).absolute()
    for component in reversed((path, *path.parents)):
        host.plain_path(component)
    return path


def prose(value, *, prefix=False):
    require(isinstance(value, str) and (prefix or value.strip()) and len(value) <= (64 if prefix else 160)
            and not any(unicodedata.category(c) in ("Cf", "Cc", "Cs", "Zl", "Zp") for c in value),
            "invalid-description")
    return value


def read_profile(spec):
    require(isinstance(spec, dict) and spec.get("version") == 1 and type(spec["version"]) is int
            and set(spec) <= {"version", "tones", "anchors", "prefixes", "minimumMilli", "minimumVotes"},
            "invalid-profile")
    tones = spec.get("tones")
    require(isinstance(tones, dict) and 1 <= len(tones) <= 4096
            and all(MARKER.fullmatch(key) for key in tones), "invalid-markers")
    tones = {k: prose(v) for k, v in sorted(tones.items())}
    return tones, *options(spec)


def read_banks(anchors, default):
    if anchors is None:
        anchors = storage.read(HERE / default)
    require(isinstance(anchors, dict) and set(anchors) == {"expressive", "restrained"}, "invalid-banks")
    banks = []
    for key in ("expressive", "restrained"):
        rows = anchors[key]
        require(type(rows) is list and 1 <= len(rows) <= 128, "invalid-anchors")
        banks.append([prose(word) for word in rows])
    require(len(banks[0]) == len(banks[1]), "unequal-banks")
    all_words = banks[0]+banks[1]
    require(len({unicodedata.normalize("NFKC", s.strip()).casefold() for s in all_words}) == len(all_words),
            "duplicate-anchor")
    return banks


def options(spec):
    prefixes = spec.get("prefixes", {})
    require(isinstance(prefixes, dict) and len(prefixes) <= 16 and
            all(DIGEST.fullmatch(k) for k in prefixes), "invalid-prefix-map")
    for value in prefixes.values():
        prose(value, prefix=True)
    threshold = spec.get("minimumMilli", 0)
    votes = spec.get("minimumVotes", 0)
    require(type(threshold) is int and 0 <= threshold <= 2000 and type(votes) is int
            and 0 <= votes <= 16, "invalid-threshold")
    return read_banks(spec.get("anchors"), "anchors.json"), prefixes, threshold, votes


def active_sources(root: Path):
    """Derive paths from receipts, never load scripts or payloads from a model folder."""
    roles = storage.active(root)
    active = storage.read(root / "active.json")
    stamp = active["digest"]
    ready = active["ready"]
    require(stamp == storage.key(roles) and ready["configuration"] == stamp and re.fullmatch(r"Ready/[a-f0-9]{64}/files", ready["root"]),
            "invalid-ready-pointer")
    files = storage.under(root, ready["root"])
    receipt = storage.read(files.parent / "receipt.json")
    contents = receipt["contents"]
    require(receipt["checksum"] == ready["seal"] ==
            storage.key([receipt["spec"], contents, receipt["result"]]) and
            storage.key(receipt["spec"]) == files.parent.name and
            receipt["result"]["configuration"] == stamp, "invalid-ready-seal")
    overlay = storage.under(files, "overlay.json")
    require(host.digest(overlay) == contents["overlay.json"], "invalid-overlay")
    bundle = storage.read(overlay)
    entries = roles.get("encoder", [])
    require(bundle["format"] == "gamecue.overlay.1" and bundle["configuration"] == stamp
            and 1 <= len(entries) <= 16
            and len(bundle["encoders"]) == len(entries), "missing-active-encoder")
    models = {}
    for row, entry in zip(bundle["encoders"], entries, strict=True):
        pin = row["model"]
        require(DIGEST.fullmatch(pin) and pin not in models and pin == entry["source"],
                "invalid-encoder-identity")
        require(entry["target"] in ("godot", "python"), "invalid-encoder-target")
        target = "Godot" if entry["target"] == "godot" else "Python"
        folder = f"Candidates/{pin}/" if len(entries) > 1 else ""
        require(row["destination"] == folder+target and row["head"] == folder+"Encoder/head.json"
                and row["sha256"] == entry["artifactSeal"] == contents[row["head"]], "invalid-encoder-path")
        head = storage.under(files, row["head"])
        require(host.digest(head) == row["sha256"], "invalid-head")
        params = storage.read(head)["encoder"]
        require(params["sha256"] == pin, "wrong-encoder")
        name = row["destination"]+("/gamecue/intent.gguf" if target == "Godot" else "/encoder.gguf")
        require(contents.get(name) == pin, "encoder-file-not-in-delivery")
        models[pin] = (storage.under(files, name), prose(params["prefix"], prefix=True))
    return models, stamp


def dot(left, right):
    return math.fsum(a*b for a, b in zip(left, right, strict=True))


def margin(banks, values, query):
    spectra = [sorted((dot(values[query], values[word]) for word in group), reverse=True) for group in banks]
    gaps = [a-b for a, b in zip(*spectra, strict=True)]
    cuts = (1, min(8, len(gaps)), len(gaps))
    return round(1000 * math.fsum(math.fsum(gaps[:n])/n for n in cuts) / len(cuts), 6)


def vote(scores, minimum, votes):
    mean = round(math.fsum(scores)/len(scores), 6)
    if abs(mean) <= minimum:
        return "?"
    if sum((score > 0 if mean > 0 else score < 0) for score in scores) < votes:
        return "?"
    return "+" if mean > 0 else "-"


def render(choices):
    return ("GCVM1\n" + "".join(marker+"\t"+choices[marker]+"\n"
                                for marker in sorted(choices))).encode("ascii")


def context_profile(spec):
    """Read author prose by channel. Identical marker names may have different meanings."""
    require(type(spec) is dict and type(spec.get("version")) is int and spec.get("version") == 2,
            "invalid-profile")
    require(set(spec) <= {"version", "tones", "plots", "observations", "anchors", "situations",
                          "prefixes", "minimumMilli", "minimumVotes", "contextMilli", "strongToneMilli"},
            "invalid-context-profile")
    fields = {"t": "tones", "p": "plots", "o": "observations"}
    entries = {}
    for key, name in fields.items():
        if name not in spec:
            continue
        values = spec[name]
        require(type(values) is dict and values and len(values) <= 4096 and
                all(type(label) is str and MARKER.fullmatch(label) for label in values), "invalid-markers")
        entries.update({key + ":" + label: prose(text) for label, text in values.items()})
    require(1 <= len(entries) <= 4096, "invalid-context-size")
    tone, prefixes, minimum, votes = options({"minimumMilli": 5, **spec})
    require("situations" not in spec or type(spec["situations"]) is dict, "invalid-banks")
    situation = read_banks(spec.get("situations"), "situations.json")
    threshold, strong = spec.get("contextMilli", 30), spec.get("strongToneMilli", 50)
    require(all(type(v) is int and 1 <= v <= 2000 for v in (threshold, strong)), "invalid-salience")
    return entries, {"t": tone, "o": situation, "p": situation}, prefixes, minimum, votes, threshold, strong


def context_vote(tag, scores, minimum, votes, threshold, strong):
    if tag == "t":
        side = vote(scores, minimum, votes)
        if side != "?" and abs(math.fsum(scores) / len(scores)) >= strong:
            return side * 2
        return side
    # Context gets to steer a line only on unanimous, well separated evidence.
    # Votes for a sentence never depend on how often it occurs in this project.
    if min(scores) >= threshold:
        return "+"
    if max(scores) <= -threshold:
        return "-"
    return "?"


def measure(models, work, backend, threads, by_key, banks, prefixes, votes, decide):
    """Share each vector and each (bank, text) comparison across marker names."""
    require(1 <= len(models) <= 16 and votes <= len(models), "invalid-panel")
    require(type(threads) is int and 1 <= threads <= 16, "invalid-threads")
    lookups = sorted(set(by_key.values()))
    tags = {tag for tag, _ in lookups}
    samples = sorted({text for _, text in lookups} | {s for tag in tags for group in banks[tag] for s in group})
    sources = []
    panel = {lookup: [] for lookup in lookups}
    with cache.transaction(work) as database:
        for pin, (source, default) in sorted(models.items()):
            require(DIGEST.fullmatch(pin) and host.inspect_model(source) == pin, "wrong-encoder")
            prefix = prose(prefixes.get(pin, default), prefix=True)
            vectorizer = cache.Vectors(database, backend, source, pin, {"prefix": prefix}, threads)
            values = vectorizer.fetch(samples)
            for tag, text in lookups:
                panel[tag, text].append(margin(banks[tag], values, text))
            sources.append(dict(model=pin, shape=vectorizer.shape, reused=vectorizer.hits, encoded=vectorizer.encoded,
                                prefixDigest=sha256(prefix.encode()).hexdigest()))
    return {key: decide(key, panel[by_key[key]]) for key in sorted(by_key)}, sources


def transition_profile(spec):
    """Reuse the same anchors and channels. Only the packaging decision changes."""
    require(type(spec) is dict and type(spec.get("version")) is int and spec["version"] == 3,
            "invalid-transition-profile")
    normalized = dict(spec, version=2)
    shift = normalized.pop("shiftMilli", normalized.get("contextMilli", 30))
    horizon = normalized.pop("lookbackSeconds", 60)
    require(type(shift) is int and 1 <= shift <= 4000 and
            type(horizon) is int and 1 <= horizon <= 300, "invalid-comparison-window")
    return context_profile(normalized), shift, horizon


def compile_context(spec, models, work, backend, threads):
    compare = spec.get("version") == 3
    if compare:
        fields, shift, horizon = transition_profile(spec)
    else:
        fields = context_profile(spec)
    items, banks, prefixes, minimum, votes, threshold, strong = fields
    margins = {}

    def direct(key, scores):
        if compare:
            # Use the unthresholded signed mean, in thousandths of cosine
            # separation. Keep the absolute vote as the cold-start fallback.
            mean = round(math.fsum(scores) / len(scores))
            require(-2000 <= mean <= 2000, "invalid-margin")
            margins[key] = mean
        return context_vote(key[0], scores, minimum, votes, threshold, strong)

    by_key = {key: ("t" if key[0] == "t" else "p", value) for key, value in items.items()}
    decisions, sources = measure(models, work, backend, threads, by_key, banks, prefixes, votes, direct)
    if compare:
        header = f"GCVM3\t{shift}\t{horizon}\n"
        blob = (header + "".join(f"{k}\t{val}\t{margins[k]}\n" for k, val in decisions.items())).encode("ascii")
    else:
        blob = ("GCVM2\n" + "".join(k + "\t" + val + "\n" for k, val in decisions.items())).encode("ascii")
    counts = {tag: {choice: sum(k[0] == tag and x == choice for k, x in decisions.items())
                    for choice in ("++", "+", "?", "-", "--")} for tag in sorted({key[0] for key in decisions})}
    report = dict(sha256=sha256(blob).hexdigest(), bytes=len(blob), sources=sources, counts=counts,
                  rule="context-consensus-v2", profile=host.fingerprint([spec, banks]),
                  contextMilli=threshold, strongToneMilli=strong)
    if compare:
        report.update(rule="observed-change-v3", shiftMilli=shift, lookbackSeconds=horizon)
    return blob, report


def compile_hints(spec, models, work, backend, threads):
    if isinstance(spec, dict) and spec.get("version") in (2, 3):
        return compile_context(spec, models, work, backend, threads)
    tones, banks, prefixes, minimum, votes = read_profile(spec)
    by_key = {key: ("t", value) for key, value in tones.items()}
    decisions, sources = measure(models, work, backend, threads, by_key, {"t": banks}, prefixes, votes,
                                lambda _, scores: vote(scores, minimum, votes))
    content = render(decisions)
    return content, dict(sha256=sha256(content).hexdigest(), bytes=len(content), sources=sources,
                         counts={symbol:list(decisions.values()).count(symbol) for symbol in "+-?"},
                         rule="cosine-1-8-all-v1", profile=host.fingerprint([spec, banks]))


def publish(path, data):
    """A same-volume, create-only link avoids exposing a partially written file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        require(path.is_file() and path.stat().st_size == len(data) and path.read_bytes() == data,
                "different-output-already-exists")
        return
    with tempfile.TemporaryDirectory(dir=path.parent) as scratch:
        temporary = Path(scratch) / "complete"
        temporary.write_bytes(data)
        os.link(temporary, path)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--profile", type=Path, required=True)
    src = cli.add_mutually_exclusive_group(required=True)
    src.add_argument("--state", type=Path, help="Activated local swap state")
    src.add_argument("--model", nargs=2, action="append", metavar=("FILE", "SHA256"), help="Repeat per encoder")
    cli.add_argument("--only", action="append", default=[], help="Use a specific active encoder digest (repeatable)")
    cli.add_argument("--engine", type=Path)
    cli.add_argument("--runtime", type=Path)
    cli.add_argument("--threads", type=int, default=4)
    cli.add_argument("--cache", type=Path, required=True)
    cli.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    try:
        spec = storage.read(local(args.profile))
        if isinstance(spec, dict) and spec.get("version") == 3:
            transition_profile(spec)
        elif isinstance(spec, dict) and spec.get("version") == 2:
            context_profile(spec)
        else:
            read_profile(spec)
        if args.state:
            root = local(args.state)
            models, stamp = active_sources(root)
            if args.only:
                require(len(set(args.only)) == len(args.only) and set(args.only) <= set(models),
                        "unknown-or-duplicated-pin")
                models = {pin:models[pin] for pin in args.only}
        else:
            models = {pin:(local(file), "") for file, pin in args.model}
            require(not args.only and len(models) == len(args.model), "invalid-model-list")
        output, work = local(args.out), local(args.cache)
        engine, runtime = (local(value) if value else None for value in (args.engine,args.runtime))
        host_api = host.Host(engine, runtime, work)
        data, report = compile_hints(spec, models, work, host_api, args.threads)
        if args.state:
            current, active_stamp = active_sources(root)
            require(active_stamp == stamp and all(current.get(pin) == m for pin, m in models.items()),
                    "active-set-changed")
            report["active"] = stamp
        publish(output,data)
        print(json.dumps(report,sort_keys=True))
    except sqlite3.Error:
        cli.exit(2,json.dumps({"blocked":"cache-database"}) + "\n")
    except (ValueError, OSError, TypeError, KeyError, AttributeError, OverflowError, RecursionError) as exc:
        code = str(exc) if isinstance(exc,ValueError) and re.fullmatch(r"[a-z0-9_-]{1,80}",str(exc)) else "invalid-delivery-input"
        cli.exit(2,json.dumps({"blocked":code}) + "\n")


if __name__ == "__main__":
    main()
