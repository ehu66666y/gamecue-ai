"""Recount a real_models.py recording without loading native libraries or weights."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import real_models as experiment

STEPS = ("01-plan", "02-cache", "03-warm-plan", "04-apply", "05-verify", "06-rename",
         "07-validation-plan", "08-validation-cache", "09-calibration-plan",
         "10-calibration-cache", "11-train-plan", "12-train-cache", "13-verify")
TASK = ["yard.gate"]


def require(value, why):
    if not value:
        raise ValueError(why)


def digest(file):
    return sha256(file.read_bytes()).hexdigest()


def count(group, folder, weights):
    book = json.loads((folder / "runs.json").read_bytes())
    require(book["inputs"] == weights and set(book["recipe"]) == set(experiment.FILES), "Inputs changed")
    require([x["step"] for x in book["steps"]] == list(STEPS), "Incomplete sequence")
    times, base, table = [], {}, []
    for i, step in enumerate(book["steps"], 1):
        label = step["step"]
        path = folder / (label + ".json")
        require(digest(path) == step["sha256"], label + " receipt changed")
        duration = step["wallMs"]
        require(type(duration) in (int, float) and math.isfinite(duration) and duration > 0, label)
        times.append(duration)
        data = json.loads(path.read_bytes())
        operation, status = ("verify", "verified") if i in (5, 13) else (
            ("apply", "ready") if i in (4, 6) else
            ("plan", "planned") if i % 2 else ("cache-only", "cached"))
        expected_format = "gamecue.swap.1" if operation == "plan" else "gamecue.adapt.1"
        require(data["format"] == expected_format and (data["operation"], data["status"]) == (operation, status)
                and all(data[k] is False for k in ("network", "fullTraining", "qualifiedForRelease"))
                and data["activeChanged"] is (i == 4), label + " approval boundary")
        if i == 2:
            active = data["digest"]
        if i in (4, 5, 6, 8, 13):
            require(data["digest"] == active, label + " changed identity")
        if operation == "verify":
            continue
        rows = data["decisions"]["encoder"]
        require(sorted(row["input"] for row in rows) == sorted(weights.values()), label + " inputs")
        for x in rows:
            key = x["input"]
            q = x["conversion"]
            require(q["target"] == "Q8_0" and q["produced"] is (i == 2), label + " conversion")
            if operation == "plan":
                action = {1: "inspect_after_quantization", 9: "calibrate", 11: "fit"}.get(i, "reuse")
                require(data["readOnly"] is True and x["decision"] == action, label + " plan")
                if i > 1:
                    require(x["trainingRequired"] is (i == 11) and x["calibrationRequired"] is (i >= 9)
                            and x["requiredVectors"]["missing"] == int(i >= 9), label + " invalidation")
                if i in (3, 7):
                    require(x["validation"]["hits"] == (6 if i == 3 else 5), label + " validation")
                continue
            fresh = 20 if i == 2 else int(i >= 8)
            train, calibrate = i in (2, 12), i in (2, 10, 12)
            require(x["encoded"] == fresh and x["vectorHits"] == 20 - fresh and x["checkRan"] is True
                    and x["trained"] == (TASK if train else [])
                    and x["calibrated"] == (TASK if calibrate else [])
                    and x["exportReused"] is (not calibrate), label + " selective work")
            result = x["validation"]
            by_locale = list(result["tasks"][TASK[0]].values())
            for field in ("n", "wrong", "wrongActive", "loss"):
                require(sum(a[field] for a in by_locale) == result[field], label + " inconsistent totals")
            require(result["n"] == 6 and 0 <= result["wrongActive"] <= result["wrong"] <= 6, label)
            if i == 2:
                base[key] = x
            origin = base[key]
            require((result["cases"] != origin["validation"]["cases"]) == (i == 8)
                    and x["source"] == origin["source"], label + " changed split or model")
            if i in (4, 6):
                require(result == origin["validation"] and x["seal"] == origin["seal"], label + " replay")
            table.append((group, label, key, x["dimension"], x["pooling"], fresh, x["vectorHits"],
                          int(train), int(calibrate), 6 - result["wrong"], result["wrongActive"]))
    return table, times, book["recipe"]


def report(root):
    info = json.loads((root / "study.json").read_bytes())
    require(info["group"] == "both" and info["precision"] == "auto" and info["threads"] == 2
            and info["protocol"] == digest(HERE / "real_models.py"), "Different experiment")
    rows = ["group\tstep\tinput_sha256\tdimension\tpooling\tnew_vectors\thits\tfit\tcalibrate\tcorrect_of_6\twrong_active"]
    groups = (("development", experiment.DEV), ("transfer", experiment.TRANSFER))
    times, recipe = {}, None
    for group, weights in groups:
        table, times[group], inputs = count(group, root / group, weights)
        require(recipe is None or inputs == recipe, "Recipe mismatch between groups")
        recipe = inputs
        rows.extend("\t".join(map(str, row)) for row in table)
    durations = ["step\tthree_development_ms\tone_transfer_ms"]
    durations.extend("\t".join(map(str, line)) for line in zip(STEPS, *times.values(), strict=True))
    return {"work.tsv": ("\n".join(rows) + "\n").encode(), "times.tsv": ("\n".join(durations) + "\n").encode()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study", required=True, type=Path)
    proof = parser.add_mutually_exclusive_group(required=True)
    proof.add_argument("--record", action="store_true")
    proof.add_argument("--pin")
    args = parser.parse_args()
    root = args.study.resolve(strict=True)
    files = ["study.json"] + [f"{group}/{label}.json" for group in ("development", "transfer")
                              for label in STEPS + ("runs",)]
    sheets = report(root)
    for name, data in sheets.items():
        if args.record:
            with (root / name).open("xb") as output:
                output.write(data)
        require((root / name).read_bytes() == data, "Recount differs from " + name)
    ledger = root / "SHA256SUMS.txt"
    expected = "".join(f"{digest(root / f)}  {f}\n" for f in sorted(files + list(sheets))).encode()
    if args.record:
        with ledger.open("xb") as output:
            output.write(expected)
    require((args.record or args.pin == digest(ledger)) and ledger.read_bytes() == expected, "Recording changed")
    print("Verified 26 recorded commands, four encoders and 24 sets of model decisions.", digest(ledger))


if __name__ == "__main__":
    main()
