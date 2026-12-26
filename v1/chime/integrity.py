"""Validate the small authenticated input set for the Windows Third Chime export."""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import re

EDITOR = {
    "Godot_v4.8-stable_win64_console.exe": "ed6b4ff9746751385a42427bc2000307002a220d3672a9aed9c0fea44669527e",
    "Godot_v4.8-stable_win64.exe": "8c7728414c31641c0ce9411dc0e00f2f06915890d7fbf94e63b6592379ee491c",
}
TEMPLATE = "582330ed96d4981bc408e6db5cf2c46033c5e46c43254f229a6ab1ee1711f9eb"
GODOT_NOTICES = {
    "Godot-COPYRIGHT.txt": "6acd88cfabbcdca0e435cb90b2f90145e06bdd84231b63a420a9ee3585f1a07a",
    "Godot-LICENSE.txt": "b0435e3b3e4e55238f05f4b306f30524a1b2e20147810d436eaa554fa6855c80",
}
GENERATOR = "0a712f227490527cc86dfa6f8e82f75dfb20655879f471ca4e9ff654f42e8995"
WORKER = "f9d92404184b8b11a94189d7654a7b7b4311b6a490607b65001a9c7356f25d16"
MANIFEST = "67d6cbc599d1da21c1a16662cd1d24c741cd1a6a5995583d19983302396bac87"
STORY_NOTICES = {
    "AUTHORS.md": "5644faaaf6cdc1f0b81fe03f0d5151e239c2306b42906a583d6d212f17979fe3",
    "ggml-LICENSE.txt": "94f29bbed6a22c35b992c5c6ebf0e7c92f13b836b90f36f461c9cf2f0f1d010d",
    "LICENSE": "e25e303e4d90fc15167dd38d826d0e523e690db0fd935eecd084b26e95787f1b",
    "LICENSE-LLVM-OpenMP": "fdad1758a9e1f9d5a81e18879b3406772115edc92c24bfa36b70c654f325e8e4",
    "llama.cpp-LICENSE.txt": "94f29bbed6a22c35b992c5c6ebf0e7c92f13b836b90f36f461c9cf2f0f1d010d",
    "NOTICE": "9545523d8a3e6bdc0a171afafae1a6a2d13885546b5714308d62e8bbc0d06d68",
    "Qwen-LICENSE.txt": "832dd9e00a68dd83b3c3fb9f5588dad7dcf337a0db50f7d9483f310cd292e92e",
    "THIRD-PARTY.md": "a75679b2c907fb11d369024e92e9459722ec841777b885320cf3ec6ffc1f885f",
}


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        h = sha256()
        while data := stream.read(1024 * 1024):
            h.update(data)
        return h.hexdigest()


def isolated(root):
    root.mkdir(exist_ok=True, parents=True)
    return dict(os.environ, APPDATA=str(root), LOCALAPPDATA=str(root), TEMP=str(root), TMP=str(root),
                USERPROFILE=str(root), HOME=str(root), XDG_CONFIG_HOME=str(root),
                XDG_DATA_HOME=str(root), XDG_CACHE_HOME=str(root))


def pin(path, expected):
    if path.is_symlink() or not path.is_file() or path.resolve(strict=True) != path or digest(path) != expected:
        raise ValueError(f"Missing or mismatched input {path.name}")


def tree(root):
    return {p.relative_to(root).as_posix(): digest(p) for p in sorted(root.rglob("*")) if p.is_file()}


def verify_story(root):
    pin(root / "manifest.json", MANIFEST)
    manifest = json.loads((root / "manifest.json").read_bytes())
    if (root / "StoryWorker.sha256").read_text("ascii").strip() != WORKER:
        raise ValueError("Story worker record mismatch")
    expected = {"StoryWorker.exe": WORKER, "manifest.json": MANIFEST,
                "StoryWorker.sha256": digest(root / "StoryWorker.sha256")}
    expected.update({"assets/" + key: value for key, value in manifest["assets"].items()})
    expected.update({"Licenses/" + key: value for key, value in STORY_NOTICES.items()})
    names = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
    if names != expected.keys():
        raise ValueError("Unexpected or incomplete GameCueStory distribution")
    for name, expected_sha in expected.items():
        pin(root / name, expected_sha)
    return manifest["model"]["sha256"]


def developer(root):
    # Consume only the sample's inputs, even when other SDK modules are present.
    index = root / "SHA256SUMS.txt"
    hashes = {}
    for line in index.read_text("utf-8").splitlines():
        entry = re.fullmatch(r"([a-f0-9]{64})  (.+)", line)
        if not entry or entry[2] in hashes:
            raise ValueError("Invalid or duplicate entry in the Developer ledger")
        hashes[entry[2]] = entry[1]
    required = {"README.md", "performance/sample/build.py", "performance/runtime/gesture_performance.gd",
                "direction/runtime/gesture_direction.gd", "tendency/runtime/gesture_tendency.gd",
                "habits/runtime/gesture_habits.gd", "habits/retention/runtime/gesture_retention.gd",
                "habits/studio/studio.gch", "DevKit/gesture/NOTICE", "DevKit/acting/NOTICE"}
    required.update("DevKit/Godot/addons/gamecue_reader/" + name for name in
                    ("story_advisor.gd", "story_worker.gd", "local_story_wire.gd", "gesture_player.gd",
                     "gesture_weights.gd", "gesture_recollection.gd", "LICENSE.txt", "NOTICE.txt"))
    required.update("DevKit/Godot/samples/lantern_" + name + ".gd" for name in ("actor", "ink", "art", "page"))
    required.update("habits/play/sample/" + name for name in
                    ("chime.gd", "chime.tscn", "chime_slot.gd", "chime_ledger.gd", "chime_actor.gd"))
    for name in sorted(required):
        pin(root / name, hashes.get(name))
    generator = (root / "performance/sample/build.py").read_bytes().replace(b"\r\n", b"\n")
    if sha256(generator).hexdigest() != GENERATOR:
        raise ValueError("Review changes to the sample generator before exporting")
    header = (root / "README.md").read_text("utf-8").splitlines()[0]
    match = re.match(r"# GameCue AI (1\.0\.\d+(?:-[a-z0-9.]+)?) ", header)
    if not match:
        raise ValueError("Expected an assembled GameCue AI 1.0 Developer directory")
    return {"version": match[1], "developer_sha256": digest(index),
            "profile_sha256": hashes["habits/studio/studio.gch"],
            "performance_sha256": hashes["performance/runtime/gesture_performance.gd"]}
