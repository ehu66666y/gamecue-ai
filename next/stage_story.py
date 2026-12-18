"""Prepare sample sources bound to a verified local story worker. No inference or downloads."""
from __future__ import annotations

import argparse
from hashlib import sha256
from types import ModuleType
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
SOURCE = HERE / "Developer"
GD = "Godot/addons/gamecue_reader/"
INDEX_SHA = "c90bf53ed5eb8c61e118ca6606313fa818e2c1a18c700dcb57d35752cd62bc3f"
RUNTIME_SHA = "30b59b3c05fb6bae5fcb2d73469362261a1384d0d1d8148f87ede015f871b476"
BINDINGS = (
    "Godot/samples/lantern_shop.gd",
    GD + "story_cast.gd",
    "CSharp/Samples/GameCueLantern.cs",
    "ThirdChime/samples/chime.gd",
)


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def trusted(name, local, expected):
    # Import only these two files from the repository. Neither directory
    # supplied on the command line is an import path.
    script = (SOURCE / local).resolve(strict=True)
    check(script.is_relative_to(SOURCE) and script.relative_to(SOURCE).as_posix() == local,
          "redirected trusted helper")
    data = script.read_bytes()
    check(sha256(data).hexdigest() == expected,
          "changed trusted helper " + local)
    # Execute the bytes just checked, bypassing any local bytecode cache.
    module = ModuleType(name)
    module.__file__ = str(script)
    exec(compile(data, str(script), "exec"), vars(module))
    return module


story = trusted("stage_verified_story", "autostory/autostory.py",
                "eb23624af91a25216afa9fccdb9bda84e4997f5a139d22d2222035ef3203e83f")
chime = trusted("stage_verified_chime", "habits/play/build.py",
                "e6cf1da354d87e8a6a8a3000a2952e2dd128bf299a8af4ebe87d7c59ec6666e2")


def copy_sources(kit, dest):
    # Never copy the developer's Models, cache, raw source data or local changes.
    pins = json.loads(story._read(HERE / "files.json", 1 << 20, INDEX_SHA))
    runtime = json.loads(story._read(HERE / "reader/runtime.json", 1 << 20, RUNTIME_SHA))
    for path, digest in runtime.items():
        key = "DevKit/" + path
        if key in pins:
            check(pins[key] == digest, "build and runtime disagree on " + key)
        pins[key] = digest
    selected = ("DevKit/CSharp/", "DevKit/Godot/")
    for key, hex_digest in pins.items():
        if not key.startswith(selected):
            continue
        item = story._local(kit / key)
        check(item.is_relative_to(kit) and item.relative_to(kit).as_posix() == key, "path outside kit")
        data = story._read(item, 32 << 20, hex_digest)
        target = dest / key.removeprefix("DevKit/")
        target.parent.mkdir(exist_ok=True, parents=True)
        with target.open("xb") as handle:
            handle.write(data)

    # Third Chime pulls artwork, weights and shared scripts from this checkout.
    # Write exactly the checked bytes, once, into the unpublished project.
    project = dest / "ThirdChime"

    def copy_checked(source, target):
        check(source.is_relative_to(SOURCE) and target.is_relative_to(project), "bad Chime path")
        key = source.relative_to(SOURCE).as_posix()
        check(key in pins, "unlisted Chime source " + key)
        data = story._read(source, 32 << 20, pins[key])
        with target.open("xb") as stream:
            stream.write(data)

    chime.build(SOURCE / "DevKit", project, copyfile=copy_checked)


def replace(path, old, new):
    buf = path.read_bytes()
    check(buf.count(old) == 1, "sample binding changed in " + path.name)
    path.write_bytes(buf.replace(old, new))


def bind(dest, worker_pin):
    for name in BINDINGS:
        replace(dest / name, story.WORKER_SHA.encode("ascii"), worker_pin.encode("ascii"))
    # In the editor the model is a sibling, outside res://. Exports use the
    # unchanged default of GameCueStory next to the game executable.
    for name in ("lantern_shop.gd", "cast_host.gd"):
        replace(dest / "Godot/samples" / name, b'var worker_directory := ""',
                b'var worker_directory := ProjectSettings.globalize_path("res://").path_join("../GameCueStory").simplify_path() if OS.has_feature("editor") else ""')
    return {key: sha256((dest / key).read_bytes()).hexdigest() for key in BINDINGS}


def copy_runtime(origin, destination, manifest, approved):
    # The first verification rejected unexpected members and links. Keep the
    # exact layout and read back the new copy before making the output visible.
    destination.mkdir()
    names = ["StoryWorker.exe", "StoryWorker.sha256", "manifest.json"]
    if approved["workerSha256"] == story.ADAPTER_SHA:
        names.append("StoryModel.sha256")
    names += ["Licenses/" + name for name in story.LICENSES]
    description = json.loads(story._read(origin / "manifest.json", 1 << 20, manifest))
    names += ["assets/" + name for name in description["assets"]]
    for name in names:
        source = story._local(origin / name)
        check(source.is_relative_to(origin) and source.relative_to(origin).as_posix() == name, "bad worker path")
        path = destination / name
        path.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(source, path)
    got = story.verify_story(destination, expected_manifest_sha256=manifest)
    check(got == approved, "worker changed while copying")


def stage(kit, origin, manifest, out):
    kit, origin = story._local(kit), story._local(origin)
    out = story._local(out, new=True)
    for base in (kit, origin, SOURCE):
        check(not out.is_relative_to(base), "choose a new sibling outside the kit and runtime")
    approved = story.verify_story(origin, expected_manifest_sha256=manifest)
    with TemporaryDirectory(dir=out.parent, prefix="gamecue-stage-") as folder:
        dest = Path(folder) / "export"
        dest.mkdir()
        copy_sources(kit, dest)
        files = bind(dest, approved["workerSha256"])
        copy_runtime(origin, dest / "GameCueStory", approved["manifestSha256"], approved)
        record = {"format": "gamecue-story-binding-v1", **approved, "bindings": files,
                  "testedInference": False}
        (dest / "binding.json").write_bytes((json.dumps(record, sort_keys=True, indent=2) + "\n").encode())
        story._local(out, new=True)
        dest.rename(out)
    return record


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, required=True, help="built Developer directory containing DevKit")
    parser.add_argument("--story", type=Path, required=True, help="verified GameCueStory folder")
    parser.add_argument("--manifest-sha256", required=True, help="manifest digest from the trusted build record")
    parser.add_argument("--out", type=Path, required=True, help="new sibling folder under an existing local directory")
    args = parser.parse_args()
    try:
        record = stage(args.kit, args.story, args.manifest_sha256, args.out)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print("Staged sample sources and runtime. Check your game before publishing.")
    print("Worker", record["workerSha256"], "model", record["modelSha256"])
