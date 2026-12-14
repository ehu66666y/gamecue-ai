"""Offline scorer. Every row must exist in order. Numbers are integer microseconds."""
import hashlib
import json
import re
from collections import Counter

import cases
from capture import CS, GD, HERE, HOSTS, ROOT, file_hash

ACTOR_TEXT = {"mask", "next", "reason", "dir", "next_signal", "dir_signal"}
RAW = [f"{host}.{kind}.tsv" for host in HOSTS for kind in ("actors", "batches")]
THRESHOLD = 60


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=2, sort_keys=True) + "\n").encode()


def sources():
    paths = [*CS, *GD, *(HERE / p for p in ("cases.py", "Probe.cs", "probe.gd", "capture.py",
                                            "audit.py", "chart.py", "run.py", "test_audit.py"))]
    return {p.relative_to(ROOT).as_posix(): file_hash(p) for p in paths}


def specification(seed, actors, warm, inputs, oracle):
    return {"name": "senses-08-gallery-v1", "seed": seed, "actors": actors,
            "rings": cases.RINGS, "objectsPerRing": cases.SLOTS, "observations": len(oracle),
            "actorsPerBatch": cases.GROUP, "warmupGroups": warm, "memorySlots": 8, "memoryTicks": 12,
            "scenes": list(cases.SCENES), "arcWidths": list(cases.WIDTHS),
            "actorColumns": cases.ACTOR_HEADER, "batchColumns": cases.BATCH_HEADER,
            "require": {"exactEachHost": len(oracle), "exactAgreement": len(oracle), "wrongIdentities": 0,
                        "falseVisible": 0, "missed": 0, "leaks": 0, "staleAccepted": 0},
            "timing": {"quantile": "nearest-rank", "unit": "us", "referenceHz": THRESHOLD},
            "sources": sources(), "inputs": {k: digest(v) for k, v in inputs.items()},
            "oracle": digest(cases.encode_rows(oracle))}


def rows(data, header, length):
    lines = data.decode("ascii").split("\n")
    require(len(lines) == length + 2 and not lines[-1] and lines[0] == "\t".join(header),
            "Incorrect row count, header or line ending")
    result = []
    for line in lines[1:-1]:
        fields = line.split("\t")
        row = []
        for key, field in zip(header, fields, strict=True):
            if key in ACTOR_TEXT:
                pattern = r"(?:-|[0-9a-f]{64})" if key == "mask" else r"[a-z_]{1,32}"
                require(re.fullmatch(pattern, field), f"Invalid {key}")
                row.append(field)
            else:
                require(re.fullmatch(r"0|[1-9][0-9]{0,8}", field), f"Invalid {key}")
                row.append(int(field))
        result.append(tuple(row))
    return result


def quantiles(samples):
    ordered = sorted(samples)
    return {str(p): ordered[(p * len(ordered) - 1) // 100] for p in (50, 95, 100)}


def mask(text):
    return 0 if text == "-" else int.from_bytes(bytes.fromhex(text), "little")


def score_host(observed, batches, oracle):
    metrics = Counter()
    errors = []
    timings = [[] for _ in cases.SCENES]
    for i, (got, want) in enumerate(zip(observed, oracle, strict=True)):
        step, actor = want[:2]
        require(got[:2] == (step, actor), "Missing, duplicated or reordered actor")
        if i % cases.GROUP == 0:
            block = batches[i // cases.GROUP]
            require(block[:3] == (step, actor, cases.GROUP), "Missing or misaligned timing batch")
            require(sum(block[3:6]) == block[6] and block[6] > 0, "Inconsistent elapsed time")
            timings[step].append(block[3:])
        actual, target = mask(got[9]), mask(want[9])
        require(got[8] == actual.bit_count() or got[10] > 0, "Inconsistent item count")
        require(all(got[k] <= 1 for k in (5, 6, 7, 18)), "Invalid Boolean")
        metrics["observations"] += 1
        metrics["exact"] += got == want
        metrics["expectedVisible"] += target.bit_count()
        metrics["reportedVisible"] += got[8]
        metrics["falseVisible"] += (actual & ~target).bit_count()
        metrics["missed"] += (target & ~actual).bit_count()
        metrics["wrongIdentities"] += got[10]
        metrics["leaks"] += got[22]
        metrics["signalAdviceErrors"] += got[18:22] != want[18:22]
        metrics["priorCurrentErrors"] += got[7] != want[7]
        if step in cases.REJECT:
            metrics["invalidInputs"] += 1
            metrics["staleAccepted"] += any((got[5], got[6], got[8], got[11] != "abstain", got[18]))
        if step in (6, 7, 12, 13):
            metrics["occludedOrRevoked"] += want[2] - want[3]
            metrics["occludedOrRevokedReturned"] += (actual & ~target).bit_count()
        if step == 18:
            metrics["failedRefreshes"] += 1
            metrics["survivingRefreshProofs"] += got[7]
        if step == 22:
            metrics["oldEpochs"] += 1
            metrics["oldEpochsRejected"] += got[5] == 0 and got[12] == "scope"
        if got != want and len(errors) < 3:
            errors.append((step, actor, [k for k, x, y in zip(cases.ACTOR_HEADER, got, want, strict=True) if x != y]))
    profile = {}
    for name, records in zip(cases.SCENES, timings, strict=True):
        profile[name] = {"n": len(records),
                         "overFrame": sum(row[-1] * THRESHOLD > 1000000 for row in records),
                         **{field: quantiles(row[i] for row in records)
                            for i, field in enumerate(cases.BATCH_HEADER[3:])}}
    metrics["failures"] = metrics["observations"] - metrics["exact"]
    return {"counts": dict(metrics), "timings": profile, "firstDifferences": errors}


def score(data, oracle):
    require(set(data) == set(RAW), "Unexpected capture files")
    hosts, observed = {}, []
    for name in HOSTS:
        actors = rows(data[name + ".actors.tsv"], cases.ACTOR_HEADER, len(oracle))
        batches = rows(data[name + ".batches.tsv"], cases.BATCH_HEADER, len(oracle) // cases.GROUP)
        hosts[name] = score_host(actors, batches, oracle)
        observed.append(actors)
    same = sum(len(set(row)) == 1 for row in zip(*observed, strict=True))
    return {"hosts": hosts, "same": same, "disagreements": len(oracle) - same}


def require_success(report):
    for name, host in report["hosts"].items():
        require(host["counts"]["failures"] == 0, f"{name} differs from oracle: {host['firstDifferences']}")
    require(report["disagreements"] == 0, "Cross-runtime disagreement")
