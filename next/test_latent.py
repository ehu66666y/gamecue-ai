"""Recompute the finite sensor study and replay its four fits in the host SDK."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def check(kit, engine=None):
    reference = json.loads((HERE / "sensing/observed.json").read_bytes())
    dotnet = shutil.which("dotnet")
    if not dotnet:
        raise RuntimeError("dotnet executable required for the runtime check")
    command = [sys.executable, "-I", "-B", "-S", "-X", "utf8",
               str(kit / "latent/run.py"), "--verify", "--dotnet", dotnet]
    expected = {"dotnet":7104}
    if engine:
        expected["godot"] = 7104
        command.extend(["--godot", str(engine.resolve(strict=True))])
    result = subprocess.run(command, check=True, stdout=subprocess.PIPE, timeout=180)
    data = json.loads(result.stdout)
    if reference.pop("runtime_checks") != {"dotnet":7104,"godot":7104}:
        raise RuntimeError("Incomplete original Windows run")
    if data.pop("runtime_checks") != expected or data != reference:
        raise RuntimeError("Unexpected fit, simulation or host result")
    if data.get("reference_verified") is not True:
        raise RuntimeError("Reference was not checked")
    for name, row in data["results"].items():
        print(name, row["transitions"], "transitions,", row["correct"], "correct,",
              row["false_alarms"], "false alarms")
    print("Runtime observations", expected)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--kit", required=True, type=Path)
    cli.add_argument("--engine", type=Path)
    args = cli.parse_args()
    check(args.kit.resolve(strict=True), args.engine)
