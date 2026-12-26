"""Build GameCue 1.0 locally. Input is the read-only, ledger-checked 0.9.7 tree."""
from __future__ import annotations

import argparse
from hashlib import sha256
import importlib.util
import json
from pathlib import Path, PurePosixPath
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "next"
VERSION = "1.0.0-rc.2"
LEGACY = "513245aa3e025ac23bd39f17fd0f3bd2de02a0bc4d145bb20317637f045b1a75"
SDK = "DevKit/"
CS = SDK + "CSharp/Runtime/"
GD = SDK + "Godot/addons/gamecue_reader/"
LEDGER = "SHA256SUMS.txt"


def module(name, file):
    spec = importlib.util.spec_from_file_location(name, file)
    item = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(item)
    return item


def digest(raw):
    return sha256(raw).hexdigest()


def ledger(files):
    return "".join(digest(raw) + "  " + key + "\n" for key, raw in sorted(files.items())).encode()


def unique_replace(files, name, before, after):
    original = files[name].decode()
    if original.count(before) != 1:
        raise ValueError(f"Expected a unique anchor in {name}: {before[:70]}")
    files[name] = original.replace(before, after).encode()


def safe(root, name):
    path = PurePosixPath(name)
    if (not path.parts or path.as_posix() != name or path.is_absolute() or ".." in path.parts
            or any(ch in name for ch in "\\:\r\n\0")):
        raise ValueError("Invalid path " + name)
    item = root.joinpath(*path.parts)
    if item.resolve(strict=True) != item or item.is_symlink() or not item.is_file():
        raise ValueError("Expected an ordinary source file " + name)
    return item.read_bytes()


def apply_overlay(files, index):
    # Never glob an inbox, an engine import directory or an experiment.
    seen = {k.casefold() for k in files}
    for group, paths in index.items():
        if group not in ("adaptation", "performance", "performance/accent", "performance/delivery", "sessions", "handbook"):
            raise ValueError("Unknown source directory " + group)
        root = HERE / group / "overlay"
        for name in paths:
            if name.casefold() in seen:
                raise ValueError("Overlapping module " + name)
            files[name] = safe(root, name)
            seen.add(name.casefold())


def skills(files):
    role = "skills/gamecue-models/SKILL.md"
    unique_replace(files, role, "adapt.py --plan --json", "swap.py --plan --json")
    unique_replace(files, role, "adapt.py --json", "swap.py --apply --json")
    unique_replace(files, role, "adapt.py --verify --json", "swap.py --verify --json")
    unique_replace(files, role, "Explain any `blocked` result.",
                   "Read [the plan](../../SWAP.md). Inspect prerequisites, pending conversions and "
                   "per-task decisions. A read-only plan may leave native format checks pending. "
                   "Pass the same non-default state directory to verification, without the recipe. "
                   "Explain any `blocked` result.")
    unique_replace(files, role, "](../../ADAPT.zh-CN.md) for worked commands.", "](../../SWAP.zh-CN.md) for worked commands.")
    role = "skills/gamecue-field/SKILL.md"
    unique_replace(files, role, "## Replacing an existing model",
                   "## Follow edits in one scene\n\n"
                   "Use [the session guide](../../sessions/README.md). Start a draft on input onset. "
                   "Keep the exact preview object through confirmation and settlement. Cancel and undo "
                   "discard pending work. Returning to a previous choice is a fresh preview. "
                   "Check a replaced item, revoked permission and an out-of-order transcript with "
                   "`python -I -B -S sessions/check.py`. For acting, use the [gesture skill](../gamecue-acting/SKILL.md). "
                   "For model changes use the [model skill](../gamecue-models/SKILL.md).\n\n"
                   "## Replacing an existing model")


def assemble(binary=None, *, modules=None):
    source = module("legacy_gamecue_builder", BASE / "build.py")
    files = source.assemble(binary)
    del files[LEDGER]
    if digest(files.pop(SDK + LEDGER)) != LEGACY:
        raise ValueError("Unexpected baseline ledger")
    reader = module("gamecue_reader_extensions", HERE / "reader.py")
    reader.install(files, CS, GD, unique_replace)
    if modules is None:
        modules = json.loads((HERE / "modules.json").read_bytes())
    apply_overlay(files, modules)
    if 'adaptation' in modules:
        module('gamecue_producer', HERE / 'adaptation/producer.py').install(files, unique_replace)
    if "handbook" in modules:
        skills(files)
    if "performance" in modules:
        module("gamecue_workers", HERE / "worker_pins.py").install(files, module, digest, unique_replace)
        module("gamecue_worker_scope", HERE / "performance/worker_scope.py").install(files)
        if "performance/accent" in modules:
            module("gamecue_accent", HERE / "performance/accent/install.py").install(files, CS, GD, unique_replace)
    for lang in ("", ".zh-CN"):
        name = "README" + lang + ".md"
        unique_replace(files, SDK + name, "# GameCue AI 0.9.7", "# GameCue AI " + VERSION)
        rows = files[name].decode().splitlines(keepends=True)
        rows[0] = rows[0].replace("0.9.7", VERSION)
        rows[2] = ("[中文接入手册](GUIDE.zh-CN.md) · [English](README.md)\n" if lang else
                   "[Developer guide](GUIDE.md) · [简体中文](README.zh-CN.md)\n")
        if "handbook" in modules:
            rows[6] = ("[改口与撤销](sessions/README.zh-CN.md) · [换模型](SWAP.zh-CN.md) · "
                       "[角色表演](performance/README.zh-CN.md) · [动作 Skill](skills/gamecue-acting/SKILL.md)\n\n"
                       if lang else
                       "[Revisions and undo](sessions/README.md) · [Swap models](SWAP.md) · "
                       "[Character performance](performance/README.md) · [Acting skill](skills/gamecue-acting/SKILL.md)\n\n")
            if "`adapt.cmd`" not in rows[13]:
                raise ValueError("Missing model handoff")
            rows[13] = rows[13].replace("`adapt.cmd`", "`swap.cmd`").replace("ADAPT.", "SWAP.")
            rows[13] = rows[13].replace("看本次重做了什么", "先看预计重做的步骤").replace("Inspect the changes", "Inspect the read-only plan")
        files[name] = "".join(rows).encode()
    module("gamecue_preflight", HERE / "preflight/install.py").install(files, SDK, unique_replace)
    files[SDK + LEDGER] = ledger({name[len(SDK):]: raw for name, raw in files.items() if name.startswith(SDK)})
    unique_replace(files, "field.py", LEGACY, digest(files[SDK + LEDGER]))
    unique_replace(files, "field.py", "original 0.9.7 DevKit", "original " + VERSION + " DevKit")
    files[LEDGER] = ledger(files)
    return files


def write(files, destination):
    destination.mkdir(parents=True, exist_ok=False)
    for name, data in files.items():
        out = destination / name
        out.parent.mkdir(exist_ok=True, parents=True)
        with out.open("xb") as stream:
            stream.write(data)


def verify(files, destination):
    root = destination.resolve(strict=True)
    for name, data in files.items():
        if safe(root, name) != data:
            raise ValueError("Changed file " + name)
    extra = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()} - files.keys()
    if extra:
        raise ValueError(f"{len(extra)} unlisted files")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, help="Optional checksum-pinned GC09 head")
    parser.add_argument("--out", type=Path, required=True, help="New SDK directory, or original with --verify")
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    result = assemble(args.binary)
    if not args.verify:
        write(result, args.out)
    verify(result, args.out)
    print(VERSION, len(result), "files", digest(result[LEDGER]))
