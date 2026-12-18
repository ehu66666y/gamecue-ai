"""Exercise the copied project through Godot's event loop in isolated temporary storage."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import shutil
import struct
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PROJECT = runpy.run_path(str(HERE / "build.py"))


def check(args, work):
    PROJECT["build"](args.kit, work)
    shutil.copyfile(HERE / "audit.gd", work / "audit.gd")
    env = {**os.environ, **dict.fromkeys(("APPDATA", "LOCALAPPDATA", "HOME", "XDG_DATA_HOME",
                                         "XDG_CACHE_HOME", "XDG_CONFIG_HOME", "TMP", "TEMP", "TMPDIR"), str(work))}
    cmd = [args.engine, "--path", work, "--resolution", "1440x810", "--max-fps", "60",
           "--log-file", work / "console.log", "--script", "res://audit.gd"]
    cmd.extend(["--position", "-3000,-2000"] if args.gui else ["--headless"])
    if args.worker:
        cmd.extend(["--", f"--story={args.worker}"])
    run = subprocess.run(cmd, cwd=work, env=env, timeout=85, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    text = run.stdout.decode("utf-8", "replace")
    rows = [s.removeprefix("CHIME_OK ") for s in text.splitlines() if s.startswith("CHIME_OK ")]
    if run.returncode or len(rows) != 1 or "ERROR:" in text or "leaked at exit" in text:
        raise RuntimeError(f"Godot failed ({run.returncode})\n{text[-3000:]}")
    report = json.loads(rows[0])
    if report["gui"] != args.gui or report["live_story"] != bool(args.worker) or len(report["lines"]) != 5:
        raise RuntimeError("Unexpected provider, display mode or incomplete run")
    report["engine"] = text.splitlines()[0]
    if args.worker:
        report["worker_sha256"] = sha256((args.worker / "StoryWorker.exe").read_bytes()).hexdigest()
    if len(report["screens"]) != (6 if args.gui else 0):
        raise RuntimeError("Incomplete render audit")
    for item in report["screens"]:
        name = item["file"]
        if Path(name).name != name or not name.endswith(".png"):
            raise ValueError("Invalid capture path")
        data = (work / name).read_bytes()
        size = (960, 540) if name.endswith("-small.png") else (1440, 810)
        if data[:8] != b"\x89PNG\r\n\x1a\n" or struct.unpack_from(">II", data, 16) != size:
            raise ValueError(f"Wrong capture size for {name}")
        item["sha256"] = sha256(data).hexdigest()
    if args.out:
        args.out.mkdir(parents=True)
        for item in report["screens"]:
            shutil.copyfile(work / item["file"], args.out / item["file"])
        (args.out / "audit.json").write_text(json.dumps(report, indent=2) + "\n", "utf-8")
    print(json.dumps(report, sort_keys=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, default=PROJECT["DEFAULT_KIT"], help="path to DevKit")
    parser.add_argument("--engine", type=Path, required=True, help="Godot 4.8 console executable")
    parser.add_argument("--worker", type=Path, help="explicitly test a trusted Windows GameCueStory directory")
    parser.add_argument("--scratch", type=Path, help="existing parent directory for a temporary project")
    parser.add_argument("--gui", action="store_true", help="open an offscreen OpenGL window and check receipts")
    parser.add_argument("--out", type=Path, help="new directory for audit.json and any screenshots")
    args = parser.parse_args()
    args.engine = args.engine.resolve(strict=True)
    if args.worker:
        args.worker = args.worker.resolve(strict=True)
        if not (args.worker / "StoryWorker.exe").is_file():
            parser.error("Expected a directory containing StoryWorker.exe")
    if args.out and args.out.exists():
        parser.error("--out must be a new directory")
    with TemporaryDirectory(prefix="chime-", dir=args.scratch) as root:
        check(args, Path(root).resolve() / "game")


if __name__ == "__main__":
    main()
