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
MOCK_MODEL = b"synthetic story fixture\x00keep outside sample"


def require(ok, label):
    if not ok:
        raise AssertionError(label)


def digest(data):
    return sha256(data).hexdigest()


def read(path):
    return path.read_text(encoding="utf-8")


def refused(dev, out, engine="godot", **options):
    try:
        build(dev, out, engine, **options)
    except ValueError:
        require(not out.exists(), "rejected input created a project")
        return
    raise AssertionError("Expected a binding rejection")


def fixture(dev, folder):
    """Use the real directory/receipt verifier with tiny, isolated fixture pins."""
    api = kit_module(dev, "autostory/autostory.py")["verify_story"].__globals__
    model = MOCK_MODEL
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


def review_checks(dev, root, story, motion, gd, cs):
    """Bind a synthetic, pinned table. Use real generated code, never launch the fixture."""
    bad = root / "rejected"
    source = root / "private 语气 & cues.gcvm"
    raw = b"GCVM1\nQuiet-2.0\t-\nclear\t?\nemphatic\t+\nsoft_voice\t-\n"
    source.write_bytes(raw)
    pin = digest(raw)
    directed = dict(delivery=source, delivery_sha256=pin.upper())
    for engine in ("godot", "unity"):
        refused(dev, bad, engine, accent=True)
        refused(dev, bad, engine, **directed, **motion)
        refused(dev, bad, engine, **story, delivery=source)
        refused(dev, bad, engine, **story, delivery_sha256=pin)
        refused(dev, bad, engine, **story, delivery=source, delivery_sha256=pin[:-1])
        refused(dev, bad, engine, **story, delivery=source, delivery_sha256="0" * 64)
        refused(dev, bad, engine, story=story["story"], manifest_sha256="0" * 64, **directed)
    maximum = b"GCVM1\n" + b"".join(f"{i:032}\t+\n".encode() for i in range(4096))
    for invalid in (b"", b"GCVM1\n", b"GCVM2\nA\t+\n", b"\xef\xbb\xbf" + raw, raw[:-1], raw + b"\n",
                    raw.replace(b"\n", b"\r\n"), raw + b"z\tX\n", raw + b"z\t+\t?\n",
                    b"GCVM1\nz\t-\na\t+\n", b"GCVM1\na\t+\na\t-\n", b"GCVM1\n\t+\n",
                    b"GCVM1\n" + b"a" * 33 + b"\t+\n", b"GCVM1\n\xc3\xa9\t-\n",
                    b'GCVM1\n";quit()#\t+\n', b"GCVM1\na\\n\t-\n", b"GCVM1\na\x00\t-\n",
                    maximum + b"x\t?\n", b"A" * 163841):
        source.write_bytes(invalid)
        refused(dev, bad, **story, delivery=source, delivery_sha256=digest(invalid))

    # Even the largest valid table must fit both engines' generated literals.
    source.write_bytes(maximum)
    for engine in ("godot", "unity"):
        project = root / ("max-" + engine)
        build(dev, project, engine, **story, delivery=source, delivery_sha256=digest(maximum))
        helper = read(project / ("samples/story_binding.gd" if engine == "godot" else "GameCueStoryBinding.cs"))
        require(json.dumps(maximum.decode("ascii")) in helper and digest(maximum) in helper and
                json.loads(read(project / "binding.json"))["delivery"]["rows"] == 4096,
                "truncated maximum GCVM1 table")
    source.write_bytes(raw)
    for engine, standard in (("godot", gd), ("unity", cs)):
        is_godot = engine == "godot"
        original = json.loads(read(standard / "binding.json"))
        require("review" not in original and "delivery" not in original, "changed ordinary receipt")
        for mode in ("accent", "directed"):
            project = root / (mode + "-" + engine)
            options = directed if mode == "directed" else {}
            # Check both implicit Accent on Godot and an explicit --accent with --delivery on Unity.
            build(dev, project, engine, **story, **motion, accent=mode == "accent" or not is_godot, **options)
            expected = dict(original, review=mode)
            if options:
                expected["delivery"] = {"format": "GCVM1", "sha256": pin, "rows": 4}
            require(json.loads(read(project / "binding.json")) == expected, "changed story or motion pin")
            helper = read(project / ("samples/story_binding.gd" if is_godot else "GameCueStoryBinding.cs"))
            scene = read(project / "samples/chime.gd") if is_godot else helper
            if is_godot:
                call = ("worker.start_directed(directory, SEAL, StoryBinding.DELIVERY, StoryBinding.DELIVERY_SHA256)"
                        if options else "worker.start_accent(directory, SEAL)")
                guard = "if not StoryBinding.matches(directory):"
            else:
                call = ("worker.StartDirected(directory, WorkerSha256, Delivery, DeliverySha256)"
                        if options else "worker.StartAccent(directory, WorkerSha256)")
                guard = 'Matches(Path.Combine(directory, "StoryModel.sha256"), 81, ModelSealSha256)'
            require(guard in scene and call in scene and scene.index(guard) < scene.index(call)
                    and scene.lower().count("worker.start") == 1, "missing pin guard or fallback start")
            require(all(x in helper for x in (original["story"]["manifestSha256"],
                                               original["story"]["modelSealSha256"])) and
                    original["story"]["workerSha256"] in scene, "unpinned review")
            require((json.dumps(raw.decode("ascii")) in helper) == bool(options) and
                    (pin in helper) == bool(options), "escaped GCVM1 or digest mismatch")
            for item in project.rglob("*"):
                if item.is_file():
                    data = item.read_bytes()
                    require(item.suffix.lower() not in (".exe", ".gguf", ".gcvm") and
                            source.name.encode() not in data and story["story"].name.encode() not in data and
                            MOCK_MODEL not in data and raw not in data, "private input copied to " + item.name)
    require(source.read_bytes() == raw, "edited input table")
    prior = (gd / "binding.json").read_bytes()
    try:
        build(dev, gd, "godot", **story, **directed)
    except FileExistsError:
        require((gd / "binding.json").read_bytes() == prior, "changed existing sample")
    else:
        raise AssertionError("overwrote existing sample")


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
    ferry = root / "default-unity"
    build(dev, ferry, "unity")
    require(not (ferry / "GameCueStoryBinding.cs").exists() and not (ferry / "binding.json").exists() and
            (ferry / "Runtime/GestureWeights.cs").read_bytes() ==
            (dev / "DevKit/CSharp/Runtime/GestureWeights.cs").read_bytes(), "changed Ferry defaults")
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
                                        "modelSha256": digest(MOCK_MODEL), "modelSealSha256": digest(saved)},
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
        review_checks(dev, root, story, motion, gd, cs)
        return gd, folder


GODOT_CHECK = '''extends SceneTree
const Binding := preload("res://samples/story_binding.gd")
const Chime := preload("res://samples/chime.tscn")
const Player := preload("res://addons/gamecue_reader/gesture_player.gd")
const Wire := preload("res://addons/gamecue_reader/local_story_wire.gd")


func _initialize() -> void:
    _run.call_deferred()


func _run() -> void:
    var story := ProjectSettings.globalize_path("res://").path_join("../Story fixture").simplify_path()
    var expect_match := OS.get_name() == "Windows"
    if Binding.matches(story) != expect_match or Binding.matches("relative") or not Player.new(1).is_ready():
        push_error("Binding or GCG1 rejected")
        quit(1)
        return
    var script: Script = Binding
    var constants := script.get_script_constant_map()
    if constants.has("DELIVERY"):
        var hints := Wire.read_delivery(constants.DELIVERY, constants.DELIVERY_SHA256)
        var small := {"Quiet-2.0":-1, "clear":0, "emphatic":1, "soft_voice":-1}
        if (hints.size() != 4096 and hints != small) or not Wire.read_delivery(
                constants.DELIVERY + "x", constants.DELIVERY_SHA256).is_empty():
            push_error("Generated GCVM1 literal or pin failed")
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
    wrong.mkdir(exist_ok=True)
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
    require(result.returncode == 0 and "ERROR:" not in log and "GAMECUE BINDING OK" in log,
            project.name + " " + log[:1800])


CS_CHECK = '''using System;
using LSM.GameAI;
using Binding = GameCueSamples.GameCueStoryBinding;

class Probe
{
    static void Main()
    {
        var hints = LocalStoryWire.ReadDelivery(Binding.Delivery, Binding.DeliverySha256);
        if (hints == null || (hints.Count != 4096 && (hints.Count != 4 || hints["Quiet-2.0"] != -1 ||
            hints["clear"] != 0 || hints["emphatic"] != 1 || hints["soft_voice"] != -1)) ||
            LocalStoryWire.ReadDelivery(Binding.Delivery + "x", Binding.DeliverySha256) != null)
            throw new Exception("Generated GCVM1 literal or pin failed");
        Console.WriteLine("GAMECUE BINDING OK");
    }
}
'''


def dotnet_check(dev, project, sdk):
    # Reuse the kit's isolated, source-free NuGet configuration. Compile only
    # the worker API and the actual generated helper, without the Unity editor.
    compiler = kit_module(dev, "performance/accent/check.py")
    target = project / "probe"
    target.mkdir()
    runtime = project / "Runtime"
    for path in (project / "GameCueStoryBinding.cs", runtime / "StoryAdvisor.cs",
                 runtime / "StoryWorker.cs", runtime / "LocalStoryWire.cs"):
        (target / path.name).write_bytes(path.read_bytes())
    (target / "Probe.cs").write_text(CS_CHECK, "utf-8", newline="\n")
    output = compiler["compile_project"](target, sdk)
    log = compiler["run"](target, sdk, output / "StoryWorker.dll")
    require("GAMECUE BINDING OK" in log, log[:1800])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--developer", type=Path, default=HERE.parents[1])
    parser.add_argument("--scratch", type=Path)
    parser.add_argument("--engine", type=Path, help="Optional trusted Godot 4.8 console for a headless check")
    parser.add_argument("--dotnet", type=Path, help="Optional trusted .NET 10 SDK for a C# binding check")
    args = parser.parse_args()
    dev = args.developer.resolve(strict=True)
    with TemporaryDirectory(dir=args.scratch) as temp:
        root = Path(temp).resolve()
        with patch.object(subprocess, "Popen", side_effect=AssertionError("Unexpected process")):
            project, folder = checks(dev, root)
        if args.engine:
            for sample in (project, root / "accent-godot", root / "directed-godot", root / "max-godot"):
                godot_check(root, sample, folder, args.engine.resolve(strict=True))
        if args.dotnet:
            for sample in (root / "directed-unity", root / "max-unity"):
                dotnet_check(dev, sample, args.dotnet.resolve(strict=True))
    hosts = [name for name, enabled in (("Godot", args.engine), (".NET", args.dotnet)) if enabled]
    print("Sample binding checks passed" + (" with " + " and ".join(hosts) if hosts else ""))


if __name__ == "__main__":
    main()
