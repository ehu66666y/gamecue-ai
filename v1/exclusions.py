"""Collect normalized fingerprints of disclosed developer inputs. No inference."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import unicodedata

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import history
import interruptions
import reversals


def signature(value):
    key = "".join(c for c in unicodedata.normalize("NFKC", value).casefold() if c.isalnum())
    return sha256(key.encode()).hexdigest()


def collect():
    ids = set()
    spoken = set()

    def add(s):
        if s:
            spoken.add(signature(s))

    def feed(scenes, turns):
        ids.update(signature(world["id"]) for world in scenes)
        for row in turns:
            add(row[2])
            if len(row) == 9:
                add(row[4])

    for _, views, inputs in history.known():
        feed(views, inputs)
    for builder in (reversals, interruptions):
        views, inputs = builder.contrasts()
        feed(views, inputs)
    for stem in ("field/collection", "field/episodes", "field/orders", "DevKit/lesson"):
        book = history.read(history.BASE / ("Developer/" + stem + ".json"))
        feed(book["worlds"], book["cases"])
    sessions = history.read(ROOT / "sessions/overlay/sessions/streams.json")
    ids.update(signature(w["id"]) for w in sessions["worlds"])
    for stream in sessions["streams"]:
        for step in stream["steps"]:
            add(step[0])
    for words in history.read(ROOT / "reader/edits.json").values():
        for term in words:
            add(term)
    for language in ("zh", "en"):
        for ending in reversals.STOP[language]:
            add(ending)
        for vocabulary in interruptions.ENDINGS[language].values():
            for phrase in vocabulary:
                add(phrase)
    for split in ("train", "calibration", "validation"):
        for row in history.read(history.BASE / "Developer/autofit/gate" / (split + ".json")):
            add(row["input"])
    return {"scene": sorted(ids), "text": sorted(spoken)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    out = parser.parse_args().out
    content = collect()
    raw = (json.dumps(content, separators=(",", ":")) + "\n").encode()
    with out.open("xb") as fp:
        fp.write(raw)
    print(sha256(raw).hexdigest(), {k:len(v) for k,v in content.items()})
