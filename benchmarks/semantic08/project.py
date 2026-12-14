"""Project advice08-v1 anonymous decisions or compare a sealed transfer to their raw BGE vectors."""

import argparse
import hashlib
from pathlib import Path

from audit import audit, check, inputs, load
from study import MANIFEST, WEIGHTS, input_hashes, inspect, save, sha


def project_offer(record, item_count):
    # CandidateIds can retain a private scope on a direct preview. Only the offers that
    # passed advice08's Scene.Eligible were actually submitted to the BGE baseline.
    scope, host = record["scope"], record["grammar"]
    check(isinstance(scope, list) and all(type(i) is int and 0 <= i < item_count for i in scope)
          and len(scope) == len(set(scope)), "Invalid anonymous scope")
    eligible = host["route"] == "clarify" and host["reason"] in ("ambiguous", "no_target") and len(scope) >= 2
    check(eligible == (record["review"] is not None), "Inconsistent eligibility")
    return dict(index=record["index"], grammar=host, scope=scope if eligible else [])


def routes(panel, predictions):
    source = load(predictions)
    check(source["schema"] == "advice08-v1" and source["mode"] == "capture", "Anonymous capture required")
    settings = source["settings"]
    expected = dict(floor=7200, margin=500, threads=2, quorum=1, families=["bge"])
    check(all(settings[name] == value for name, value in expected.items()), "BGE recipe mismatch")
    for name in ("masked.json", "worlds.json"):
        check(source["inputs"][name].upper() == sha(panel / name), "Different public inputs")
    check(all(source["models"][lang].upper() == digest for lang, digest in WEIGHTS.items()), "Encoder hashes")
    manifest = "\n".join(f"{name} {size} {digest.upper()}" for name, size, digest in sorted(source["native"]))
    check(hashlib.sha256(manifest.encode()).hexdigest().upper() == MANIFEST, "Native hashes")

    turns = load(panel / "masked.json")
    sizes = {w["id"]: len(w["items"]) for w in load(panel / "worlds.json")}
    projected = []
    for run in source["runs"]:
        for record in run["rows"]:
            index = record["index"]
            check(type(index) is int and 0 <= index < len(turns), "Row index")
            world, lang, _ = turns[index]
            check(lang == run["lang"] and world in sizes, "Language or world mismatch")
            projected.append(project_offer(record, sizes[world]))
    projected.sort(key=lambda row: row["index"])
    check([r["index"] for r in projected] == list(range(len(turns))), "Projection coverage")
    return projected, source["method"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--panel", type=Path, required=True)
    parser.add_argument("--predictions", type=Path, required=True)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--out", type=Path, metavar="NEW_INPUT_DIR")
    action.add_argument("--verify", type=Path, metavar="SEALED_CAPTURE_DIR")
    options = parser.parse_args()
    panel, predictions = options.panel, options.predictions
    original = input_hashes(panel, predictions)
    projected, method = routes(panel, predictions)
    metadata = dict(anonymous=original, adviceMethod=method)
    if options.out:
        destination = options.out
        destination.mkdir(parents=True, exist_ok=False)
        for name in ("worlds.json", "masked.json"):
            with (destination / name).open("xb") as file:
                file.write((panel / name).read_bytes())
        save(destination / "routes.json", projected)
        check(input_hashes(destination, predictions) == original == input_hashes(panel, predictions),
              "Inputs changed during projection")
        inputs(destination, None)
        save(destination / "projection.json", metadata)
        print("Projected", len(projected), "rows. Routes SHA-256", sha(destination / "routes.json"))
    else:
        check(load(panel / "routes.json") == projected and load(panel / "projection.json") == metadata,
              "Projection does not match its anonymous capture")
        # This comparison never opens a key, even if one was already joined by a separate command.
        inspect(argparse.Namespace(score=False, check=False), panel, None, options.verify)
        rows, batches = inputs(panel, None)
        audit(load(options.verify / "raw.json"), rows, batches, predictions)
        print("Verified", sum(bool(row.candidates) for row in rows), "raw BGE score vectors and choices")


if __name__ == "__main__":
    main()
