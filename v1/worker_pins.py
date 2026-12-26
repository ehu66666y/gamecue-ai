"""Bind the two rebuilt workers to the offline kit without editing prior evidence."""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD = {
    "worker": "5762f14f6b56dea77043cc6dc40983cd87a1bbf78a5993b0fec6aae5b9096ef2",
    "manifest": "1af40e8dd133bccdc8ac70c4604a5f67f63d109129d072499fa59939a0c8f8b7",
    "adapter": "6559ba391df9fba94b75a183dd3332b162a52cf7504cfd0134de130bc6bab0a8",
    "receipt": "4949f87d56b201b171394e87034e118c1f3312fd29bfaad44ccbed4d23d831fd",
}
NEW = {
    "worker": "f9d92404184b8b11a94189d7654a7b7b4311b6a490607b65001a9c7356f25d16",
    "manifest": "67d6cbc599d1da21c1a16662cd1d24c741cd1a6a5995583d19983302396bac87",
    "adapter": "00e65d069ce26f3db4e2f5e6937c2dc3c12921d45c42502c87aed42a1fa19ab5",
    "receipt": "5cd16fda6f5200952e0ce9d892d487d6d064f02e75152fbde7ffaaf354da5e39",
}
SOURCES = {
    "DevKit/stage/worker.cpp": "211a9c997a2c1a62b522e0edfa8b07c9a2c0efa37f0c4236aa9d9f31c37ee512",
    "autostory/source/worker.cpp": "817fea3abb7b236ea8ed7356d7b7aa8756321c2f7c886a8b96e348135462fcbe",
}
STORY = {
    "StoryWorker.exe": "worker",
    "manifest.json": "manifest",
    "StoryWorker.sha256": "receipt",
}
USERS = {
    "adaptation/tools.json": ("worker", "manifest", "receipt"),
    "autostory/autostory.py": ("worker", "manifest", "adapter"),
    "DevKit/CSharp/Samples/GameCueLantern.cs": ("worker",),
    "DevKit/Godot/addons/gamecue_reader/story_cast.gd": ("worker",),
    "DevKit/Godot/samples/lantern_shop.gd": ("worker",),
    "DevKit/recollection/check.py": ("worker",),
    "DevKit/stage/check.py": ("manifest",),
    "habits/play/sample/chime.gd": ("worker",),
    "performance/check.py": ("worker", "manifest"),
    "round2/swap_check.py": ("worker", "manifest"),
}


def install(files, module, digest, replace):
    source = module("gamecue_worker_sources", HERE / "worker/source.py")
    source.install(files)
    for name, pin in SOURCES.items():
        if digest(files[name]) != pin:
            raise ValueError("Rebuild and verify the workers for " + name)
    pins = "adaptation/tools.json"
    before = digest(files[pins])
    for key, roles in USERS.items():
        for role in roles:
            replace(files, key, OLD[role], NEW[role])
    replace(files, "adaptation/prepare.py", before, digest(files[pins]))


def bind(tools, release, safe):
    """Take the three changed Story files and adapter only. No gguf or local settings."""
    root = release.resolve(strict=True)
    entries = {("Tools/story/" + name, "GameCueStory/" + name): role for name, role in STORY.items()}
    entries["autostory/StoryAdapter.exe", "StoryAdapter.exe"] = "adapter"
    for (target, name), role in entries.items():
        if sha256(tools[target]).hexdigest() != OLD[role]:
            raise ValueError("Unexpected native source " + target)
        data = safe(root, name)
        if sha256(data).hexdigest() != NEW[role]:
            raise ValueError("Unexpected new binary " + name)
        tools[target] = data
