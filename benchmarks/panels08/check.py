"""Verify sealed inputs, independent ratings and the single preflight erratum offline."""
import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
import sys
import unicodedata

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
ROOT = BENCH.parent
sys.path[:0] = [str(BENCH), str(BENCH / "advice08")]
from transfer_eval import digest, read, require  # noqa: E402
import audit  # noqa: E402
from run import commitment  # noqa: E402
from scoring import score  # noqa: E402

PROTOCOL = "eecf9e82f8574df480d4bb42e55be0ca0da28c9034fd1405588847b93aeac374"
ERRATUM = "546b89100eeafe58a3bf7919019c938092a7ae9cd60da3dbd5f508c7bad35289"


def normalized(value):
    text = unicodedata.normalize("NFKC", value).casefold()
    return sha256("".join(c for c in text if c.isalnum()).encode()).hexdigest()


def preflight(spec, manifest, strict):
    require(digest(HERE / "preflight.json") == ERRATUM, "Preflight record changed")
    item = read(HERE / "preflight.json")
    previous = manifest["review"]
    require(audit.method_hash(previous) == manifest["reviewMethod"] ==
            spec["advice"] == item["originalMethod"], "Initial comparison changed")
    source = ROOT / item["file"]
    require(digest(source) == item["correctedSha256"], "Corrected code changed")
    current = source.read_bytes()
    fix = item["replacement"].encode()
    require(current.count(fix) == 1, "Unexpected correction")
    old = current.replace(fix, item["original"].encode())
    require(sha256(old).hexdigest() == item["originalSha256"] == previous[item["file"]],
            "Unexpected second correction")
    final = {**previous, item["file"]: item["correctedSha256"]}
    method = audit.method_hash(final)
    require(method == item["correctedMethod"] == (BENCH / "advice08/method.sha256").read_text("ascii").strip(),
            "Method mismatch")
    for name in audit.METHOD:
        require(digest(BENCH / "advice08" / name) == final["benchmarks/advice08/" + name],
                "Method source changed " + name)
    if strict:
        # Later corrections can coexist with the measured candidate. An extra
        # source file is never automatically compiled into an old comparison.
        files = {**manifest["sources"]["candidate"], **final}
        for key, fingerprint in files.items():
            archived = HERE / "pinned" / (Path(key).name + ".txt")
            selected = archived if archived.exists() else ROOT / key
            require(digest(selected) == fingerprint, "Missing recorded source " + key)
    for units in (64, 80, 120, 256):
        for sample in ("x" * units, "界" * units, "\U0001f9ed" * (units // 2)):
            audit.line(sample, units)
            for invalid in (sample + "x", "a\nb", "a\u202eb"):
                try:
                    audit.line(invalid, units)
                except ValueError:
                    continue
                raise ValueError("Invalid or over-limit input accepted")
    return final


def verify(key, spec, history):
    folder = HERE / key
    rows, cases, second = [read(folder / (name + ".json")) for name in ("masked", "cases", "ratings")]
    world_ids = {w["id"] for w in read(folder / "worlds.json")}
    require(len(rows) == len(cases) == len(second) == spec["n"], "Incomplete panel " + key)
    require(len(world_ids) == spec["worlds"] and {r[0] for r in rows} == world_ids, "Missing world " + key)
    require(dict(Counter(r[1] for r in rows)) == spec["language"], "Language counts " + key)
    width = 4 if key == "D" else 3
    require([c[:width] for c in cases] == rows, "Label leakage or reordering in " + key)
    agree = sum(c[width:-1] == s for c, s in zip(cases, second))
    require(agree == len(rows), "Adjudication changed " + key)
    keys = {normalized(r[2]) for r in rows}
    require(len(keys) == len(rows) and not (keys & history), "Normalization overlap " + key)
    history.update(keys)
    print(f"{key} | {len(world_ids)} worlds | {len(rows)} distinct | second pass agrees on {agree}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strict", action="store_true", help="require the recorded SDK sources in this checkout")
    args = parser.parse_args()
    require(digest(HERE / "protocol.json") == PROTOCOL, "Protocol changed")
    spec = read(HERE / "protocol.json")
    require(digest(HERE / "sources.json") == spec["inventory"] and
            digest(BENCH / "transfer08/run.py") == spec["transfer"], "Frozen runner or inventory changed")
    manifest = read(HERE / "sources.json")
    # Verify that editorial corrections and the relocated history file are reversible.
    note = HERE / "presentation.json"
    require(digest(note) == "2cd54f410f90f9e4d194500141d326b5be4a09e8562c6766efde79c72a19efae",
            "Expanded history or provenance note changed")
    presentation = read(note)
    for key, checksum in manifest["panels"].items():
        path = HERE / key
        content = path.read_bytes()
        if key in presentation["substitutions"]:
            require(digest(path) == presentation["digest"][key], "Publication file changed " + key)
            for before, after in reversed(presentation["substitutions"][key]):
                require(after.encode() in content, "Missing provenance update " + key)
                content = content.replace(after.encode(), before.encode())
        require(sha256(content).hexdigest() == checksum, "Panel file changed " + key)
    index = HERE / "previous.sha256"
    require(digest(index) == spec["priorDigest"], "Overlap index changed")
    history = set(index.read_text("ascii").splitlines())
    require(len(history) == spec["priorKeys"], "Incomplete history")
    sources = preflight(spec, manifest, args.strict)
    for key in ("D", "R"):
        verify(key, spec[key], history)
    out = BENCH / "results/2026-12-14-advice08"
    expected = (BENCH / "advice08/official.sha256").read_text("ascii").strip()
    raw, checksum = commitment(out, expected)
    require(raw["sources"] == sources, "Advice sources mismatch")
    worlds, rows, _, hashes = audit.inputs(HERE / "R")
    paired = audit.verify(raw, worlds, rows, hashes, sources)
    require(all((out / name).is_file() for name in ("summary.json", "review.svg", "review.zh-CN.svg")),
            "Missing public analysis")
    score(raw, rows, worlds, paired, checksum, HERE / "R/cases.json", out)
    print("Checked the sealed source lists, normalization index and protocol correction")


if __name__ == "__main__":
    main()
