"""Repeat offline encoder cache experiments with four pinned inputs. No downloads."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time

DEV = {
    "bge-small-zh-v1.5-f16.gguf": "ab9b81d9cd329c712eee379cf0068eabe6a5e2a01d0def61535eba9384085e2c",
    "bge-small-en-v1.5-f16.gguf": "f0b2fef971e8366438bfd2d9aefea1b0115919389448806d290237f638bae999",
    "nomic-embed-text-v1.5.f16.gguf": "f7af6f66802f4df86eda10fe9bbcfc75c39562bed48ef6ace719a251cf1c2fdb",
}
TRANSFER = {
    "Qwen3-Embedding-0.6B-f16.gguf": "421a27e58d165478cc7acb984a688c2aa41404968b0203e7cd743ece44c54340"
}
FILES = ("recipe.json", "train.json", "calibration.json", "validation.json", "gate.en.json", "gate.zh.json")


def check(ok, why):
    if not ok:
        raise ValueError(why)


def stamp(file):
    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write(path, data):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(data, stream, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")


def run(dev, models, tools, scratch, record, group, expected):
    source = scratch / group
    source.mkdir()
    inbox = source / "Models"
    inbox.mkdir()
    private = source / "state"
    book = source / "gate"
    book.mkdir()
    for file in FILES:
        shutil.copyfile(dev / "autofit/gate" / file, book / file)
    for name, digest in expected.items():
        file = models / name
        check(file.is_file() and not file.is_symlink() and file.resolve() == file, name)
        shutil.copyfile(file, inbox / name)
        check(stamp(inbox / name) == digest, "Unexpected input " + name)
    commands = []
    reports = record / group
    reports.mkdir()

    def invoke(label, mode="", recipe=book, status="planned"):
        args = [sys.executable, "-I", "-X", "utf8", "-B", "-S", str(dev / "swap.py"),
                "--json", "--precision", "auto", "--threads", "2", "--tools", str(tools),
                "--models", str(inbox), "--state", str(private)]
        if mode:
            args.append("--" + mode)
        if mode != "verify":
            args.extend(("--recipe", str(recipe / "recipe.json")))
        start = time.perf_counter_ns()
        cmd = subprocess.run(args, cwd=dev, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=900)
        elapsed = (time.perf_counter_ns() - start) / 1e6
        if cmd.returncode:
            (source / (label + ".log")).write_bytes(cmd.stdout + b"\n" + cmd.stderr)
            raise RuntimeError(f"{group}/{label} failed. Inspect the private scratch log.")
        data = json.loads(cmd.stdout)
        check(data["status"] == status and data["network"] is False and
              data["fullTraining"] is False and data["qualifiedForRelease"] is False, label)
        rows = data["decisions"].get("encoder", [])
        if mode != "verify":
            check(sorted(t["input"] for t in rows) == sorted(expected.values()), label)
        if mode != "apply":
            check(data["activeChanged"] is False, label)
        for root in (scratch, tools, dev, models):
            check(root.as_posix().casefold() not in cmd.stdout.decode().replace("\\", "/").casefold(),
                  "Private path in report")
        write(reports / (label + ".json"), data)
        commands.append({"step": label, "wallMs": round(elapsed, 3), "sha256": stamp(reports / (label + ".json"))})
        print(group, label, round(elapsed), "ms", [x["decision"] for x in rows], flush=True)
        return data, rows

    _, plan = invoke("01-plan")
    check(not private.exists() and all(x["conversion"]["decision"] == "quantize" for x in plan),
          "Cold plan wrote to disk or skipped quantization")
    cached, built = invoke("02-cache", "cache-only", status="cached")
    check(not (private / "active.json").exists() and all(
        x["encoded"] == 20 and x["conversion"]["target"] == "Q8_0" and x["conversion"]["produced"]
        and x["trained"] == ["yard.gate"] and x["calibrated"] == ["yard.gate"]
        and x["validation"]["n"] == 6 for x in built), "Incomplete cold build")
    _, warm = invoke("03-warm-plan")
    check(all(x["decision"] == "reuse" and x["developmentVectors"]["missing"] == 0
              and x["validation"]["hits"] == 6 for x in warm), "Warm plan missed")
    receipt, active = invoke("04-apply", "apply", status="ready")
    check(receipt["activeChanged"] and (private / "active.json").exists(), "No pointer")
    verified, _ = invoke("05-verify", "verify", status="verified")
    # Rename copies only. Model identity must be independent of paths.
    for i, file in enumerate(expected):
        (inbox / file).rename(inbox / f"anonymous-{i}.gguf")
    repeated, again = invoke("06-rename", "apply", status="ready")
    check(not repeated["activeChanged"] and len({x["digest"] for x in
          (cached, receipt, verified, repeated)}) == 1, "Changed identity after a rename")
    for row in active + again:
        check(not row["trained"] and not row["calibrated"] and row["encoded"] == 0
              and row["vectorHits"] == 20 and row["exportReused"] and row["checkRan"], "Unnecessary work")
    # Change only one split at a time. Each branch starts from the same recipe and cache.
    for i, (split, text) in enumerate([
        ("validation", "Head to the yard entrance, please."),
        ("calibration", "Please walk up to that gate."),
        ("train", "Walk right up to the yard gate.")]):
        alternate = source / split
        alternate.mkdir()
        for name in FILES:
            if name == split + ".json":
                data = json.loads((book / name).read_bytes())
                check(data[0]["expected"] == "approach" and data[0]["language"] == "en", name)
                data[0]["input"] = text
                write(alternate / name, data)
            else:
                shutil.copyfile(book / name, alternate / name)
        _, next_plan = invoke(f"{7+i*2:02d}-{split}-plan", recipe=alternate)
        _, after = invoke(f"{8+i*2:02d}-{split}-cache", "cache-only", alternate, "cached")
        for row in after:
            check(row["encoded"] == 1 and row["vectorHits"] == 19 and row["checkRan"]
                  and bool(row["trained"]) == (split == "train")
                  and bool(row["calibrated"]) == (split != "validation"), "Invalid dependency " + split)
        for row in next_plan:
            check(row["trainingRequired"] == (split == "train") and
                  row["calibrationRequired"] == (split != "validation"), "Incorrect plan " + split)
    final, _ = invoke("13-verify", "verify", status="verified")
    check(final["digest"] == verified["digest"], "Experiment changed active build")
    write(reports / "runs.json", {"inputs": expected, "steps": commands,
                                  "recipe": {k: stamp(book / k) for k in FILES}})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("developer", "tools", "models", "scratch", "out"):
        parser.add_argument("--" + option, type=Path, required=True)
    parser.add_argument("--group", choices=("development", "transfer", "both"), default="both")
    args = parser.parse_args()
    dev, tools, models = [d.resolve(strict=True) for d in (args.developer, args.tools, args.models)]
    scratch, record = [d.resolve() for d in (args.scratch, args.out)]
    for directory in [scratch, record]:
        check(not directory.exists() and all(not directory.is_relative_to(parent)
              for parent in [dev, tools, models]), "Use fresh, separate locations")
    check(not scratch.is_relative_to(record) and not record.is_relative_to(scratch), "Output overlap")
    scratch.mkdir(parents=True)
    record.mkdir(parents=True)
    for group, inputs in [("development", DEV), ("transfer", TRANSFER)]:
        if args.group in (group, "both"):
            run(dev, models, tools, scratch, record, group, inputs)
    write(record / "study.json", {"sdkManifest": stamp(dev / "SHA256SUMS.txt"),
                                  "nativeToolManifest": stamp(dev / "adaptation/tools.json"),
                                  "precision": "auto", "threads": 2, "group": args.group,
                                  "protocol": stamp(Path(__file__).resolve())})


if __name__ == "__main__":
    main()
