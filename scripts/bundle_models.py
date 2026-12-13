"""Prepare an immutable deployment from local files. Never contacts a model hub."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import time


def publish_folder(stage, destination):
    # Windows may hold a directory while newly written binaries are indexed.
    for delay in (0.05, 0.15, 0.35):
        try:
            stage.rename(destination)
            return
        except PermissionError:
            time.sleep(delay)
    shutil.copytree(stage, destination)


def create(destination, *, chat=None, intent=None, storage="packed", threads=4, runtime="llama.cpp"):
    if storage not in ("packed", "sidecar") or not 1 <= threads <= 8:
        raise ValueError("Invalid storage or CPU thread budget.")
    if not chat and not intent:
        raise ValueError("An offline-only deployment needs no model bundle.")
    destination = Path(destination).resolve()
    if destination.exists():
        raise FileExistsError("Select a new deployment directory to avoid mixing model versions.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    manifest = dict(version=1, runtime=runtime, storage=storage, threads=threads)
    with tempfile.TemporaryDirectory(dir=destination.parent) as temporary:
        stage = Path(temporary) / "gamecue"
        stage.mkdir()
        for key, source in (("intent", intent), ("generate", chat)):
            if source is None:
                continue
            source = Path(source).resolve(strict=True)
            suffix = source.suffix.lower()
            if runtime == "llama.cpp" and suffix != ".gguf":
                raise ValueError("The llama.cpp adapter expects GGUF.")
            if not suffix[1:].isalnum() or len(suffix) > 16:
                raise ValueError("Expected a simple model extension.")
            name = key + suffix
            digest = hashlib.sha256()
            with source.open("rb") as src, (stage / name).open("xb") as dst:
                first = src.read(4)
                if len(first) < 4 or (runtime == "llama.cpp" and first != b"GGUF"):
                    raise ValueError("Invalid model header.")
                dst.write(first)
                digest.update(first)
                while block := src.read(1024 * 1024):
                    dst.write(block)
                    digest.update(block)
                manifest[key] = {"file": name, "sha256": digest.hexdigest(), "bytes": dst.tell()}
        (stage / "bundle.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        publish_folder(stage, destination)
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("destination", type=Path)
    parser.add_argument("--chat", type=Path)
    parser.add_argument("--intent", type=Path)
    parser.add_argument("--storage", choices=("packed", "sidecar"), default="packed")
    parser.add_argument("--runtime", default="llama.cpp")
    parser.add_argument("--threads", type=int, default=4)
    args = parser.parse_args()
    print(json.dumps(create(**vars(args)), indent=2))
