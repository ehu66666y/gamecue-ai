"""Create and recheck the two offline developer kits and three engine packages."""
from __future__ import annotations

import argparse
from hashlib import file_digest
import json
from pathlib import Path
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build
import worker_pins

VERSION = build.VERSION
LIGHT = f"GameCue-AI-{VERSION}-developer.zip"
WINDOWS = f"GameCue-AI-{VERSION}-developer-win-x64.zip"
TOOL_SOURCE = "9ca2a1a62a9ef95033ccacb40f889a0019a3a69cf9d80550a27ddebc75e5ab81"
LEDGER = build.LEDGER


def require(ok, why):
    if not ok:
        raise ValueError(why)


def engine_export():
    mod = build.module("gamecue_engine_export", build.BASE / "export_engines.py")
    # The pinned package format, paths, license checks and GUIDs stay compatible.
    for key in ("GODOT", "EXAMPLE", "UNITY"):
        setattr(mod, key, getattr(mod, key).replace(mod.VERSION, VERSION))
    mod.VERSION = VERSION
    mod.HERE = HERE
    mod.SHARED += (("performance/runtime", "GesturePerformance", "gesture_performance"),)
    return mod


def tools(files, original, workers):
    # The previously published archive is a verified source of the unmodified,
    # redistributable native build tools. Never copy an old reader or inbox.
    require(workers is not None, "Supply --workers for the matching Windows build")
    with original.open("rb") as stream:
        require(file_digest(stream, "sha256").hexdigest() == TOOL_SOURCE, "Unexpected tool archive")
        with zipfile.ZipFile(stream) as src:
            raw = {entry.filename[len("Developer/"):]: src.read(entry) for entry in src.infolist()
                   if entry.filename.startswith("Developer/Tools/") and not entry.is_dir()}
            adapter = "autostory/StoryAdapter.exe"
            raw[adapter] = src.read("Developer/" + adapter)
    worker_pins.bind(raw, workers, build.safe)
    pins = json.loads(files["adaptation/tools.json"])
    known = {f"Tools/{folder}/{name}": pin for folder, group in pins.items() for name, pin in group.items()}
    require(known.keys() | {adapter, "Tools/README.md", "Tools/Godot-COPYRIGHT.txt", "Tools/Godot-LICENSE.txt"}
            == raw.keys(), "Missing tool or notice")
    require(all(build.digest(raw[k]) == v for k, v in known.items()), "Modified native tool")
    return raw


def kit(files, extra=None):
    require(build.ledger({k: b for k, b in files.items() if k != LEDGER}) == files[LEDGER],
            "Invalid Developer ledger")
    result = files.copy()
    if extra:
        require(not (result.keys() & extra.keys()), "Conflicting tools")
        del result[LEDGER]
        result.update(extra)
        result[LEDGER] = build.ledger(result)
    return {"Developer/" + key: data for key, data in result.items()}


def engine_guide(data):
    # The checkout is version-neutral. Stamp the two published guides from
    # the very same value that supplies package.json and all archive names.
    title, sep, body = data.partition(b"\n")
    brand = b"GameCue AI"
    require(title.startswith(b"# ") and sep and title.count(brand) == 1 and
            not title.split(brand)[1].lstrip()[:1].isdigit(), "Unexpected engine guide title")
    return title.replace(brand, brand + b" " + VERSION.encode("ascii")) + sep + body


def groups(mod, files):
    addon, project = mod.godot(files)
    unity = mod.unity(files)
    for name in ("README.md", "README.zh-CN.md"):
        shared = "package/" + name
        require(unity[shared] == project[name], "Mismatched engine guides")
        unity[shared] = project[name] = engine_guide(project[name])
    mod.check_contents(files, addon, project, unity)
    require("addons/gamecue_reader/gesture_performance.gd" in addon and
            "package/Runtime/GesturePerformance.cs" in unity, "Acting entry missing")
    require(all(VERSION.encode() in project[name] for name in ("README.md", "README.zh-CN.md")),
            "Stale engine README")
    return {mod.GODOT: addon, mod.EXAMPLE: project, mod.UNITY: unity}


def smoke(mod, engines, engine, editor, scratch):
    check = build.module("gamecue_engine_probes", build.BASE / "test_engines.py")
    check.packages = mod
    check.reject_mistakes(engines)
    with tempfile.TemporaryDirectory(dir=scratch, prefix="gc-engine-") as tmp:
        root = Path(tmp).resolve()
        # Keep the probe an independent C# 8 project even in a checkout
        # with a Directory.Build.props intended for a different SDK.
        for filename in ("Directory.Build.props", "Directory.Build.targets", "Directory.Packages.props"):
            (root / filename).write_bytes(b"<Project />\n")
        check.unity(root / "unity", engines[mod.UNITY], editor)
        if engine:
            check.godot(root, engines, engine)


def export(developer, out, *, source=None, workers=None, verify=False, check=False,
           engine=None, editor=None, scratch=None):
    binary = developer / build.GD / "speech.bin"
    files = build.assemble(binary)
    # Reject stray files, old modifications, substituted resources and model inputs.
    build.verify(files, developer)
    mod = engine_export()
    engines = groups(mod, files)
    archives = {**engines, LIGHT: kit(files)}
    if source:
        archives[WINDOWS] = kit(files, tools(files, source, workers))
    if not verify:
        out.mkdir(parents=True, exist_ok=False)
    inventory = {}
    for name, members in sorted(archives.items()):
        require(all(mod.safe_name(k) for k in members) and
                len(set(k.casefold() for k in members)) == len(members), "Invalid inventory " + name)
        raw = mod.archive_bytes(name, members)
        if not verify:
            with (out / name).open("xb") as f:
                f.write(raw)
        actual = build.safe(out.resolve(strict=True), name)
        require(actual == raw, "Not a byte-for-byte reproduction " + name)
        mod.verify_archive(name, actual, members)
        inventory[name] = build.digest(actual)
        print(name, len(members), len(raw), inventory[name], flush=True)
    canonical = "".join(f"{v}  {k}\n" for k, v in inventory.items()).encode()
    if not verify:
        with (out / LEDGER).open("xb") as f:
            f.write(canonical)
    require(build.safe(out.resolve(strict=True), LEDGER) == canonical and
            {file.name for file in out.iterdir()} == inventory.keys() | {LEDGER},
            "Unexpected archive set or ledger")
    if check:
        smoke(mod, engines, engine, editor, scratch)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--developer", type=Path, required=True, help="Clean directory made with v1/build.py")
    cli.add_argument("--out", type=Path, required=True, help="New directory or original with --verify")
    cli.add_argument("--tool-source", type=Path, help="Original 0.9.7 full Windows developer ZIP")
    cli.add_argument("--workers", type=Path, help="Fresh v1/worker/build.py output for the Windows kit")
    cli.add_argument("--verify", action="store_true")
    cli.add_argument("--smoke", action="store_true", help="Exercise assembled packages in a fresh directory")
    cli.add_argument("--engine", type=Path, help="Godot 4.8 console for --smoke")
    cli.add_argument("--editor", type=Path, help="Unity 2022.3 compiler and Mono for --smoke")
    cli.add_argument("--scratch", type=Path, help="Existing temporary parent for --smoke")
    args = cli.parse_args()
    require(not args.out.resolve().is_relative_to(args.developer.resolve()), "Keep output outside the kit")
    require(bool(args.workers) == bool(args.tool_source), "Supply both --workers and --tool-source")
    export(args.developer, args.out, source=args.tool_source, workers=args.workers, verify=args.verify, check=args.smoke,
           engine=args.engine, editor=args.editor, scratch=args.scratch)


if __name__ == "__main__":
    main()
