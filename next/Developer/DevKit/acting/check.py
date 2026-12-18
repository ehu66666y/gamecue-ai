"""Run Lantern Lane in an isolated Godot project with the installed Windows CPU sidecar."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
SAMPLES = ("lantern_shop.tscn", "lantern_shop.gd", "lantern_actor.gd", "lantern_art.gd",
           "lantern_page.gd", "lantern_ink.gd")
MODULES = {"story": ("story_advisor.gd",), "stage": ("story_worker.gd",),
           "gesture": ("gesture_player.gd", "gesture_weights.gd"),
           "local_story": ("local_story.gd", "local_story_wire.gd"),
           "recollection": ("gesture_recollection.gd",)}


def stage(work):
    src = HERE / "sample"
    kit = HERE.parent / "Godot"
    portable = not src.is_dir()
    if portable:
        src = kit / "samples"
    (work / "samples").mkdir()
    for name in SAMPLES:
        shutil.copyfile(src / name, work / "samples" / name)
    target = work / "addons/gamecue_reader"
    target.mkdir(parents=True)
    for module, files in MODULES.items():
        base = kit / "addons/gamecue_reader" if portable else HERE.parent / module / "runtime"
        for name in files:
            shutil.copyfile(base / name, target / name)
    shutil.copyfile(HERE / "tests/lantern_audit.gd", work / "lantern_audit.gd")
    (work / "project.godot").write_text("""config_version=5
[application]
config/name="GameCueLanternAudit"
run/main_scene="res://samples/lantern_shop.tscn"
[display]
window/size/viewport_width=1440
window/size/viewport_height=810
[rendering]
renderer/rendering_method="gl_compatibility"
""", "utf8")


def audit(args, work):
    env = dict(os.environ, APPDATA=str(work), LOCALAPPDATA=str(work), TEMP=str(work), TMP=str(work),
               LANTERN_WORKER=str(args.worker), LANTERN_SOAK=str(int(args.soak)))
    cmd = [args.engine, "--path", work, "--resolution", "1440x810", "--max-fps", "60",
           "--log-file", work / "console.log", "--script", "res://lantern_audit.gd"]
    cmd += ["--position", "-3000,-2000"] if args.gui else ["--headless"]
    result = subprocess.run(cmd, cwd=work, env=env, timeout=100, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT)
    text = result.stdout.decode("utf8", "replace")
    markers = [line.removeprefix("LANTERN_OK ") for line in text.splitlines() if line.startswith("LANTERN_OK ")]
    if result.returncode or "ERROR:" in text or "leaked at exit" in text or len(markers) != 1:
        raise RuntimeError(f"Godot audit failed\n{text[-2600:]}")
    report = json.loads(markers[0])
    if len(report["trials"]) != 4 + int(args.soak) or len(report["screens"]) != int(args.gui) * (8 + int(args.soak)):
        raise ValueError("incomplete audit")
    report["worker_sha256"] = sha256((args.worker / "StoryWorker.exe").read_bytes()).hexdigest()
    report["godot"] = text.splitlines()[0]
    report["mode"] = "window" if args.gui else "headless"
    for screen in report["screens"]:
        name = screen["file"]
        if Path(name).name != name or not name.endswith(".png"):
            raise ValueError("invalid screen path")
        raw = (work / name).read_bytes()
        expected = (960, 540) if name.endswith("-small.png") else (1440, 810)
        if raw[:8] != b"\x89PNG\r\n\x1a\n" or struct.unpack_from(">II", raw, 16) != expected:
            raise ValueError(f"{name} has incorrect dimensions")
        screen["sha256"] = sha256(raw).hexdigest()
    if args.out:
        args.out.mkdir()
        for screen in report["screens"]:
            name = screen["file"]
            shutil.copyfile(work / name, args.out / name)
        with (args.out / "audit.json").open("x", encoding="utf8", newline="\n") as dest:
            json.dump(report, dest, ensure_ascii=False, sort_keys=True, indent=2)
            dest.write("\n")
    print(json.dumps(report, ensure_ascii=True, sort_keys=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, required=True, help="Godot 4.8 Windows console executable")
    parser.add_argument("--worker", type=Path, required=True, help="trusted GameCueStory directory")
    parser.add_argument("--scratch", type=Path, help="existing temporary parent directory")
    parser.add_argument("--gui", action="store_true", help="open a real offscreen OpenGL window and capture PNGs")
    parser.add_argument("--soak", action="store_true", help="also request a cue after the 18 second repeat interval")
    parser.add_argument("--out", type=Path, help="unused directory for audit.json and any captures")
    args = parser.parse_args()
    args.engine = args.engine.resolve(strict=True)
    args.worker = args.worker.resolve(strict=True)
    if args.out and args.out.exists():
        parser.error("choose an unused --out directory")
    if not (args.worker / "StoryWorker.exe").is_file():
        parser.error("--worker should contain StoryWorker.exe")
    with TemporaryDirectory(prefix="lantern-", dir=args.scratch) as temp:
        work = Path(temp).resolve()
        stage(work)
        audit(args, work)


if __name__ == "__main__":
    main()
