"""Verify interrupt07d. Never log any player text or expected labels."""

import argparse
import ast
import hashlib
import itertools
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]
LOCK_SHA256 = "2d888e5db2fe072528a0d8449a2bab3bd175b377e04d3105016d4d01e7a77d51"
NORMALIZATION = "NFKC + casefold + keep Unicode alphanumerics"
LANGUAGES = ("zh", "en")
QUOTAS = {"cancel": 48, "neutral": 24, "switch": 16}


def _checked_json(filename, digest):
    raw = (ROOT / filename).read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"{filename} SHA-256 mismatch")
    return json.loads(raw.decode("utf-8"))


def _keys(text):
    normalized = unicodedata.normalize("NFKC", text).casefold()
    exact = "".join(char for char in normalized if char.isalnum())
    masked = re.sub("red|blue|红|蓝", "@", exact)
    return exact, re.sub("left|right|左|右", "#", masked)


SLOT = re.compile(r"\b(?:red|blue|left|right)\b|[红蓝左右]")


def _hash_keys(text):
    """Include the development ledger's word-boundary mask and C's substring mask."""
    exact, masked = _keys(text)
    value = SLOT.sub("slot", unicodedata.normalize("NFKC", text).casefold())
    slot = "".join(c for c in value if c.isalnum())
    return {hashlib.sha256(s.encode("utf-8")).hexdigest() for s in (exact, masked, slot)}


def _verify_panel():
    manifest = _checked_json("lock.json", LOCK_SHA256)
    size = sum(QUOTAS.values()) * len(LANGUAGES)
    if (
        manifest["suite"] != "interrupt07d"
        or manifest["version"] != "0.7"
        or manifest["columns"] != ["language", "utterance", "expected"]
        or manifest["normalization"] != NORMALIZATION
        or manifest["count"] != size
        or manifest["counts"] != {lang: QUOTAS for lang in LANGUAGES}
    ):
        raise ValueError("Inconsistent interrupt07d manifest")
    digest = manifest["cases_sha256"]
    rows = _checked_json("cases.json", digest)
    if not isinstance(rows, list) or len(rows) != size:
        raise ValueError("Unexpected interrupt07d case count")

    _validate_rows(rows)
    if rows != sorted(rows, key=lambda row: hashlib.sha256(row[1].encode("utf-8")).digest()):
        raise ValueError("Unexpected interrupt07d order")
    return rows, digest


def _validate_rows(rows):
    observed = Counter()
    seen = set()
    for index, row in enumerate(rows):
        if not (isinstance(row, list) and len(row) == 3 and all(
            isinstance(field, str) for field in row
        )):
            raise ValueError(f"Malformed row at index {index}")
        language, text, label = row
        if language not in LANGUAGES or label not in QUOTAS:
            raise ValueError(f"Invalid group at index {index}")
        key, _ = _keys(text)
        if not key or text != text.strip() or not text.isprintable():
            raise ValueError(f"Invalid text at index {index}")
        hashes = _hash_keys(text)
        if not hashes.isdisjoint(seen):
            raise ValueError(f"Duplicate or masked duplicate at index {index}")
        seen.update(hashes)
        observed[language, label] += 1

    for lang in LANGUAGES:
        for label, target in QUOTAS.items():
            if observed[lang, label] != target:
                raise ValueError("Unexpected interrupt07d group counts")


def verified():
    """Read a fresh, validated list of [language, utterance, expected] triples."""
    rows, _ = _verify_panel()
    return rows


def _scene_inputs():
    """Expand the test fixture's four literal products without importing test code."""
    source = ast.parse((REPO / "tests/scene_intent.py").read_bytes())
    items = {
        stmt.targets[0].id: stmt.value for stmt in source.body
        if isinstance(stmt, ast.Assign) and isinstance(stmt.targets[0], ast.Name)
    }
    yield from ast.literal_eval(items["OTHER"])
    yield from ast.literal_eval(items["EXPECTED"]).keys()
    fn, = (n for n in source.body if isinstance(n, ast.FunctionDef) and n.name == "negatives")
    blocks = [n for n in ast.walk(fn) if isinstance(n, ast.ListComp)]
    if len(blocks) != 4:
        raise ValueError("Unexpected negatives() structure")
    negatives = set()
    for block in blocks:
        gen, = block.generators
        join = block.elt.func
        product = gen.iter
        if (
            join.attr != "join" or block.elt.args[0].id != gen.target.id
            or product.func.id != "product" or gen.ifs or product.keywords
        ):
            raise ValueError("Unsupported negatives() expression")
        sep = ast.literal_eval(join.value)
        factors = [ast.literal_eval(items[arg.id]) for arg in product.args]
        negatives.update(sep.join(parts) for parts in itertools.product(*factors))
    yield from negatives


def _reference_inputs():
    base = REPO / "benchmarks"
    paths = [
        *(base / f"holdout07{suffix}/accepted.json" for suffix in ("", *"bcdefgh")),
        base / "interrupt07/cases.json",
        base / "interrupt07b/cases.json",
        base / "interrupt07c/cases.json",
        base / "results/2026-12-13-field/original.json",
        base / "results/2026-12-13-field/accepted.json",
    ]
    for path in paths:
        rows = json.loads(path.read_bytes())
        if not isinstance(rows, list) or not rows:
            raise ValueError("Empty or malformed reference panel")
        for row in rows:
            if not isinstance(row, list) or len(row) < 2:
                raise ValueError("Malformed reference row")
            yield row[1]
    for corpus in ("scene", "turn_roles"):
        for lang in LANGUAGES:
            path = REPO / "tools/gamecue_fit/data" / corpus / f"{lang}.tsv"
            lines = path.read_text(encoding="utf-8-sig").splitlines()
            if not lines:
                raise ValueError("Empty training corpus")
            for line in lines:
                _, text = line.split("\t")
                yield text
    yield from _scene_inputs()
    commands = REPO / "godot/tests/command_cases.txt"
    active = 0
    for line in commands.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        fields = line.split("|")
        if len(fields) != 3 or not fields[-1].strip():
            raise ValueError("Malformed command case")
        active += 1
        yield fields[-1].strip()
    if not active:
        raise ValueError("Empty command cases")


def _ledger_hashes():
    ledger = json.loads((REPO / "benchmarks/revision07-development.json").read_bytes())
    if not isinstance(ledger, dict) or not ledger:
        raise ValueError("Malformed development ledger")
    for group in ledger.values():
        if not isinstance(group, list) or not group:
            raise ValueError("Malformed ledger group")
        for pair in group:
            if not isinstance(pair, list) or len(pair) != 2 or not all(
                isinstance(val, str) and re.fullmatch("[a-f0-9]{64}", val) for val in pair
            ):
                raise ValueError("Malformed ledger hash pair")
            yield pair


def _audit(rows):
    """Only compare keys. Report collisions by candidate index, never by text."""
    references = set()
    raw_count = ledger_count = 0
    try:
        for text in _reference_inputs():
            references.update(_hash_keys(text))
            raw_count += 1
        for pair in _ledger_hashes():
            references.update(pair)
            ledger_count += 1
    except (OSError, SyntaxError, ValueError, LookupError, TypeError, AttributeError):
        raise ValueError("Reference input missing or format changed") from None
    hits = [i for i, (_, text, _) in enumerate(rows) if not references.isdisjoint(_hash_keys(text))]
    if hits:
        raise ValueError(f"Overlapping inputs at indices {hits}")
    return raw_count, ledger_count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", required=True, action="store_true", help="validate both JSON files"
    )
    parser.add_argument(
        "--audit", action="store_true", help="also check against repository inputs"
    )
    args = parser.parse_args()
    try:
        rows, digest = _verify_panel()
        if args.audit:
            _audit(rows)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"interrupt07d: {exc}\n")
    print(json.dumps({
        "count": len(rows),
        "lock_sha256": LOCK_SHA256,
        "cases_sha256": digest,
    }, sort_keys=True))


if __name__ == "__main__":
    main()
