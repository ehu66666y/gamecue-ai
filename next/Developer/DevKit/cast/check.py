"""Exercise the shared StoryCast FIFO and optional Windows CPU worker in an isolated Godot project."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
RUNTIME = ("story/runtime/story_advisor.gd", "stage/runtime/story_worker.gd",
           "gesture/runtime/gesture_player.gd", "gesture/runtime/gesture_weights.gd",
           "cast/runtime/story_cast.gd")


def prepare(work, kit):
    target = work / "addons/gamecue_reader"
    target.mkdir(parents=True)
    if kit is None and not (HERE / "runtime/story_cast.gd").is_file():
        kit = HERE.parent / "Godot"
    for name in RUNTIME:
        src = kit / "addons/gamecue_reader" / Path(name).name if kit else HERE.parent / name
        shutil.copyfile(src, target / src.name)
    (work / "samples").mkdir()
    src = kit / "samples" if kit else HERE / "sample"
    shutil.copyfile(src / "cast_host.gd", work / "samples/cast_host.gd")
    shutil.copyfile(HERE / "tests/cast_checks.gd", work / "cast_checks.gd")
    (work / "project.godot").write_text('config_version=5\n[application]\nconfig/name="GameCueCastAudit"\n', "utf8")


def audit(work, args):
    prepare(work, args.kit)
    env = dict(os.environ, APPDATA=str(work), LOCALAPPDATA=str(work), TEMP=str(work), TMP=str(work),
               TMPDIR=str(work), XDG_DATA_HOME=str(work), XDG_CONFIG_HOME=str(work), XDG_CACHE_HOME=str(work))
    command = [args.engine.resolve(strict=True), "--headless", "--path", work, "--max-fps", "120",
               "--log-file", work / "godot.log", "--script", "res://cast_checks.gd"]
    if args.worker:
        command += ["--", args.worker.resolve(strict=True)]
    run = subprocess.run(command, cwd=work, env=env, timeout=65, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    text = run.stdout.decode("utf-8-sig", "replace")
    rows = [line.removeprefix("CAST_OK ") for line in text.splitlines() if line.startswith("CAST_OK ")]
    if run.returncode or "ERROR:" in text or "leaked at exit" in text or len(rows) != 1:
        raise RuntimeError(f"Godot cast audit failed\n{text[-2400:]}")
    report = json.loads(rows[0])
    report["godot"] = text.splitlines()[0]
    report["mode"] = "headless"
    expected = {"explain_ms", "welcome_ms", "survivor_ms", "waiting_frames", "submit_pair_us", "close_us"}
    if report["checks"] <= 0 or set(report["metrics"]) != (expected if args.worker else set()):
        raise RuntimeError("Incomplete cast run")
    if args.worker:
        report["worker_sha256"] = sha256((args.worker / "StoryWorker.exe").read_bytes()).hexdigest()
        report["shared_cast"] = dict(actors=2, queues=1, explain="raised", welcome="still",
                                     survivor="raised", outside_viewport="unseen")
    if args.out:
        args.out.mkdir()
        with (args.out / "audit.json").open("x", encoding="utf-8", newline="\n") as dest:
            json.dump(report, dest, indent=2, sort_keys=True)
            dest.write("\n")
    print(json.dumps(report, sort_keys=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, required=True, help="installed Godot 4.8 console executable")
    parser.add_argument("--worker", type=Path, help="trusted GameCueStory directory for the two real speakers")
    parser.add_argument("--kit", type=Path, help="audit an assembled Godot directory")
    parser.add_argument("--scratch", type=Path, help="existing temporary parent directory")
    parser.add_argument("--out", type=Path, help="unused directory for audit.json")
    args = parser.parse_args()
    with TemporaryDirectory(dir=args.scratch) as work:
        audit(Path(work).resolve(), args)


if __name__ == "__main__":
    main()
