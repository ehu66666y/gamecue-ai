"""Build or check a data-only GameCue v1 pack. No extraction, code loading or network access."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import stat

MAX_PACK = 256 * 1024
MAX_RECORD = 192 * 1024
FILES = ("vocabulary.json", "reactions.json", "clips.json", "checks.json")
HEAD = "head.json"
META = "manifest.json"
ID = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,47}")
SHA = re.compile(r"[0-9a-f]{64}")
TEXT = re.compile(r"[A-Za-z0-9 '!?,\u4e00-\u9fff，。！？、-]+")


def require(ok, why):
    if not ok:
        raise ValueError(why)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    # Godot reads every number as double. A fixed decimal subset avoids platform-dependent
    # round-trip digits, signed zero and exponent notation. Never silently round model data.
    def render(v):
        if isinstance(v, dict):
            return "{" + ",".join(render(k) + ":" + render(v[k]) for k in sorted(v)) + "}"
        if isinstance(v, list):
            return "[" + ",".join(map(render, v)) + "]"
        if type(v) in (float, int):
            require(math.isfinite(v) and round(v, 9) == v, "use at most nine decimal places")
            digits = format(v or 0, ".9f").rstrip("0")
            return digits + "0" if digits.endswith(".") else digits
        return json.dumps(v, ensure_ascii=False, allow_nan=False)

    return render(value).encode()


def parse(raw, packed=False):
    def unique(pairs):
        require(len(pairs) == len(dict(pairs)), "duplicate key")
        return dict(pairs)

    require(1 <= len(raw) <= MAX_RECORD, "record size")
    depth = 0
    for byte in raw:
        if byte in b"[{":
            depth += 1
        elif byte in b"]}":
            depth -= 1
        require(0 <= depth <= 12, "nesting")
    value = json.loads(raw.decode("utf-8"), parse_int=float, object_pairs_hook=unique)
    if packed:
        require(canonical(value) == raw, "noncanonical data")
    return value


def fields(obj, names):
    require(isinstance(obj, dict) and set(obj) == set(names.split()), "expected fields " + names)


def rows(items, low, high):
    require(isinstance(items, list) and low <= len(items) <= high, "array length")
    return items


def number(v, lo, hi, integer=False):
    require(type(v) in (float, int) and math.isfinite(v) and lo <= v <= hi and
            (not integer or v == int(v)), "invalid numeric value")
    return int(v) if integer else v


def match(v, pattern=ID):
    require(isinstance(v, str) and pattern.fullmatch(v), "unsafe or invalid identifier, digest or text")
    return v


def ids(items, minimum=0, maximum=16):
    result = [match(v) for v in rows(items, minimum, maximum)]
    require(len(result) == len(set(result)), "duplicate identifier")
    return result


def phrase(text):
    require(0 < len(match(text, TEXT).strip()) <= 160 and len(text) <= 160, "empty or long text")


def validate(meta, records):
    fields(meta, "version id revision author license capabilities role rig unit languages")
    number(meta["version"], 1, 1, True)
    number(meta["revision"], 1, 2147483647, True)
    for key in ("id", "role", "rig"):
        match(meta[key])
    phrase(meta["author"])
    require(meta["license"] in ("Apache-2.0", "MIT", "CC0-1.0", "CC-BY-4.0") and
            meta["capabilities"] == ["timeline", "curves"] and meta["unit"] == "normalized", "manifest")
    languages = ids(meta["languages"], 1, 8)
    words, reactions, clips, tests = (records[n] for n in FILES)
    require(isinstance(words, dict) and 1 <= len(words) <= 32, "vocabulary count")
    for event, translations in words.items():
        match(event)
        require(isinstance(translations, dict) and set(translations) == set(languages), "locales")
        for item in translations.values():
            fields(item, "terms prompt")
            phrase(item["prompt"])
            for term in rows(item["terms"], 1, 8):
                phrase(term)

    fields(clips, "version clips")
    number(clips["version"], 1, 1, True)
    catalog = set()
    for clip in rows(clips["clips"], 1, 64):
        fields(clip, "id durationMs channels")
        require(match(clip["id"]) not in catalog, "duplicate clip")
        catalog.add(clip["id"])
        end = number(clip["durationMs"], 1, 60000, True)
        seen = set()
        for channel in rows(clip["channels"], 1, 64):
            fields(channel, "name keys")
            require(match(channel["name"]) not in seen, "duplicate channel")
            seen.add(channel["name"])
            previous = -1
            for key in rows(channel["keys"], 2, 1024):
                fields(key, "ms value")
                previous = number(key["ms"], previous + 1, end, True)
                number(key["value"], -1, 1)
            require(channel["keys"][0]["ms"] == 0 and previous == end, "clip boundaries")

    events = set()
    for rule in rows(reactions, 1, 64):
        fields(rule, "eventId require exclude repeat cooldownMs beats")
        require(match(rule["eventId"]) in words and rule["repeat"] in
                ("ignore", "queue", "replace", "replay"), "unknown event or repeat")
        events.add(rule["eventId"])
        require(set(ids(rule["require"])).isdisjoint(ids(rule["exclude"])), "conflicting tags")
        number(rule["cooldownMs"], 0, 60000, True)
        for beat in rows(rule["beats"], 1, 8):
            fields(beat, "intentId delayMs")
            require(match(beat["intentId"]) in catalog, "unknown action")
            number(beat["delayMs"], 0, 4000, True)
    require(events == set(words), "missing reaction")
    covered = set()
    for test in rows(tests, 1, 64):
        fields(test, "eventId tags atMs expected")
        event = match(test["eventId"])
        require(event in words, "unknown test event")
        tags = set(ids(test["tags"]))
        at = number(test["atMs"], 0, 4000, True)
        rule = next((r for r in reactions if r["eventId"] == event and set(r["require"]) <= tags and
                     tags.isdisjoint(r["exclude"])), None)
        due = sorted((b for b in rule["beats"] if b["delayMs"] <= at),
                     key=lambda b: b["delayMs"]) if rule else []
        require(test["expected"] == [b["intentId"] for b in due], "embedded reaction test failed")
        if due:
            covered.add(event)
    require(covered == events, "each event needs a positive test")
    if HEAD in records:
        validate_head(records[HEAD], events)


def validate_head(head, events):
    fields(head, "encoder bindingSha256 labels weights bias margin")
    match(head["bindingSha256"], SHA)
    enc = head["encoder"]
    fields(enc, "modelSha256 tokenizerSha256 pooling width normalization")
    for key in ("modelSha256", "tokenizerSha256"):
        match(enc[key], SHA)
    require(enc["pooling"] in ("mean", "cls", "last") and enc["normalization"] == "l2", "feature space")
    size = number(enc["width"], 1, 2048, True)
    labels = ids(head["labels"], 2, 16)
    require(set(labels) <= events, "unknown label")
    n = len(labels)
    for row in rows(head["weights"], n, n):
        for value in rows(row, size, size):
            number(value, -8, 8)
    for value in rows(head["bias"], n, n):
        number(value, -8, 8)
    number(head["margin"], 0.000001, 8)


def binding_digest(records):
    return sha(b"".join(canonical(records[name]) + b"\n" for name in FILES[:3]))


def encode(meta, records):
    validate(meta, records)
    names = FILES + ((HEAD,) if HEAD in records else ())
    require(set(records) == set(names), "unknown section")
    payload = [canonical(records[name]) for name in names]
    entries = [{"name": n, "bytes": float(len(raw)), "sha256": sha(raw)} for n, raw in zip(names, payload)]
    header = canonical({**meta, "files": entries})
    data = b"\n".join([b"CUEPACK/1 " + sha(header).encode(), header, *payload, b""])
    check(data)
    return data


def check(data):
    require(len(data) <= MAX_PACK and data.endswith(b"\n") and data.count(b"\n") in (6, 7), "pack size or layout")
    prefix, header, *payload, _ = data.split(b"\n")
    require(prefix == b"CUEPACK/1 " + sha(header).encode(), "manifest digest")
    meta = parse(header, True)
    require(isinstance(meta, dict) and "files" in meta, "missing manifest")
    names = FILES + ((HEAD,) if len(payload) == 5 else ())
    entries = rows(meta.pop("files"), len(names), len(names))
    records = {}
    for name, entry, raw in zip(names, entries, payload):
        fields(entry, "name bytes sha256")
        require(entry["name"] == name and number(entry["bytes"], 1, MAX_RECORD, True) == len(raw) and
                entry["sha256"] == sha(raw), "unexpected section, size or digest")
        records[name] = parse(raw, True)
    validate(meta, records)
    return {"id": meta["id"], "revision": int(meta["revision"]), "sha256": sha(data),
            "bindingSha256": binding_digest(records), "head": "absent" if HEAD not in records else
            ("check_host_encoder" if records[HEAD]["bindingSha256"] == binding_digest(records) else "disabled_binding")}


def build(directory):
    def plain(path):
        return not path.is_symlink() and not (getattr(path.lstat(), "st_file_attributes", 0) &
                                              stat.FILE_ATTRIBUTE_REPARSE_POINT)

    require(plain(directory) and directory.is_dir(), "expected a plain source directory")
    records = {}
    for path in directory.iterdir():
        require(path.name in (META, *FILES, HEAD) and plain(path) and path.is_file(), "unexpected source")
        with path.open("rb") as stream:
            records[path.name] = parse(stream.read(MAX_RECORD + 1))
    require(META in records and all(n in records for n in FILES), "missing source")
    return encode(records.pop(META), records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    make = sub.add_parser("build")
    make.add_argument("source", type=Path)
    make.add_argument("--out", type=Path, required=True)
    sub.add_parser("check").add_argument("pack", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "build":
            blob = build(args.source)
            require(args.out.suffix == ".cuepack", "expected a .cuepack destination")
            with args.out.open("xb") as output:
                output.write(blob)
        else:
            with args.pack.open("rb") as stream:
                blob = stream.read(MAX_PACK + 1)
        print(json.dumps(check(blob), sort_keys=True))
    except (OSError, ValueError) as error:
        parser.error(str(error))
