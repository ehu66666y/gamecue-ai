"""Check sample bindings without loading models or starting a story worker."""
import argparse
import base64
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
from tempfile import TemporaryDirectory
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
BUILD = runpy.run_path(str(HERE / "build.py"))
build = BUILD["build"]
kit_module = BUILD["kit_module"]


def require(ok, label):
    if not ok:
        raise AssertionError(label)


def digest(data):
    return sha256(data).hexdigest()


def read(path):
    return path.read_text(encoding="utf-8")


def refused(dev, out, **options):
    try:
        build(dev, out, "godot", **options)
    except ValueError:
        require(not out.exists(), "rejected input created a project")
        return
    raise AssertionError("Expected a binding rejection")


def fixture(dev, folder):
    """Use the real directory/receipt verifier with tiny, isolated fixture pins."""
    api = kit_module(dev, "autostory/autostory.py")["verify_story"].__globals__
    model = b"synthetic data"
    worker = b"not an executable"
    pin = digest(model)
    seal = api["_seal"](len(model), pin)
    manifest = json.dumps({"worker": digest(worker), "assets": {"story.gguf": pin},
                           "model": {"sha256": pin, "bytes": len(model), "sealSha256": digest(seal)}}).encode()
    (folder / "assets").mkdir(parents=True)
    (folder / "Licenses").mkdir()
    (folder / "assets/story.gguf").write_bytes(model)
    (folder / "StoryWorker.exe").write_bytes(worker)
    (folder / "StoryWorker.sha256").write_bytes((digest(worker) + "\n").encode())
    (folder / "StoryModel.sha256").write_bytes(seal)
    (folder / "manifest.json").write_bytes(manifest)

    def inspect(path):
        raw = path.read_bytes()
        return {"action": "adapt", "modelBytes": len(raw), "modelSha256": digest(raw)}

    # Only this in-memory test module can accept these non-executable fixtures.
    api.update(ADAPTER_SHA=digest(worker), DLL_SET_SHA=digest(b"{}"), LICENSES={}, inspect_story=inspect)
    return api, digest(manifest)


def checks(dev, root):
    source = root / "new gesture.bytes"
    payload = b"GCG1\x06\x08\x05\x40" + bytes(range(101))
    raw = payload + sha256(payload).digest()
    pin = digest(raw)
    source.write_bytes(raw)
    motion = dict(motion=source, motion_sha256=pin)
    bad = root / "rejected"
    folder = root / "Story fixture"
    api, manifest = fixture(dev, folder)
    story = dict(story=folder, manifest_sha256=manifest)
    gd_path = "addons/gamecue_reader/gesture_weights.gd"
    default = root / "default"
    build(dev, default, "godot")
    require(api["WORKER_SHA"] in read(default / "samples/chime.gd") and
            (default / gd_path).read_bytes() == (dev / "DevKit/Godot" / gd_path).read_bytes() and
            not (default / "binding.json").exists(), "changed stock defaults")
    refused(dev, bad, story=folder)
    refused(dev, bad, manifest_sha256=manifest)
    refused(dev, bad, motion=source)
    refused(dev, bad, motion_sha256=pin)
    refused(dev, bad, motion=source, motion_sha256="0" * 64)
    refused(dev, bad, story=folder, manifest_sha256="x" * 64)
    refused(dev, bad, **story)  # Real kit rejects the fixture, even with its exact manifest hash.
    for invalid in (b"GCG2" + payload[4:], payload[:8] + b"\x80" + payload[9:]):
        data = invalid + sha256(invalid).digest()
        source.write_bytes(data)
        refused(dev, bad, motion=source, motion_sha256=digest(data))
    source.write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))
    refused(dev, bad, motion=source, motion_sha256=digest(source.read_bytes()))
    source.write_bytes(raw)
    solo = root / "motion"
    build(dev, solo, "godot", **motion)
    overlay = solo / gd_path
    require(base64.b64encode(raw) in overlay.read_bytes() and
            read(solo / "samples/chime.gd") == read(default / "samples/chime.gd"), "motion-only changed story")
    extra = root / "extra.gd"
    extra.write_bytes(overlay.read_bytes() + b"# unexpected script text\n")
    refused(dev, bad, motion=extra, motion_sha256=pin)
    require(not (folder / "samples").exists(), "story folder changed")

    def modules(path, name):
        return api if name == "autostory/autostory.py" else kit_module(path, name)

    with patch.dict(build.__globals__, kit_module=modules):
        refused(dev, folder / "project", **story)
        refused(dev, bad, story=folder, manifest_sha256="0" * 64)
        saved = (folder / "StoryModel.sha256").read_bytes()
        (folder / "StoryModel.sha256").write_bytes(b"X" * len(saved))
        refused(dev, bad, **story, **motion)
        (folder / "StoryModel.sha256").write_bytes(saved)
        gd = root / "bound"
        cs = root / "ferry"
        build(dev, gd, "godot", **story, **motion)
        build(dev, cs, "unity", **story, motion=overlay, motion_sha256=pin.upper())
        probe = root / "story-only"
        build(dev, probe, "godot", **story)
        require((probe / gd_path).read_bytes() == (default / gd_path).read_bytes(), "story changed motion")
        for path, engine in ((gd, "godot"), (cs, "unity")):
            record = json.loads(read(path / "binding.json"))
            require(record["engine"] == engine and record["format"] == "gamecue.sample-binding.1" and
                    record["motion"] == {"format": "GCG1", "sha256": pin} and
                    record["story"] == {"workerSha256": api["ADAPTER_SHA"], "manifestSha256": manifest,
                                        "modelSha256": digest(b"synthetic data"), "modelSealSha256": digest(saved)},
                    "wrong binding receipt")
            for item in path.rglob("*"):
                if item.is_file():
                    require(item.suffix.lower() not in (".exe", ".gguf") and
                            folder.name.encode() not in item.read_bytes(), "private input leaked")
        scene = read(gd / "samples/chime.gd")
        require(api["ADAPTER_SHA"] in scene and "StoryBinding.matches(directory)" in scene and
                "worker.start(directory, SEAL)" in scene, "Godot worker pin")
        helper = read(cs / "GameCueStoryBinding.cs")
        require(all(x in helper for x in (manifest, digest(saved), api["ADAPTER_SHA"],
                                           "worker.Start(directory, WorkerSha256)")) and
                base64.b64encode(raw) in (cs / "Runtime/GestureWeights.cs").read_bytes(), "Unity binding")
        return gd, folder


GODOT_CHECK = '''extends SceneTree
const Binding := preload("res://samples/story_binding.gd")
const Chime := preload("res://samples/chime.tscn")
const Player := preload("res://addons/gamecue_reader/gesture_player.gd")


func _initialize() -> void:
    _run.call_deferred()


func _run() -> void:
    var story := ProjectSettings.globalize_path("res://").path_join("../Story fixture").simplify_path()
    var expect_match := OS.get_name() == "Windows"
    if Binding.matches(story) != expect_match or Binding.matches("relative") or not Player.new(1).is_ready():
        push_error("Binding or GCG1 rejected")
        quit(1)
        return
    var scene := Chime.instantiate()
    root.add_child(scene)
    await process_frame
    if not scene.cues.is_ready() or scene.live_story or scene.worker.busy:
        push_error("Local mode changed")
        quit(1)
        return
    if Binding.matches(story.path_join("../Other").simplify_path()):
        push_error("Another model seal passed")
        quit(1)
        return
    scene.queue_free()
    await process_frame
    print("GAMECUE BINDING OK")
    quit()
'''


def godot_check(root, project, folder, engine):
    wrong = root / "Other"
    wrong.mkdir()
    (wrong / "manifest.json").write_bytes((folder / "manifest.json").read_bytes())
    (wrong / "StoryModel.sha256").write_bytes(b"Z" * 81)
    (project / "probe.gd").write_text(GODOT_CHECK, "utf-8", newline="\n")
    env = dict(os.environ, **{key: str(root) for key in (
        "HOME", "TEMP", "TMP", "TMPDIR", "USERPROFILE", "APPDATA", "LOCALAPPDATA",
        "XDG_DATA_HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME")})
    result = subprocess.run([engine, "--headless", "--path", project, "--script", "res://probe.gd"],
                            cwd=root, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, timeout=30, env=env,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    log = result.stdout.decode("utf-8", "replace")
    require(result.returncode == 0 and "ERROR:" not in log and "GAMECUE BINDING OK" in log, log[:1800])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--developer", type=Path, default=HERE.parents[1])
    parser.add_argument("--scratch", type=Path)
    parser.add_argument("--engine", type=Path, help="Optional trusted Godot 4.8 console for a headless check")
    args = parser.parse_args()
    with TemporaryDirectory(dir=args.scratch) as temp:
        root = Path(temp).resolve()
        with patch.object(subprocess, "Popen", side_effect=AssertionError("Unexpected process")):
            project, folder = checks(args.developer.resolve(strict=True), root)
        if args.engine:
            godot_check(root, project, folder, args.engine.resolve(strict=True))
    print("Sample binding checks passed" + (" with Godot" if args.engine else ""))


if __name__ == "__main__":
    main()
