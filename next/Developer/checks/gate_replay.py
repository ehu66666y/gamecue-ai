"""Check the public gate capture offline. Only --recreate runs the local encoder."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
from itertools import product
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import time


EVIDENCE = "18c668d9b74afbc78d57002718971d95876df31468fde6b7d47418d1403fc7e7"
TASK = "yard.gate"
LABELS = ["rest", "approach"]


class Mismatch(ValueError):
    pass


def check(ok, reason):
    if not ok:
        raise Mismatch(reason)


def fingerprint(value):
    data = json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(",", ":"))
    return sha256(data.encode()).hexdigest()


def score(pairs):
    wrong = sum(a != b for a, b in pairs)
    active = sum(a != b and a != 0 for a, b in pairs)
    return dict(n=len(pairs), wrong=wrong, wrongActive=active, loss=wrong + 4 * active)


def audit_results(doc, src):
    gate = {k[5:-5]: json.loads(v) for k, v in src.items() if k.startswith("gate/")}
    spec, = gate["recipe"]["tasks"]
    train, calibration, validation = (sorted(gate[k], key=lambda r: r["id"])
                                      for k in ("train", "calibration", "validation"))
    langs = sorted(spec["sources"])
    backend = {k: doc["backend"][k] for k in ("editor", "runtime")}
    backend.update(driver=doc["inputs"]["encoder_driver.gd"], adapter=doc["inputs"]["encoder_host.py"])
    # Six binary decisions have only 64 possible sequences. Match the encoder's
    # published choices digest in language order, then row ID order within language.
    sequences = {fingerprint(bits): bits for bits in product(range(2), repeat=len(validation))}
    predictions = {}
    for k, row in doc["layouts"].items():
        report = row["validation"]
        bits = iter(sequences[report["choices"]])
        base = fingerprint([row["source"], backend, row["prefix"], doc["threads"], "l2-f64-v1"])
        space = fingerprint([base, {key: row[key] for key in ("dimension", "pooling")}])
        head = fingerprint([doc["inputs"]["encoder_head.py"], space, TASK, spec["kind"], LABELS, train])
        pairs, groups = [], {}
        for lang in langs:
            examples = [r for r in calibration if r["language"] == lang]
            halt = gate[spec["sources"][lang][:-5]]["haltOn"]
            key = fingerprint([head, lang, examples, halt, spec["block"][lang]])
            check(key == row["calibration"][TASK][lang]["key"], k + " calibration key")
            batch = []
            for case in validation:
                if case["language"] == lang:
                    index = next(bits)
                    predictions[k, lang, case["input"]] = LABELS[index]
                    batch.append((index, LABELS.index(case["expected"])))
            pairs.extend(batch)
            groups[lang] = score(batch)
        expected = dict(**score(pairs), tasks={TASK: groups}, cases=fingerprint({TASK: validation}),
                        choices=report["choices"])
        check(expected == report, k + " validation")

    for trial in doc["trials"]:
        k, lang, line = trial["k"], trial["lang"], trial["line"]
        if any(w.casefold() in line.casefold() for w in spec["block"][lang]):
            suggestion, reason = "rest", "halted"
        else:
            suggestion = predictions[k, lang, line]
            reason = "ok" if suggestion == "approach" else "lowConfidence"
        check(trial["prediction"] == dict(suggestion=suggestion, reason=reason), k + " prediction")

    seen = set()
    size = len({r["input"] for r in train + calibration + validation})
    for phase in doc["fits"]:
        for event in phase["models"]:
            k = event["k"]
            hit = k in seen
            task = [] if hit else [TASK]
            check(event == dict(k=k, status="reused" if hit else "built", trained=task,
                                calibrated=task, reused=[TASK] if hit else [], encoded=0 if hit else size,
                                vectorHits=size if hit else 0), k + " cache activity")
            check(phase["tools"] or hit, "cache miss without tools")
            seen.add(k)


def verify(raw, read):
    check(sha256(raw).hexdigest() == EVIDENCE, "gate_evidence.json changed")
    doc = json.loads(raw)
    src = {}
    for name, expected in doc["inputs"].items():
        data = read(name)
        check(sha256(data).hexdigest() == expected, "changed autofit/" + name)
        src[name] = data
    audit_results(doc, src)
    return doc, src


def expected_fit(doc, event):
    model = dict(doc["layouts"][event["k"]])
    del model["file"]
    model.update({k: v for k, v in event.items() if k != "k"})
    model["artifact"] = "artifacts/" + model["seal"] + ".json"
    return model


def local(path):
    check(not str(path).startswith(("\\\\", "//")) and ":" not in str(path)[len(path.drive):],
          "local paths only")
    path = path.absolute()
    check(".." not in path.parts and not path.drive.startswith("\\\\"), "use direct local paths")
    if os.name == "nt":
        import ctypes
        check(ctypes.windll.kernel32.GetDriveTypeW(path.anchor) in (2, 3), "local disk required")
    for part in [*reversed(path.parents), path]:
        info = part.lstat()
        check(not stat.S_ISLNK(info.st_mode) and
              not getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT,
              "linked path")
    return path


def stage_models(layouts, folder, dest):
    # Copy only the five named inputs. Finish checking all private copies before
    # launching anything, even though a halted predict would skip the GGUF read.
    dest.mkdir()
    paths = {}
    for k, model in layouts.items():
        path = local(folder / model["file"])
        check(path.is_file() and path.stat().st_size <= 300 * 1024**2, k + " invalid file")
        paths[k] = dest / model["file"]
        digest = sha256()
        with path.open("rb") as source, paths[k].open("xb") as copy:
            while block := source.read(1024**2):
                digest.update(block)
                copy.write(block)
        check(digest.hexdigest() == model["source"], k + " changed GGUF SHA-256")
    return paths


def invoke(work, args, label):
    cmd = [sys.executable, "-X", "utf8", "-I", "-B", "-S", work / "encoder.py", *args]
    start = time.perf_counter()
    run = subprocess.run(cmd, cwd=work, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL, timeout=900,
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    print(f"{label}  {(time.perf_counter() - start) * 1000:.0f} ms", flush=True)
    check(run.stdout, label + " encoder failed")
    data = json.loads(run.stdout)
    if run.returncode:
        failures = [m["error"] for m in data.get("models", []) if "error" in m]
        raise Mismatch(label + " " + (", ".join(failures) or data.get("error", "failed")))
    return data


def repeat(doc, work, paths, tools):
    state = work / "state"
    profiles = work / "profiles.json"
    profiles.write_text(json.dumps(doc["profiles"]), encoding="utf-8")
    for phase in doc["fits"]:
        args = ["fit", "--state", state, "--recipe", work / "gate/recipe.json", "--profiles", profiles]
        for event in phase["models"]:
            args.extend(["--source", paths[event["k"]]])
        if phase["tools"]:
            args.extend(tools)
        result = invoke(work, args, phase["phase"])
        check(result["version"] == 1, "changed report version")
        for event, actual in zip(phase["models"], result["models"], strict=True):
            expected = expected_fit(doc, event)
            for field, value in expected.items():
                check(actual.get(field) == value, event["k"] + " changed " + field)
            check(actual == expected, "unexpected report fields")
            payload = (state / expected["artifact"]).read_bytes()
            check(sha256(payload).hexdigest() == expected["seal"], event["k"] + " artifact mismatch")
    for trial in doc["trials"]:
        k = trial["k"]
        seal = doc["layouts"][k]["seal"]
        args = ["predict", "--source", paths[k], "--artifact", state / "artifacts" / (seal + ".json"),
                "--seal", seal, "--task", TASK, "--language", trial["lang"], "--text", trial["line"], *tools]
        label = " ".join((k, trial["lang"], trial["prediction"]["reason"]))
        check(invoke(work, args, label) == trial["prediction"], label + " prediction mismatch")


def recreate(doc, src, args):
    check(os.name == "nt" and sys.maxsize > 2**32, "Windows x64 required")
    models, engine, runtime = map(local, (args.models, args.engine, args.runtime))
    check(models.is_dir() and engine.is_file() and runtime.is_dir(), "invalid local inputs")
    check(models not in (engine.parent, runtime), "keep tools separate from models")
    with tempfile.TemporaryDirectory(dir=local(Path(tempfile.gettempdir()))) as tmp:
        work = Path(tmp)
        paths = stage_models(doc["layouts"], models, work / "models")
        (work / "gate").mkdir()
        for name, data in src.items():
            (work / name).write_bytes(data)
        repeat(doc, work, paths, ["--engine", engine, "--runtime", runtime])


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--recreate", action="store_true")
    for name in ("models", "engine", "runtime"):
        parser.add_argument("--" + name, type=Path)
    args = parser.parse_args()
    options = (args.models, args.engine, args.runtime)
    if (args.recreate and not all(options)) or (not args.recreate and any(options)):
        parser.error("use --recreate, --models, --engine and --runtime together")
    here = Path(__file__).resolve().parent
    doc, src = verify((here / "gate_evidence.json").read_bytes(),
                      lambda name: (here.parent / "autofit" / name).read_bytes())
    print("Offline capture verified. Command wall times from the recording.")
    for phase in doc["fits"]:
        items = phase["models"]
        print(phase["phase"], int(phase["ms"]), "ms | encoded", sum(m["encoded"] for m in items),
              "| vector hits", sum(m["vectorHits"] for m in items))
    for k, model in doc["layouts"].items():
        v = model["validation"]
        print(k, f'{v["n"] - v["wrong"]}/{v["n"]} validation | wrong active', v["wrongActive"])
    print("Separate calls", dict(Counter(t["prediction"]["reason"] for t in doc["trials"])), flush=True)
    if args.recreate:
        recreate(doc, src, args)
        print("Recreated all fits, artifact seals and calls. Timings are informational.")


if __name__ == "__main__":
    try:
        main()
    except Mismatch as exc:
        sys.exit("Gate check failed: " + str(exc))
    except (ValueError, OSError, KeyError, TypeError, subprocess.TimeoutExpired) as exc:
        sys.exit("Gate check failed: " + type(exc).__name__)
