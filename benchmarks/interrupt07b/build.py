"""Check the sealed interrupt07b panel and report aggregate metadata only."""

import argparse
import hashlib
import json
import unicodedata
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parent
LOCK_SHA256 = "71724d9439a67e8f4c43a8682533fbf895c9c7dbba4da8dce67617687c9d03c2"
LANGUAGES = ("zh", "en")
QUOTAS = {"cancel": 48, "neutral": 24, "switch": 16}


def _checked_json(filename, digest):
    raw = (ROOT / filename).read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"{filename} SHA-256 mismatch")
    return json.loads(raw.decode("utf-8"))


def _text_key(text):
    text = unicodedata.normalize("NFKC", text).casefold()
    return "".join(char for char in text if char.isalnum())


def _verify_panel():
    manifest = _checked_json("lock.json", LOCK_SHA256)
    size = sum(QUOTAS.values()) * len(LANGUAGES)
    if (
        manifest["suite"] != "interrupt07b"
        or manifest["version"] != "0.7"
        or manifest["columns"] != ["language", "utterance", "expected"]
        or manifest["count"] != size
        or manifest["counts"] != {lang: QUOTAS for lang in LANGUAGES}
    ):
        raise ValueError("Inconsistent interrupt07b manifest")
    digest = manifest["cases_sha256"]
    rows = _checked_json("cases.json", digest)
    if not isinstance(rows, list) or len(rows) != size:
        raise ValueError("Unexpected interrupt07b case count")

    observed = Counter()
    distinct = set()
    for index, row in enumerate(rows):
        if not (isinstance(row, list) and len(row) == 3 and all(
            isinstance(field, str) for field in row
        )):
            raise ValueError(f"Malformed row at index {index}")
        language, text, label = row
        if language not in LANGUAGES or label not in QUOTAS:
            raise ValueError(f"Invalid group at index {index}")
        key = _text_key(text)
        if not key or text != text.strip() or not text.isprintable():
            raise ValueError(f"Invalid text at index {index}")
        if key in distinct:
            raise ValueError(f"Duplicate text at index {index}")
        distinct.add(key)
        observed[language, label] += 1

    for lang, targets in manifest["counts"].items():
        for label, target in targets.items():
            if observed[lang, label] != target:
                raise ValueError("Unexpected interrupt07b group counts")
    return rows, digest


def verified():
    """Read a fresh, validated list of [language, utterance, expected] triples."""
    rows, _ = _verify_panel()
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", required=True, action="store_true", help="validate both JSON files"
    )
    parser.parse_args()
    try:
        rows, digest = _verify_panel()
    except (OSError, ValueError) as exc:
        parser.exit(1, f"interrupt07b: {exc}\n")
    print(json.dumps({
        "count": len(rows),
        "lock_sha256": LOCK_SHA256,
        "cases_sha256": digest,
    }, sort_keys=True))


if __name__ == "__main__":
    main()
