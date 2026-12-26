"""Test this additive overlay against the source Developer kit in a disposable directory."""
from __future__ import annotations

import argparse
import base64
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1] / "next/Developer"


def check_motion(home, kit):
    """Optional real .NET probe on the SDK's own GCG1 bytes. No external model or service."""
    source = (kit / "CSharp/Runtime/GestureWeights.cs").read_text(encoding="utf-8")
    data = base64.b64decode("".join(re.findall(r'"([A-Za-z0-9+/=]+)"', source)), validate=True)
    models = home / "Models"
    models.mkdir()
    (models / "motion.data").write_bytes(data)
    command = [sys.executable, "-I", "-X", "utf8", "-B", "-S", home / "swap.py", "--json", "--kit", kit]

    def invoke(*args):
        result = subprocess.run(command + list(args), cwd=home, capture_output=True, timeout=240)
        report = json.loads(result.stdout)
        if result.returncode:
            raise AssertionError(report)
        return report

    if invoke()["decisions"]["motion"][0]["decision"] != "check_and_export" or (home / "Builds").exists():
        raise AssertionError("cold motion plan")
    if not invoke("--apply")["decisions"]["motion"][0]["checkRan"]:
        raise AssertionError("motion probe not executed")
    (models / "motion.data").rename(models / "moved")
    if invoke()["decisions"]["motion"][0]["decision"] != "reuse" or invoke("--refresh")["activeChanged"]:
        raise AssertionError("motion receipt did not survive rename")
    if invoke("--verify")["verified"] != ["motion"]:
        raise AssertionError("motion candidate verification")
    print(json.dumps({"motion": "verified", "dotnet10": True}))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--scratch", type=Path, help="Existing parent of the disposable test directory")
    cli.add_argument("--managed-kit", type=Path, help="Optional trusted packaged DevKit with SHA256SUMS.txt")
    opts = cli.parse_args()
    with tempfile.TemporaryDirectory(dir=opts.scratch, prefix="swap-") as temp:
        home = Path(temp).resolve() / "Developer"
        # Never stage personal Models, Builds, Project, Tools or unrelated SDK scripts.
        for folder, globs in {"adaptation": ("*.py", "tools.json"),
                              "autofit": ("*.py", "*.json", "*.gd", "example/*.json", "gate/*.json",
                                          "ENCODER*.md", "addons/gamecue_ai/specialists.gd"),
                              "autostory": ("autostory.py",),
                              "DevKit": ("check_swap.py", "swap/MotionProbe.cs.txt",
                                         "CSharp/Runtime/GestureWeights.cs", "CSharp/Runtime/GesturePlayer.cs"),
                              "checks": ("check_adapt12.py",)}.items():
            for pattern in globs:
                for src in (BASE / folder).glob(pattern):
                    dest = home / src.relative_to(BASE)
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(src, dest)
        shutil.copytree(HERE / "overlay", home, dirs_exist_ok=True)
        for check in ("check_adapt12.py", "check_swap_plan.py"):
            subprocess.run([sys.executable, "-I", "-X", "utf8", "-B", "-S", home / "checks" / check,
                            "--scratch", temp], cwd=home, check=True, timeout=180)
        if opts.managed_kit:
            check_motion(home, opts.managed_kit.resolve(strict=True))


if __name__ == "__main__":
    main()
