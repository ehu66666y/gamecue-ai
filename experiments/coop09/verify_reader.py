"""Recompute H, I and J without rewriting results. Optionally rerun all three hosts."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
HOSTS = {"dotnet", "unity", "godot"}
STUDIES = (
    ("H", "routing", "pair", "routing/capture.py",
     ("--holdout", HERE/"routing/holdout/coop09-blind", "--withdraw")),
    ("I", "intent", "intent", "intent/study.py", ("--data", "i")),
    ("J", "reference", "declared", "reference/holdout/project.py", ("--data", "j")),
)
GATES = {"exact", "recall", "stops", "wrongAction", "falsePreview", "substitution", "p95"}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def run(script, *flags):
    print("Checking", script, flush=True)
    subprocess.run([sys.executable, "-I", "-B", "-S", "-X", "utf8", HERE/script, *flags],
                   cwd=ROOT, check=True, timeout=900)


def load(path):
    return json.loads(path.read_bytes())


def qualification(report, candidate):
    require(report["integrity"]["sealedCapture"] is True, "expected original capture")
    require(set(report["hosts"]) == HOSTS, "incomplete host set")
    failures = {}
    for host, card in report["hosts"].items():
        result = card.get("arms", card)[candidate]
        checks = result["tests"]
        require(set(checks) == GATES and all(type(x) is bool for x in checks.values()),
                "missing or malformed gate")
        require(result["passed"] is all(checks.values()), "inconsistent qualification")
        failures[host] = sorted(k for k, passed in checks.items() if not passed)
    return failures


def run_audit(args, work):
    model_args = []
    if args.refit or args.live:
        model = work/"speech.bin"
        run("routing/fit.py", "--out", model)
        expected = load(HERE/"reference/holdout/lock.json")["modelDigest"]
        require(sha256(model.read_bytes()).hexdigest() == expected, "A-G classifier bytes changed")
        model_args = ["--model", model]
    for label, folder, candidate, driver, inputs in STUDIES:
        path = Path(folder)/"holdout"
        capture = []
        if args.live:
            dest = work/label
            run(driver, *inputs, "--binary", model, "--engine", args.engine,
                "--editor", args.editor, "--out", dest)
            capture = ["--capture", dest]
        run(path/"score.py", "--check", *model_args, *capture)
        failures = qualification(load(HERE/path/"summary.json"), candidate)
        for host in sorted(failures):
            print(label, candidate, host, "unmet:", ", ".join(failures[host]) or "none")
    run("kit/startup.py", "--check")
    print("READER_EVIDENCE_OK", "fresh+archived" if args.live else "archived",
          "model=" + ("refit" if model_args else "not refit"))
    # J is the only one of these three studies that did not inform the last policy.
    eligible = not any(failures.values())
    print("J_QUALIFIED" if eligible else "J_NOT_QUALIFIED",
          "against the seven saved thresholds on all three hosts")
    return 2 if args.require_qualification and not eligible else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refit", action="store_true", help="rebuild the int8 data and verify bytes")
    parser.add_argument("--live", action="store_true", help="refit and replay all policies on Windows")
    parser.add_argument("--engine", type=Path, help="Godot 4.8 console executable")
    parser.add_argument("--editor", type=Path, help="Unity 2022.3 executable for the managed compiler and Mono")
    parser.add_argument("--require-qualification", action="store_true",
                        help="also return 2 if any saved J threshold failed, including timing")
    args = parser.parse_args()
    if args.live:
        if not args.engine or not args.editor:
            parser.error("--live requires --engine and --editor")
        args.engine = args.engine.resolve(strict=True)
        args.editor = args.editor.resolve(strict=True)
    elif args.engine or args.editor:
        parser.error("specify --live to run engines")
    with TemporaryDirectory(prefix="reader-") as tmp:
        return run_audit(args, Path(tmp))


if __name__ == "__main__":
    sys.exit(main())
