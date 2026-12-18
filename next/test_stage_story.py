"""Check trusted bindings in temporary projects. Optional --story exercises an approved real runtime."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage_story as stage

BOOT = """extends SceneTree

func _initialize():
    call_deferred("_check")

func _check():
    var scene = load("res://samples/lantern_shop.tscn").instantiate()
    root.add_child(scene)
    var deadline := Time.get_ticks_msec() + 18000
    while Time.get_ticks_msec() < deadline and not scene.worker.ready and scene.worker.error == "":
        await process_frame
    var ok := bool(scene.worker.ready)
    print("STAGED_WORKER ", ok, " ", scene.worker.error)
    scene.queue_free()
    await process_frame
    quit(0 if ok else 1)
"""


def require(value, message):
    if not value:
        raise RuntimeError(message)


def static(kit, scratch):
    for flavor, worker in [("original", stage.story.WORKER_SHA), ("adapted", stage.story.ADAPTER_SHA)]:
        out = scratch / flavor
        stage.copy_sources(kit, out)
        before = sha256((kit / "DevKit/Godot/samples/lantern_shop.gd").read_bytes()).hexdigest()
        changed = stage.bind(out, worker)
        for name in stage.BINDINGS:
            raw = (out / name).read_bytes()
            require(raw.count(worker.encode()) == 1 and sha256(raw).hexdigest() == changed[name], name)
        require(before == sha256((kit / "DevKit/Godot/samples/lantern_shop.gd").read_bytes()).hexdigest(),
                "source changed")
        try:
            stage.stage(kit, out, worker, out)
        except (ValueError, FileExistsError):
            pass
        else:
            raise RuntimeError("accepted an occupied output")
        print(flavor, "pinned in", len(changed), "sample files")


def reject_unverified(kit, scratch):
    # Simulate a clean built kit with a separately modified checkout.
    src = scratch / "edited-checkout"
    original = stage.SOURCE
    original_builder = stage.chime
    # Only copy published, pinned inputs, never a local inbox or a checkout's extra files.
    for key, pin in json.loads((stage.HERE / "files.json").read_bytes()).items():
        data = stage.story._read(original / key, 32 << 20, pin)
        target = src / key
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    try:
        stage.SOURCE = src
        stage.chime = stage.trusted("chime_staging_test", "habits/play/build.py",
                                    sha256((original / "habits/play/build.py").read_bytes()).hexdigest())
        for i, item in enumerate(("habits/play/sample/chime_actor.gd", "direction/runtime/gesture_direction.gd",
                                  "DevKit/Godot/addons/gamecue_reader/story_worker.gd")):
            edit = src / item
            saved = edit.read_bytes()
            edit.write_bytes(saved + b"\n# changed after building the SDK\n")
            try:
                stage.copy_sources(kit, scratch / ("bad-source-" + str(i)))
            except stage.story.StoryError as exc:
                require(str(exc) == "runtime_checksum_mismatch", str(exc))
            else:
                raise RuntimeError("accepted modified sample source " + item)
            finally:
                edit.write_bytes(saved)
    finally:
        stage.chime = original_builder
        stage.SOURCE = original
    print("Rejected changed art, direction and shared worker scripts")


def play(engine, root, name, worker):
    game = (root / name).resolve()
    env = {**os.environ, **dict.fromkeys(("APPDATA","LOCALAPPDATA","HOME","XDG_DATA_HOME","XDG_CACHE_HOME",
                                          "XDG_CONFIG_HOME","TMP","TEMP","TMPDIR"), str(game))}
    cmd = [engine.resolve(strict=True), "--headless", "--path", game, "--max-fps", "60",
           "--log-file", game/"probe.log", "--script", "res://audit.gd"]
    if name == "ThirdChime":
        shutil.copyfile(stage.SOURCE / "habits/play/audit.gd", game/"audit.gd")
        cmd.extend(["--", "--story=" + str(worker.resolve())])
    else:
        (game/"audit.gd").write_bytes(BOOT.encode())
    proc = subprocess.run(cmd, cwd=game, env=env, timeout=85, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    text = proc.stdout.decode("utf-8","replace")
    require(proc.returncode == 0 and "ERROR:" not in text and "leaked at exit" not in text, text[-1600:])
    if name == "ThirdChime":
        report, = [json.loads(line[9:]) for line in text.splitlines() if line.startswith("CHIME_OK ")]
        require(report["live_story"] and len(report["lines"]) == 5, "missing story")
        print(name, "live worker and five beats")
    else:
        require("STAGED_WORKER true" in text, text[-900:])
        print(name, "live worker started")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--kit", required=True, type=Path)
    cli.add_argument("--story", type=Path)
    cli.add_argument("--manifest-sha256")
    cli.add_argument("--engine", type=Path)
    args = cli.parse_args()
    if not (bool(args.manifest_sha256) == bool(args.story) == bool(args.engine)):
        cli.error("supply --story, --manifest-sha256 and --engine together for the Windows check")
    kit = args.kit.resolve(strict=True)
    with TemporaryDirectory(prefix="gamecue-bind-") as folder:
        scratch = Path(folder).resolve()
        static(kit, scratch)
        reject_unverified(kit, scratch)
        if not args.story:
            return
        out = scratch / "live"
        try:
            stage.stage(kit, args.story, "0"*64, out)
        except stage.story.StoryError:
            require(not out.exists(), "published a partial tree")
        else:
            raise RuntimeError("accepted an incorrect manifest")
        record = stage.stage(kit, args.story, args.manifest_sha256, out)
        require(record["manifestSha256"] == args.manifest_sha256.lower(), "binding record")
        worker = out / "GameCueStory"
        play(args.engine, out, "Godot", worker)
        play(args.engine, out, "ThirdChime", worker)
        print("Wrong manifest refused. Both projects verified.")


if __name__ == "__main__":
    main()
