"""Isolated CPU encoder for the audited GameCue Windows x64 runtime."""
from __future__ import annotations

from hashlib import sha256
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import tempfile


# Windows x64 Godot 4.8 stable and the GameCue CPU adapter with llama.cpp b13171.
# The runtime pin covers every staged DLL and the extension manifest by name and bytes.
EDITOR = "8c7728414c31641c0ce9411dc0e00f2f06915890d7fbf94e63b6592379ee491c"
CONSOLE = "ed6b4ff9746751385a42427bc2000307002a220d3672a9aed9c0fea44669527e"
RUNTIME = "cb928946ebe1343beedd9872d46eac3997d7d8034f9c7723c5620540ddfb14e9"
DRIVER = Path(__file__).resolve().with_name("encoder_driver.gd")
WIDTH_LIMIT = 2048
# Keep the discovery contract identical in the source checkout and extracted developer kit.
CATALOG = DRIVER.with_name("encoder_catalog.py")
if not CATALOG.is_file():
    CATALOG = DRIVER.parent.parent / "adaptation/catalog.py"
_spec = importlib.util.spec_from_file_location("gamecue_encoder_catalog", CATALOG)
catalog = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(catalog)


class Blocked(ValueError):
    """A missing prerequisite. Never try a different executable from PATH."""


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True,
                      separators=(",", ":")).encode()


def fingerprint(value):
    return sha256(canonical(value)).hexdigest()


def plain_path(path):
    path = Path(path)
    if (path.drive.startswith("\\\\") or str(path).startswith(("\\\\", "//"))
            or ":" in str(path)[len(path.drive):] or (os.name == "nt" and path.is_reserved())):
        raise ValueError("local-path-required")
    if path.is_symlink() or (path.exists() and
            getattr(path.lstat(), "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
        raise ValueError("linked-file")
    return path


def inspect_model(path, *, metadata=False):
    """Check metadata, tensor bounds and single-file provenance before invoking native code."""
    path = plain_path(path)
    try:
        model = catalog.inspect(path)
    except catalog.Incompatible as exc:
        raise ValueError(str(exc).replace("_", "-")) from None
    if model["role"] != "encoder" or model["format"] != "GGUF":
        raise ValueError("expected-gguf-encoder")
    if model["dimension"] > WIDTH_LIMIT:
        raise Blocked("unsupported-dimension")
    return model if metadata else model["sha256"]


def identity():
    return {"editor": EDITOR, "runtime": RUNTIME, "driver": digest(DRIVER),
            "adapter": digest(Path(__file__))}


def _runtime_files(folder):
    files = {}
    for path in folder.iterdir():
        if path.suffix.lower() not in (".dll", ".gdextension"):
            continue
        if not plain_path(path).is_file() or not re.fullmatch(r"[a-z0-9._-]+", path.name):
            raise Blocked("unapproved-runtime")
        files[path.name] = path
    if fingerprint({name: digest(file) for name, file in files.items()}) != RUNTIME:
        raise Blocked("unapproved-runtime")
    return files


def _approved(engine, runtime):
    if engine is None and runtime is None:
        return None
    if not engine or not runtime:
        raise Blocked("missing-tools")
    engine, runtime = plain_path(engine), plain_path(runtime)
    if not engine.is_file() or not runtime.is_dir():
        raise Blocked("missing-tools")
    if engine.name.endswith("_console.exe"):
        if digest(engine) != CONSOLE:
            raise Blocked("unapproved-engine")
        engine = plain_path(engine.with_name(engine.name.removesuffix("_console.exe") + ".exe"))
    if not engine.is_file() or engine.suffix.lower() != ".exe" or digest(engine) != EDITOR:
        raise Blocked("unapproved-engine")
    return engine.resolve(), _runtime_files(runtime.resolve())


def _normalize(row):
    if (not isinstance(row, list) or not 1 <= len(row) <= WIDTH_LIMIT
            or any(type(value) not in (int, float) or not math.isfinite(value) for value in row)):
        raise ValueError("invalid-vector")
    norm = math.sqrt(math.fsum(value * value for value in row))
    if not math.isfinite(norm) or norm <= 0:
        raise ValueError("invalid-vector")
    return [value / norm for value in row]


def decode(lines, texts):
    """Validate the exact request sequence, feature width and pooling before any cache write."""
    results = []
    width = pooling = None
    for line, text in zip(lines, texts, strict=True):
        if len(line) > 64 * 1024:
            raise ValueError("invalid-vector")
        key, mode, row = json.loads(line)
        if key != sha256(text.encode()).hexdigest():
            raise ValueError("request-mismatch")
        if type(mode) is not int or mode not in (1, 2, 3) or pooling and mode != pooling:
            raise ValueError("pooling-mismatch")
        vector = _normalize(row)
        if width and len(vector) != width:
            raise ValueError("dimension-mismatch")
        width, pooling = len(vector), mode
        results.append(vector)
    if not results:
        raise ValueError("empty-batch")
    return {"dimension": width, "pooling": pooling}, results


def _stage(approved, work, driver_sha):
    engine, files = approved
    exe = work / "godot.exe"
    shutil.copyfile(engine, exe)
    if digest(exe) != EDITOR:
        raise Blocked("unapproved-engine")
    (work / "_sc_").touch()
    project = work / "kit"
    native = project / "addons/gamecue_ai/native"
    native.mkdir(parents=True)
    for name, source in files.items():
        shutil.copyfile(source, native / name)
    _runtime_files(native)
    (project / ".godot").mkdir()
    (project / ".godot/extension_list.cfg").write_text(
        "res://addons/gamecue_ai/native/gamecue.gdextension\n", encoding="utf-8")
    (project / "project.godot").write_text(
        "config_version=5\n[threading]\nworker_pool/max_threads=2\n", encoding="utf-8")
    driver = project / "encoder_driver.gd"
    shutil.copyfile(DRIVER, driver)
    if digest(driver) != driver_sha:
        raise Blocked("driver-changed")
    return exe, project


def _launch(exe, project, count):
    root = str(project.parent)
    system = os.environ["SystemRoot"]
    env = {name: root for name in ("TEMP", "TMP", "USERPROFILE", "LOCALAPPDATA", "APPDATA")}
    env.update(SystemRoot=system, WINDIR=system, PATH=str(Path(system) / "System32"))
    try:
        result = subprocess.run(
            [exe, "--headless", "--path", project, "--script", "res://encoder_driver.gd"],
            cwd=project, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, timeout=max(60, 2 * count),
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired:
        raise RuntimeError("encoder-timeout") from None
    if result.returncode:
        raise RuntimeError({4: "incompatible-model", 5: "embedding-failed",
                            7: "unsupported-pooling"}.get(result.returncode, "engine-failed"))


class Host:
    def __init__(self, engine, runtime, scratch):
        self.approved = _approved(engine, runtime)
        self.scratch = scratch
        self.identity = identity()

    def encode(self, source, expected, texts, threads):
        if not self.approved:
            raise Blocked("missing-tools")
        if os.name != "nt":
            raise Blocked("windows-x64-required")
        engine, files = self.approved
        if source.parent in (engine.parent, files["gamecue.dll"].parent):
            raise Blocked("separate-tools-from-models")
        # Never run in the model folder or inherit DLL search paths from it.
        with tempfile.TemporaryDirectory(dir=self.scratch) as folder:
            exe, kit = _stage(self.approved, Path(folder), self.identity["driver"])
            job = {"model": str(source), "threads": threads, "inputs": texts}
            (kit / "job.json").write_bytes(canonical(job))
            if inspect_model(source) != expected:
                raise ValueError("source-changed")
            _launch(exe, kit, len(texts))
            if digest(source) != expected:
                raise ValueError("source-changed")
            with (kit / "vectors.jsonl").open(encoding="utf-8") as stream:
                return decode(stream, texts)
