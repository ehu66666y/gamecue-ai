"""Recompute agreement from the sealed independent annotations. No game imports."""
from collections import Counter
from fractions import Fraction
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "accepted.json"
SEAL = "2846549f681eb4c577d89fed44a19470dae82daf84181b3e0869b8f4ecffa600"


def verify(ok, msg):
    if not ok:
        raise ValueError(msg)


def stats(rows):
    size = len(rows)
    hits = sum(r["author"] == r["independent"] for r in rows)
    doubt = sum(r["ambiguous"] for r in rows)
    uncertain_misses = sum(r["ambiguous"] and r["author"] != r["independent"] for r in rows)
    left = Counter(r["author"] for r in rows)
    right = Counter(r["independent"] for r in rows)
    observed = Fraction(hits, size)
    expected = Fraction(sum(n * right[k] for k, n in left.items()), size * size)
    kappa = (observed - expected) / (1 - expected)
    misses = size - hits
    return dict(n=size, matched=hits, agreement=float(observed), cohen_kappa=float(kappa),
                disagreements=misses, ambiguous=doubt, ambiguous_disagreements=uncertain_misses,
                disagreement_or_ambiguous=misses + doubt - uncertain_misses,
                max_score_shift_if_rescored_pp=100 * misses / size,
                max_score_shift_if_all_doubt_changed_pp=100 * doubt / size,
                max_score_shift_union_pp=100 * (misses + doubt - uncertain_misses) / size)


def persist(name, obj):
    data = (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    dst = HERE / name
    verify(dst.read_bytes() == data, "Audit evidence disagrees with recalculation")


def main():
    source = SOURCE.read_bytes()
    raw = (HERE / "independent.json").read_bytes()
    verify(hashlib.sha256(raw).hexdigest() == SEAL, "Independent annotation file changed")
    verify((HERE / "independent.sha256").read_text("ascii").split() == [SEAL, "independent.json"], "Seal mismatch")
    annotations = json.loads(raw)
    verify(hashlib.sha256(source).hexdigest() == annotations["accepted_sha256"], "Source file changed")
    original = json.loads(source)
    blind = [[i, row[0], row[1], row[3]] for i, row in enumerate(original, 1)]
    replay = json.dumps(blind, ensure_ascii=False, separators=(",", ":")).encode()
    verify(hashlib.sha256(replay).hexdigest() == annotations["input_sha256"], "Input order changed")
    marked = annotations["entries"]
    verify(len(original) == len(marked) == 320, "Missing labels")
    rows = []
    for idx, (item, mark) in enumerate(zip(original, marked), 1):
        verify(mark["index"] == idx, "Mismatched position")
        rows.append(dict(index=idx, language=item[0], author=item[2], independent=mark["label"],
                         ambiguous=mark["ambiguous"], underdetermined=mark["underdetermined"],
                         agreed=item[2] == mark["label"]))
    verify(Counter(r["language"] for r in rows) == {"zh":160, "en":160}, "Language counts changed")
    report = {"overall":stats(rows)}
    for lang in ("zh", "en"):
        report[lang] = stats([r for r in rows if r["language"] == lang])
    persist("comparison.json", rows)
    persist("summary.json", {
        "source_sha256":annotations["accepted_sha256"],
        "sealed_annotation_sha256":SEAL,
        "definition":"Nominal, unweighted Cohen kappa with empirical margins. Disagreement is not by itself proof of a mislabel. Ambiguous means more than one plausible label to the auditor.",
        "bounds":"Maximum absolute change in any fixed system's exact-match accuracy, in percentage points, if the author labels are replaced by the independent ones, all ambiguous items are changed, or both sets are changed. No model predictions were accessed.",
        "metrics":report
    })
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
