"""Stage only the reviewed inputs shared by the source CLI and its offline tests."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1] / "next/Developer"
sys.path.insert(0, str(HERE.parent))
import build


def stage(home, *, tests=False):
    paths = [
        "adaptation/adapt.py", "adaptation/catalog.py", "adaptation/prepare.py", "adaptation/ready.py",
        "adaptation/roles.py", "adaptation/storage.py", "adaptation/tools.json",
        "autostory/autostory.py", "autofit/encoder_catalog.py", "autofit/encoder_build.json",
        "autofit/addons/gamecue_ai/specialists.gd",
    ]
    if tests:
        paths += [
            "autofit/ENCODER.md", "autofit/ENCODER.zh-CN.md", "autofit/example.json",
            "autofit/example/desk.en.json", "autofit/example/desk.json", "autofit/example/train.json",
            "autofit/example/validation.json", "autofit/gate/calibration.json", "autofit/gate/gate.en.json",
            "autofit/gate/gate.zh.json", "autofit/gate/recipe.json", "autofit/gate/train.json",
            "autofit/gate/validation.json", "checks/check_adapt12.py", "DevKit/check_swap.py",
            "DevKit/swap/MotionProbe.cs.txt", "DevKit/CSharp/Runtime/GestureWeights.cs",
            "DevKit/CSharp/Runtime/GesturePlayer.cs",
        ]
    producer = build.module("gamecue_producer", HERE / "producer.py")
    paths.extend("autofit/"+name for name in producer.PROGRAM)
    files = {name: build.safe(BASE, name) for name in paths}
    index = ["adaptation/swap_fit.py", "adaptation/swap_plan.py", "swap.py"]
    if tests:
        index.append("checks/check_swap_plan.py")
    build.apply_overlay(files, {"adaptation": index})
    producer.install(files, build.unique_replace)
    for name, data in files.items():
        dest = home / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("xb") as output:
            output.write(data)
