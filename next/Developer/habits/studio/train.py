"""Build a separate GCH1 profile from the two studio sheets. Standard library only."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
HABITS = HERE.parent
TRANSFER = HABITS.parent / "direction/transfer"
sys.path.insert(0, str(HABITS))
import teach

CHOICES = ("index_raise", "small_nod")
INTENTS = ("still", *CHOICES)
SHEETS = {"dialogue.tsv": 240, "situations.tsv": 180}
PROFILE = HERE / "studio.gch"
REPORT = HERE / "development.json"


def digest(data):
    return sha256(data).hexdigest()


def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=2) + "\n").encode()


def save(path, data):
    with path.open("xb") as out:
        out.write(data)


def third_person(verb):
    # The sheets use base verbs. Writers often describe an actor in the third person.
    if re.search("[^aeiou]y$", verb):
        return verb[:-1] + "ies"
    return verb + ("es" if verb.endswith(("s", "x", "z", "ch", "sh", "o")) else "s")


def corpus():
    cues, keys, audit, tones = [], [], {}, defaultdict(dict)
    for filename, size in SHEETS.items():
        data = (HERE / filename).read_bytes()
        counts = Counter()
        for i, line in enumerate(data.decode("ascii").splitlines(), 1):
            row = line.split("\t")
            location = f"{filename} line {i}"
            teach.require(len(row) == 3 and row[2] in INTENTS and
                          all(re.fullmatch("[a-z][a-z0-9_]{0,31}", m) for m in row), location)
            beat, tone, intent = row
            teach.require(tone not in tones[beat], "Duplicate training input at " + location)
            tones[beat][tone] = intent
            counts[intent] += 1
            name = f"{Path(filename).stem}_{i:03d}"
            # '-' meets the plot field constraint and produces no word feature.
            cues.append(dict(id=name, beat=beat, tone=tone, plot="-", choices=list(CHOICES),
                             words=[third_person(beat.split("_", 1)[0])]))
            keys.append(dict(id=name, intent=intent))
        teach.require(counts == dict.fromkeys(INTENTS, size // 3), filename + " count or balance")
        audit[filename] = dict(rows=size, intents=dict(counts), sha256=digest(data))
    variants = {k: v for k, v in sorted(tones.items()) if len(v) > 1}
    return cues, keys, dict(files=audit, rows=len(cues), distinctBeats=len(tones),
                            distinctTones=len({c["tone"] for c in cues}), toneVariants=variants)


def fit():
    cues, keys, audit = corpus()
    model = teach.train(cues, keys, repeat=2, margin=100)
    raw = teach.dumps(model)
    teach.require(teach.loads(raw) == model and
                  raw == teach.dumps(teach.train(cues[::-1], keys)), "Unstable training")
    return model, audit


def totals(out, targets):
    counts = dict(match=0, unwanted=0, missed=0, other=0, error=0)
    for actual, target in zip(out, targets, strict=True):
        tag = ("error" if actual == "unavailable" else "match" if actual == target else
               "unwanted" if target == "still" else "missed" if actual == "still" else "other")
        counts[tag] += 1
    return counts


def development():
    model, audit = fit()
    data = teach.dumps(model).encode("ascii")
    teach.require(PROFILE.read_bytes() == data, "Rebuilt profile disagrees with studio.gch")
    training, labels, _ = corpus()
    raw = teach.train([{k: v for k, v in c.items() if k != "words"} for c in training], labels)
    cues = teach.rows(TRANSFER / "open/cues.json")
    keys = teach.rows(TRANSFER / "sealed/preferences.json")
    ids = teach.indexed(keys)
    targets = [ids[c["id"]]["intent"] for c in cues]
    teach.require(len(cues) == 60 and len(ids) == 60 and
                  {x["beat"] for x in training}.isdisjoint(c["beat"] for c in cues), "Dev overlap")
    # The published old profile saw all 60 labels. Refit each fold to avoid resubstitution.
    old = teach.dumps(teach.train(cues, keys)).encode("ascii")
    teach.require((HABITS / "example.gch").read_bytes() == old, "Old profile mismatch")
    folds = {}
    for scene in sorted({c["scene"] for c in cues}):
        others = [c for c in cues if c["scene"] != scene]
        teach.require(len(others) == 48, "Expected 48 rows per development fold")
        folds[scene] = teach.train(others, [ids[c["id"]] for c in others])
    rows = []
    for cue, target in zip(cues, targets, strict=True):
        row = dict(id=cue["id"], intent=target)
        for name, head in (("legacyLeaveSceneOut", folds[cue["scene"]]), ("raw420", raw), ("studio420", model)):
            scores = teach.scores(head, cue)
            teach.require(scores == teach.scores(head, dict(cue, choices=cue["choices"][::-1])),
                          "Catalog order changed a proposal")
            row[name] = next(iter(scores), "still")
        rows.append(row)
    comparisons = {k: totals([row[k] for row in rows], targets)
                   for k in ("legacyLeaveSceneOut", "raw420", "studio420")}
    return dict(scope="Development only. Previously disclosed labels informed feature selection.",
                training=audit, model=dict(bytes=len(data), sha256=digest(data), features=len(model.table),
                                           repeat=model.repeat, margin=model.margin),
                oldSceneBeatsReused=0, oldIntents=dict(Counter(targets)), comparisons=comparisons, rows=rows)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("fit", "develop", "verify"))
    cli.add_argument("--out", type=Path, help="Fresh file for fit or develop")
    args = cli.parse_args()
    if args.mode == "fit":
        model, audit = fit()
        raw = teach.dumps(model).encode("ascii")
        save(args.out or PROFILE, raw)
        print(audit["rows"], "examples,", len(raw), "bytes,", digest(raw))
        return
    report = development()
    if args.mode == "develop":
        save(args.out or REPORT, encode(report))
    else:
        teach.require(args.out is None and REPORT.read_bytes() == encode(report), "Development report differs")
    print(report["comparisons"])


if __name__ == "__main__":
    main()
