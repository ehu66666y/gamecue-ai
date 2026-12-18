"""Learn a compact optional gesture preference table from paired developer examples."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
from typing import NamedTuple

MAX_BYTES, MAX_KEYS, MAX_ROWS = 131072, 2048, 10000
ID = re.compile(r"[A-Za-z0-9_.-]{1,32}")
FIELDS = {"id", "scene", "role", "traits", "plot", "beat", "tone", "words", "choices", "played"}


class Profile(NamedTuple):
    catalog: tuple
    repeat: int
    margin: int
    table: dict


def require(ok, message):
    if not ok:
        raise ValueError(message)


def marker(name):
    return isinstance(name, str) and ID.fullmatch(name) is not None


def ids(values, choices=False):
    require(type(values) is list and int(choices) <= len(values) <= 8 and
            all(map(marker, values)) and len(set(values)) == len(values), "Invalid marker list")
    if choices:
        require(not {"still", "none"}.intersection(values), "Reserved gesture")
    return tuple(sorted(values))


def configuration(repeat, margin):
    require(type(repeat) is int and 0 <= repeat <= 4 and type(margin) is int and
            1 <= margin <= 1000, "Expected repeat 0..4 and margin 1..1000")


def features(cue, catalog):
    require(type(cue) is dict and cue.keys() <= FIELDS and
            all(marker(cue.get(k)) for k in ("plot", "beat", "tone")) and
            all(marker(cue[k]) for k in ("id", "scene", "role") if k in cue), "Invalid cue")
    require(ids(cue.get("choices"), True) == catalog, "Catalog mismatch")
    played = cue.get("played", [])
    require(type(played) is list and len(played) <= 64 and
            all(x in (*catalog, "none") for x in played), "Invalid history")
    recent = list(reversed(played[-4:]))
    run = 0
    for name in recent:
        if name != recent[0]:
            break
        run += 1
    result = {}

    def words(text, importance):
        for part in re.findall("[a-z0-9]+", text.lower()):
            key = "w:" + part
            result[key] = max(result.get(key, 0), 2 * importance)
            if len(part) >= 5:
                key = "p:" + part[:4]
                result[key] = max(result.get(key, 0), importance)

    words(cue["beat"], 2)
    words(cue["tone"], 2)
    for word in ids(cue.get("words", [])):
        words(word, 2)
    dynamic = set(result)
    for text in (cue["plot"], cue.get("role", ""), *ids(cue.get("traits", []))):
        words(text, 1)
    if recent:
        result["l:" + recent[0]] = 2
        result["r:" + str(run)] = 2
    return result, dynamic, recent, run


def indexed(rows):
    require(type(rows) is list and 1 <= len(rows) <= MAX_ROWS, "Invalid row count")
    records = {}
    for row in rows:
        require(type(row) is dict and marker(row.get("id")) and row["id"] not in records,
                "Missing, malformed or duplicate example ID")
        records[row["id"]] = row
    return records


def train(cues, preferences, repeat=2, margin=100):
    configuration(repeat, margin)
    examples, keys = indexed(cues), indexed(preferences)
    require(examples.keys() == keys.keys(), "Examples and preferences must pair exactly")
    catalog = ids(cues[0].get("choices"), True)
    classes = ("still", *catalog)
    counts = defaultdict(Counter)
    for key, cue in examples.items():
        label = keys[key]
        require(label.keys() <= {"id", "intent", "reason"} and label.get("intent") in classes and
                isinstance(label.get("reason", ""), str), "Invalid preference")
        terms, dynamic, _, _ = features(cue, catalog)
        require(dynamic, "A cue needs at least one beat, tone or word token")
        for term in terms:
            counts[term][label["intent"]] += 1
        require(len(counts) <= MAX_KEYS, "Too many distinct features")
    table = {}
    for term, votes in sorted(counts.items()):
        # Quantized excess over uniform support, shrunk by one uniform pseudo-observation.
        n = sum(votes.values())
        table[term] = tuple(1000 * (len(classes) * votes[k] - n) // (len(catalog) * (n + 1))
                            for k in classes)
    profile = Profile(catalog, repeat, margin, table)
    dumps(profile)  # Enforce the same size limit before returning an in-memory fit.
    return profile


def scores(model, cue):
    """Return at most one positive proposal. An empty map suppresses GestureDirection.Begin."""
    try:
        terms, dynamic, recent, run = features(cue, model.catalog)
    except ValueError:
        return {}
    if dynamic.isdisjoint(model.table):
        return {}
    totals = [0] * (len(model.catalog) + 1)
    weight = 0
    for term, strength in terms.items():
        if term in model.table:
            weight += strength
            for i, value in enumerate(model.table[term]):
                totals[i] += strength * value
    values = [max(0, n) // weight for n in totals]
    if model.repeat:
        for i, gesture in enumerate(model.catalog, 1):
            for age, name in enumerate(recent):
                if gesture == name:
                    values[i] = max(0, values[i] - (100 >> age))
            if run >= model.repeat and gesture == recent[0]:
                values[i] = 0
    best = max(values)
    index = values.index(best)
    if index == 0 or best - max(values[:index] + values[index + 1:]) < model.margin:
        return {}
    return {model.catalog[index - 1]: best}


def predict(model, cue):
    return next(iter(scores(model, cue)), "still")


def dumps(model):
    lines = ["GCH1|{}|{}|{}".format(model.repeat, model.margin, ",".join(model.catalog))]
    lines.extend(key + "|" + "|".join(map(str, model.table[key])) for key in sorted(model.table))
    body = "\n".join(lines) + "\n"
    text = body + sha256(body.encode("ascii")).hexdigest() + "\n"
    require(len(text) <= MAX_BYTES, "Profile exceeds byte limit")
    return text


def loads(text):
    require(type(text) is str and len(text) <= MAX_BYTES and text.isascii(), "Profile size or encoding")
    lines = text.replace("\r\n", "\n").split("\n")
    require(4 <= len(lines) <= MAX_KEYS + 3 and not lines[-1], "Invalid profile length")
    header = lines[0].split("|")
    require(len(header) == 4 and header[0] == "GCH1", "Profile header")
    catalog = ids(header[3].split(","), True)
    repeat, margin = map(int, header[1:3])
    configuration(repeat, margin)
    table = {}
    for line in lines[1:-2]:
        key, *parts = line.split("|")
        require(len(parts) == len(catalog) + 1 and
                (re.fullmatch(r"w:[a-z0-9]{1,32}|p:[a-z0-9]{4}|r:[1-4]", key) or
                 key.startswith("l:") and key[2:] in (*catalog, "none")), "Profile feature")
        values = tuple(map(int, parts))
        require(all(-1000 <= x <= 1000 for x in values), "Profile weight")
        table[key] = values
    model = Profile(catalog, repeat, margin, table)
    require(dumps(model) == text.replace("\r\n", "\n"), "Noncanonical or damaged profile")
    return model


def unique_object(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "Duplicate JSON field")
    return obj


def read(path, limit=8 * 1024 * 1024):
    with Path(path).open("rb") as stream:
        data = stream.read(limit + 1)
    require(len(data) <= limit, "File exceeds size limit")
    return data.decode("utf-8")


def rows(path):
    return json.loads(read(path), object_pairs_hook=unique_object)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="action", required=True)
    fit = sub.add_parser("fit")
    fit.add_argument("cues")
    fit.add_argument("preferences")
    fit.add_argument("output")
    fit.add_argument("--repeat", type=int, default=2)
    fit.add_argument("--margin", type=int, default=100)
    use = sub.add_parser("predict")
    use.add_argument("profile")
    use.add_argument("cues")
    use.add_argument("output")
    args = cli.parse_args()
    try:
        if args.action == "fit":
            result = dumps(train(rows(args.cues), rows(args.preferences), args.repeat, args.margin))
        else:
            model = loads(read(args.profile, MAX_BYTES))
            output = []
            for key, cue in indexed(rows(args.cues)).items():
                features(cue, model.catalog)
                pref = scores(model, cue)
                output.append({"id": key, "scores": pref, "choice": next(iter(pref), "still")})
            result = json.dumps(output, indent=2) + "\n"
        with Path(args.output).open("x", encoding="ascii", newline="\n") as stream:
            stream.write(result)
    except (OSError, ValueError, RecursionError) as error:
        cli.error(str(error))


if __name__ == "__main__":
    main()
