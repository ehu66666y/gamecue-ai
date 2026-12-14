"""Read and validate the frozen interrupt07 cases without disclosing utterances."""

import argparse
import hashlib
import json
import unicodedata
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parent
LOCK_SHA256 = "6f5ac9a40ab66e3750ce6396effc770cb806abee0178ca37e5917d2cb02fed24"
QUOTAS = {"cancel": 48, "neutral": 24, "switch": 16}
LANGUAGES = ("zh", "en")


def _read_checked(name, expected):
    data = (ROOT / name).read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"{name} failed its SHA-256 check")
    return json.loads(data.decode("utf-8"))


def _normalized(text):
    folded = unicodedata.normalize("NFKC", text).casefold()
    return "".join(c for c in folded if c.isalnum())


def verified():
    """Return a fresh list of [language, utterance, expected] after validation."""
    lock = _read_checked("lock.json", LOCK_SHA256)
    rows = _read_checked("cases.json", lock["cases_sha256"])
    if not isinstance(rows, list) or len(rows) != lock["count"]:
        raise ValueError("Invalid interrupt07 case count")

    counts = {lang: Counter() for lang in LANGUAGES}
    seen = set()
    for index, row in enumerate(rows):
        if not isinstance(row, list) or len(row) != 3 or not all(
            isinstance(value, str) for value in row
        ):
            raise ValueError(f"Invalid row shape at index {index}")
        lang, utterance, label = row
        if lang not in counts or label not in QUOTAS:
            raise ValueError(f"Invalid language or label at index {index}")
        key = _normalized(utterance)
        if not key or utterance.strip() != utterance or not utterance.isprintable():
            raise ValueError(f"Invalid utterance at index {index}")
        if key in seen:
            raise ValueError(f"Normalized duplicate at index {index}")
        seen.add(key)
        counts[lang][label] += 1

    if counts != lock["counts"] or any(dict(c) != QUOTAS for c in counts.values()):
        raise ValueError("Invalid interrupt07 language or label distribution")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", required=True,
                        help="verify the sealed set and print aggregate metadata")
    parser.parse_args()
    try:
        rows = verified()
        lock = _read_checked("lock.json", LOCK_SHA256)
    except (OSError, ValueError) as error:
        parser.exit(1, f"interrupt07: {error}\n")
    print(json.dumps({"count": len(rows), "cases_sha256": lock["cases_sha256"],
                      "lock_sha256": LOCK_SHA256}, sort_keys=True))


if __name__ == "__main__":
    main()
