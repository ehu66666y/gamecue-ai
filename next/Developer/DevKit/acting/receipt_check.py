"""Check Lantern Lane decisions or rendered receipts in a disposable Godot project."""

import argparse
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def audit(engine: Path, work: Path, gui: bool) -> dict:
    # Reuse precisely the same sample and runtime files as the live-worker audit.
    runpy.run_path(str(HERE / "check.py"))["stage"](work)
    shutil.copyfile(HERE / "tests/lantern_receipts.gd", work / "lantern_receipts.gd")
    paths = ("APPDATA", "LOCALAPPDATA", "HOME", "USERPROFILE", "TEMP", "TMP", "TMPDIR",
             "XDG_CACHE_HOME", "XDG_DATA_HOME", "XDG_CONFIG_HOME")
    env = {**os.environ, **dict.fromkeys(paths, str(work))}
    cmd = [engine, "--path", work, "--resolution", "1440x810", "--max-fps", "60",
           "--audio-driver", "Dummy", "--log-file", work / "audit.log",
           "--script", "res://lantern_receipts.gd"]
    cmd.extend(["--position", "-3000,-2000"] if gui else ["--headless"])
    result = subprocess.run(cmd, cwd=work, env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, timeout=55)
    text = result.stdout.decode("utf-8", "replace")
    prefix = "LANTERN_RECEIPTS_OK "
    rows = [line.removeprefix(prefix) for line in text.splitlines() if line.startswith(prefix)]
    if result.returncode or "ERROR:" in text or "leaked at exit" in text or len(rows) != 1:
        raise RuntimeError(f"Lantern receipt audit failed ({result.returncode})\n{text[-2800:]}")
    report = json.loads(rows[0])
    if report["gui"] is not gui or report["checks"] <= 0:
        raise RuntimeError("Godot used the wrong display or did not complete the checks")
    pixels = report["hand_samples"]
    if gui:
        if (report["zero_draws"] < 5 or report["pose_draws"] < 4
                or len(pixels) != 2 or pixels[0] >= 10 or pixels[1] < 30):
            raise RuntimeError("Expected two rendered poses and intercepted submissions")
    elif report["zero_draws"] or report["pose_draws"] or pixels:
        raise RuntimeError("Headless decisions cannot prove presentation")
    report["engine"] = text.splitlines()[0]
    report["mode"] = "window" if gui else "headless"
    report["provider"] = "fixed local callback"
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, required=True, help="Godot 4.8 console executable")
    parser.add_argument("--scratch", type=Path, help="existing temporary parent directory")
    parser.add_argument("--gui", action="store_true", help="render both poses in a real offscreen window")
    args = parser.parse_args()
    engine = args.engine.resolve(strict=True)
    with TemporaryDirectory(prefix="lantern-receipts-", dir=args.scratch) as temp:
        report = audit(engine, Path(temp).resolve(), args.gui)
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
