"""Run Night Mix against an assembled offline kit in a fresh Godot project."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
SAMPLE = ("night_mix.tscn", "night_mix.gd", "night_mix_board.gd", "night_mix_skin.gd")
PROJECT = """config_version=5
[application]
config/name="Night Mix"
run/main_scene="res://samples/night_mix.tscn"
[display]
window/size/viewport_width=1440
window/size/viewport_height=810
window/stretch/mode="canvas_items"
window/stretch/aspect="keep"
[rendering]
renderer/rendering_method="gl_compatibility"
"""


def test(root, engine, frames=None, width=1440):
    mode = "window" if frames else "headless"
    height = width * 9 // 16
    opts = ["--position", "14000,14000", "--resolution", f"{width}x{height}", "--max-fps", "24"] if frames else ["--headless"]
    env = dict(os.environ, APPDATA=str(root), LOCALAPPDATA=str(root), TEMP=str(root), TMP=str(root),
               TMPDIR=str(root), XDG_DATA_HOME=str(root), XDG_CACHE_HOME=str(root))
    proc = subprocess.run([engine, *opts, "--audio-driver", "Dummy", "--path", root,
                           "--log-file", root / (mode + ".log"), "--quit-after", "240",
                           "--script", "res://night_mix_checks.gd"], cwd=root, env=env, timeout=55,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log = proc.stdout.decode("utf8", "replace")
    verdict = re.search(r"NIGHT_MIX checks=([1-9][0-9]*) failures=0 captures=(\d+)", log)
    if proc.returncode or not verdict or "ERROR:" in log or "instances leaked" in log:
        raise RuntimeError(f"{mode} failed\n{log[:3600]}\n{log[-900:]}")
    checks, count = map(int, verdict.groups())
    if checks < 100 or count != (6 if frames else 0):
        raise RuntimeError("Incomplete scene check")
    result = {"checks": checks, "failures": 0}
    if frames:
        paths = sorted((root / "shots").glob("*.png"))
        if len(paths) != count:
            raise RuntimeError("Missing rendered frames")
        frames.mkdir(parents=True, exist_ok=False)
        for path in paths:
            data = path.read_bytes()
            if data[:8] != b"\x89PNG\r\n\x1a\n" or struct.unpack(">II", data[16:24]) != (width, height):
                raise RuntimeError("Wrong viewport size")
            (frames / path.name).write_bytes(data)
        result.update(size=[width, height], frames=[path.name for path in paths])
    print(mode, json.dumps(result), flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, required=True, help="Godot 4.8 console executable")
    parser.add_argument("--kit", type=Path, default=HERE.parent, help="Kit containing Godot/samples and Godot/addons")
    parser.add_argument("--scratch", type=Path, help="Existing parent for a temporary project")
    parser.add_argument("--frames", type=Path, help="Also render an offscreen window and save shots in this new directory")
    parser.add_argument("--width", type=int, default=1440, choices=(960, 1280, 1440, 1920))
    parser.add_argument("--out", type=Path, help="Optional new JSON report")
    args = parser.parse_args()
    if args.frames and args.frames.exists():
        parser.error("--frames requires a new directory")
    godot = args.kit.resolve(strict=True) / "Godot"
    engine = args.engine.resolve(strict=True)
    with TemporaryDirectory(dir=args.scratch, prefix="night-mix-") as work:
        root = Path(work).resolve()
        shutil.copytree(godot / "addons", root / "addons")
        (root / "samples").mkdir()
        for name in SAMPLE:
            shutil.copyfile(godot / "samples" / name, root / "samples" / name)
        shutil.copyfile(HERE / "night_mix_checks.gd", root / "night_mix_checks.gd")
        (root / "project.godot").write_text(PROJECT, "utf8")
        report = {"headless": test(root, engine)}
        if args.frames:
            report["offscreen"] = test(root, engine, args.frames, args.width)
        if args.out:
            scripts = [root / "samples" / name for name in SAMPLE] + [root / "night_mix_checks.gd", HERE / "check.py"]
            report["source_sha256_lf"] = {p.name: hashlib.sha256(p.read_text("utf8").encode()).hexdigest()
                                           for p in scripts}
            with args.out.open("x", encoding="utf8") as target:
                json.dump(report, target, indent=2)
                target.write("\n")


if __name__ == "__main__":
    main()
