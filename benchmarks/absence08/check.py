"""Recount the paired observation study without an engine or checkout metadata."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
RELEASE = HERE.parent / "launch08"
RESULTS = HERE.parent / "results/2026-12-14-absence08"


def verify():
    expected = (HERE / "official.sha256").read_text("ascii").strip()
    plan = json.loads((RELEASE / "plan.json").read_bytes())
    if sha256((RELEASE / "plan.json").read_bytes()).hexdigest() != "cc03bf386f1c5db3237deb1d6dacad01ed4bf6e560e4c39824e47934c4f440f4":
        raise ValueError("Changed launch commitment")
    if expected != "24e2cf3c5bd2def0d1b31117c44f19da74fa854b420d5b5bbb534f673ec335c9":
        raise ValueError("Changed absence recording")
    for name, checksum in plan["data"]["G"].items():
        if sha256((RELEASE / "G" / name).read_bytes()).hexdigest() != checksum:
            raise ValueError("Changed G input " + name)
    if json.loads((RESULTS / "metadata.json").read_bytes())["runtime"] != plan["source"]["candidate"]:
        raise ValueError("Different command reader in the two studies")
    with TemporaryDirectory() as root:
        for name in ("worlds.json", "masked.json"):
            (Path(root) / name).write_bytes((RELEASE / "G" / name).read_bytes())
        subprocess.run([sys.executable, "-I", "-B", HERE / "run.py", "--check", RESULTS, "--panel", root,
                        "--labels", RELEASE / "G/cases.json", "--expect", expected], check=True, timeout=60)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", required=True, action="store_true")
    parser.parse_args()
    verify()
