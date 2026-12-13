"""Replay the predeclared four-encoder experiment. Never update its lock or reuse a result folder."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
HOME = ROOT / "tools/gamecue_fit"
sys.path.insert(0, str(HOME))
from data import digest, read, save

LOCK = Path(__file__).with_name("transfer.lock.json")


def verify_lock(spec):
    for name, sha in spec["files"].items():
        if digest(ROOT / name) != sha:
            raise ValueError("Experiment file changed: " + name)
    if spec["development"] != ["zh", "en", "nomic"] or spec["heldout"] != "heldout":
        raise ValueError("The frozen model roles changed.")
    sources = read(HOME / "sources.json")
    if len({s["sha256"] for s in sources.values()}) != 4:
        raise ValueError("Duplicate source")
    return sources


def run(args):
    lock = read(LOCK)
    sources = verify_lock(lock)
    if args.check:
        print("Verified the protocol and", len(lock["files"]), "frozen inputs.")
        return
    if not all((args.out, args.engine, args.runtime, args.models, args.quantizer)):
        raise ValueError("Provide --out, --engine, --runtime, --models, --quantizer.")
    args.out.mkdir(parents=True, exist_ok=True)
    environment = {"engine": digest(args.engine), "runtime": digest(args.runtime / "gamecue.dll"),
                   "quantizer": digest(args.quantizer), "lock": digest(LOCK)}
    if args.role == lock["heldout"]:
        for name in lock["development"]:
            record = read(args.out / name / "complete.json")
            if record["environment"] != environment or record["model"] != sources[name]["sha256"]:
                raise ValueError("Use the same runtime and protocol for all models.")
    source = sources[args.role]
    model = args.models / source["file"]
    if model.stat().st_size != source["bytes"] or digest(model) != source["sha256"]:
        raise ValueError("Source checksum mismatch.")
    destination = args.out / args.role
    destination.mkdir()
    save(destination / "started.json", {"model": source["sha256"], "environment": environment})
    base = [sys.executable, "-B", HOME / "fit.py"]
    common = ["--engine", args.engine, "--spec", ROOT / lock["recipe"], "--split", "test",
              "--repeat", str(lock["repeats"])]
    fast = destination / "frame"
    for name, cmd in [
            ("frame", [*base, "fit", *common, "--budget-ms", str(lock["frameMs"]), "--out", fast,
                       "--threads", str(lock["threads"]), "--device", lock["device"], "--runtime", args.runtime,
                       "--model", model, "--quantizer", args.quantizer]),
            ("relaxed", [*base, "evaluate", *common, "--budget-ms", str(lock["relaxedMs"]),
                         "--kit", fast / "kit", "--out", destination / "relaxed"])]:
        proc = subprocess.run(cmd, capture_output=True, timeout=2400, text=True, encoding="utf-8", errors="replace")
        if proc.returncode:
            save(destination / "failure.json", {"step": name, "returnCode": proc.returncode})
            raise RuntimeError((proc.stdout + proc.stderr)[-1000:])
        obj = json.loads(proc.stdout)
        for key, modes in obj["metrics"].items():
            m = modes["fast"]
            print(args.role, name, key, m["n"] - m["wrong"], "/", m["n"], "wrong active",
                  m["wrongActive"], "p95 us", m["p95Us"], "skipped", m["skipped"], "timeouts", m["timeouts"], flush=True)
    training = read(fast / "training.json")
    winner = training["models"][0]
    if winner["sourceSha256"] != source["sha256"]:
        raise RuntimeError("Source substitution detected")
    data = {"model": source["sha256"], "environment": environment,
            "files": {p.relative_to(destination).as_posix(): digest(p)
                      for p in sorted(destination.glob("*/*")) if p.suffix in {".json", ".csv"}}}
    save(destination / "complete.json", data)
    print("Selected", winner["selected"], winner["candidates"][0]["pooling"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--role", choices=["zh", "en", "nomic", "heldout"])
    for arg in ("out", "models", "runtime", "engine", "quantizer"):
        parser.add_argument("--" + arg, type=Path)
    args = parser.parse_args()
    if not args.check and not args.role:
        parser.error("Specify a role.")
    run(args)
