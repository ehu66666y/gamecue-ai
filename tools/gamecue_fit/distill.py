"""Distill reviewed class probabilities into standard GameCue int8 heads on CPU."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from data import load_spec, save
from fit import make_profile, vector_request
from train import calibrate, normalized


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def read_json(path):
    def unique(pairs):
        result = dict(pairs)
        require(len(result) == len(pairs), "Duplicate JSON keys")
        return result

    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)


def fingerprint(value):
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def teacher_request(environment, tasks):
    """Bind a teacher to this exact training batch, excluding desired answers and paths."""
    body = {"schema": 1, "environment": environment, "tasks": {}}
    for key, task in tasks.items():
        body["tasks"][key] = {
            "kind": task["kind"], "labels": task["keys"],
            "cases": [{k: row[k] for k in ("id", "language", "input")} for row in task["splits"]["train"]],
        }
    return {**body, "batchSha256": fingerprint(body)}


def teacher_rows(request, response):
    require(isinstance(response, dict) and response.get("schema") == 1 and
            response.get("batchSha256") == request["batchSha256"], "Wrong teacher batch")
    require(response.get("reviewed") is True, "Review the teacher outputs before fitting")
    records = response["probabilities"]
    require(isinstance(records, dict) and records.keys() == request["tasks"].keys(), "Wrong teacher tasks")
    result = {}
    for task_id, task in request["tasks"].items():
        rows = records[task_id]
        require(isinstance(rows, dict) and rows.keys() == {r["id"] for r in task["cases"]},
                "Missing or unexpected teacher IDs")
        result[task_id] = []
        for case in task["cases"]:
            row = rows[case["id"]]
            require(isinstance(row, dict) and row.keys() == set(task["labels"]), "Wrong teacher vocabulary")
            probs = [row[key] for key in task["labels"]]
            require(all(type(p) in (int, float) and 0 <= p <= 1 for p in probs)
                    and abs(math.fsum(probs) - 1) <= 1e-6, "Expected a probability distribution")
            result[task_id].append(probs)
    return result


def feature_map(batch, response):
    require(response["schema"] == 1 and batch["batchSha256"] == response["batchSha256"], "Wrong vector batch")
    require(re.fullmatch("[0-9a-f]{64}", response["modelSha256"]), "Invalid encoder fingerprint")
    cost = response["p95Us"]
    require(type(cost) is int and 0 < cost < 100_000_000, "Invalid encoder timing")
    vectors = response["vectors"]
    require(isinstance(vectors, list) and len(vectors) == len(batch["inputs"]), "Wrong vector count")
    width = len(vectors[0])
    require(1 <= width <= 2048 and all(isinstance(row, list) and len(row) == width and
            all(type(x) in (int, float) and math.isfinite(x) for x in row) for row in vectors),
            "Expected finite, fixed width vectors")
    return {phrase: normalized(row) for phrase, row in zip(batch["inputs"], vectors, strict=True)}


def neighborhood(vectors, labels, classes):
    """A local leave-one-out teacher. Never use validation points as neighbors."""
    require(len(vectors) <= 2048, "For larger tasks supply reviewed probabilities or use --mix 0")
    result = []
    for i, vector in enumerate(vectors):
        nearest = sorted(((sum(map(float.__mul__, vector, other)), j)
                          for j, other in enumerate(vectors) if i != j), reverse=True)[:7]
        votes = [0.0] * classes
        for similarity, j in nearest:
            votes[labels[j]] += math.exp((similarity - nearest[0][0]) / 0.05)
        result.append([v / sum(votes) for v in votes])
    return result


def head(vectors, targets):
    # Minimize probability-weighted squared distances. Expanding a squared
    # distance gives a linear score with a shared, removable input norm term.
    weights, scales, bias = [], [], []
    for column in zip(*targets, strict=True):
        mass = math.fsum(column)
        require(mass > 0, "Empty class")
        center = [math.fsum(a * b for a, b in zip(column, values)) / mass
                  for values in zip(*vectors, strict=True)]
        step = max(1e-9, max(map(abs, center))) / 127
        quantized = [round(v / step) for v in center]
        scales.append(step / 0.035)
        weights.append(quantized)
        bias.append(-0.5 * math.fsum((w * step) ** 2 for w in quantized) / 0.035)
    return {"weights": weights, "scale": scales, "bias": bias}


def student(vectors, labels, classes, soft, mix):
    require(type(mix) in (int, float) and 0 <= mix <= 0.5, "Teacher weight must be in [0, 0.5]")
    if mix == 0:
        soft = [[0.0] * classes] * len(labels)
    elif soft is None:
        soft = neighborhood(vectors, labels, classes)
    targets = [[(1 - mix) * (j == label) + mix * p for j, p in enumerate(row)]
               for label, row in zip(labels, soft, strict=True)]
    positive = [i for i, label in enumerate(labels) if label != 0]
    # A proposed action from a teacher cannot move a fallback into target training.
    return {
        "direct": head(vectors, targets),
        "gate": head(vectors, [[row[0], sum(row[1:])] for row in targets]),
        "target": head([vectors[i] for i in positive], [targets[i][1:] for i in positive]),
    }


def fit_one(tasks, batch, vectors, soft=None, mix=0.25):
    features = feature_map(batch, vectors)
    heads = {}
    meta = {"sha256": vectors["modelSha256"], "nativeP95Us": vectors["p95Us"], "tasks": {}}
    for key, task in tasks.items():
        keys = task["keys"]
        rows = task["splits"]["train"]
        x = [features[row["input"]] for row in rows]
        y = [keys.index(row["expected"]) for row in rows]
        heads[key] = student(x, y, len(keys), soft[key] if soft is not None else None, mix)
        validation = {}
        for lang in task["contexts"]:
            cases = [(features[r["input"]], r["expected"]) for r in task["splits"]["validation"]
                     if r["language"] == lang]
            validation[lang] = calibrate(heads[key], keys, cases)
        meta["tasks"][key] = {"validation": validation}
    return None, heads, None, meta


def command():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("teacher-request", "fit"))
    cli.add_argument("--spec", type=Path, required=True)
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--vectors", type=Path, action="append", default=[])
    cli.add_argument("--teacher", type=Path)
    cli.add_argument("--mix", type=float, default=0.25)
    args = cli.parse_args()
    environment, tasks = load_spec(args.spec)
    request = teacher_request(environment, tasks)
    if args.action == "teacher-request":
        require(not args.vectors and not args.teacher, "Request does not accept responses")
        save(args.out, request)
        return {"batchSha256": request["batchSha256"]}
    require(1 <= len(args.vectors) <= 5, "Supply 1-5 encoder batches")
    soft = teacher_rows(request, read_json(args.teacher)) if args.teacher else None
    batch = vector_request(tasks)
    selected = [fit_one(tasks, batch, read_json(p), soft, args.mix) for p in args.vectors]
    profile = make_profile(tasks, environment, selected)
    save(args.out, profile)
    teacher = "hard-only" if not args.mix else ("reviewed" if soft else "neighbors")
    return {"models": profile["models"], "teacher": teacher, "mix": args.mix,
            "evaluation": "validation calibrated, host replay required"}


if __name__ == "__main__":
    try:
        print(json.dumps({"ok": True, **command()}))
    except (KeyError, TypeError, ValueError, OSError, IndexError, OverflowError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}))
        sys.exit(2)
