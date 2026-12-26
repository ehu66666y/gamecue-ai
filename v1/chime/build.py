"""Export a Windows x64 Third Chime build from an assembled GameCue AI 1.0 Developer kit."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from integrity import EDITOR, TEMPLATE, GODOT_NOTICES, developer, digest, isolated, pin, tree, verify_story
from project import stage


def json_file(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
                    encoding="utf-8", newline="\n")


def export(engine, project, exe, home, diagnostics):
    for task in ("import", "export"):
        args = ["--import"] if task == "import" else ["--export-release", "Third Chime", str(exe)]
        cmd = [engine, "--headless", "--path", project, "--log-file", home / (task + ".log"), *args]
        result = subprocess.run(cmd, env=isolated(home), cwd=project, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=150,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        text = result.stdout.decode("utf-8-sig", "replace")
        (diagnostics / (task + ".txt")).write_text(text, "utf-8")
        if result.returncode or "ERROR:" in text or "SCRIPT ERROR" in text:
            raise RuntimeError(f"Godot {task} failed\n" + text[-2400:])
    if not exe.is_file() or exe.stat().st_size < 100000000 or list(exe.parent.glob("*.pck")):
        raise ValueError("Missing embedded x64 player")


def package(root, output):
    files = tree(root)
    checksums = "".join(sha + "  " + path + "\n" for path, sha in sorted(files.items()))
    (root / "SHA256SUMS.txt").write_text(checksums, "ascii", newline="\n")
    with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for name in sorted([*files, "SHA256SUMS.txt"]):
            entry = zipfile.ZipInfo(root.name + "/" + name)
            # GGUF weights are already quantized. Store them directly for faster assembly and extraction.
            entry.compress_type = zipfile.ZIP_STORED if name.endswith(".gguf") else zipfile.ZIP_DEFLATED
            with (root / name).open("rb") as source, archive.open(entry, "w") as target:
                shutil.copyfileobj(source, target, 1024 * 1024)
    return {"zip": output.name, "sha256": digest(output), "bytes": output.stat().st_size,
            "player_sha256": files["ThirdChime.exe"], "files": len(files) + 1}


def assemble(dev, engine, template, licenses, story, out, work, metadata, check, require_unicode_story=False):
    edition = "Story" if story else "Local"
    build = work / edition
    build.mkdir()
    diagnostics = out / "checks" / edition
    diagnostics.mkdir(parents=True)
    project = build / "game"
    target = build / ("ThirdChime-" + edition)
    target.mkdir()
    stage(dev, project, template, metadata["version"], bool(story))
    exe = target / "ThirdChime.exe"
    export(engine, project, exe, build / "home", diagnostics)
    notices = target / "licenses"
    notices.mkdir()
    for name in GODOT_NOTICES:
        shutil.copyfile(licenses / name, notices / name)
    for name in ("LICENSE.txt", "NOTICE.txt", "NOTICE-acting.txt", "NOTICE-gesture.txt"):
        shutil.copyfile(project / name, notices / name)
    info = dict(metadata, edition=edition, engine="4.8.stable.official.6b1d9928d",
                platform="windows-x64", template_sha256=TEMPLATE,
                player_sha256=digest(exe), unsigned=True)
    if story:
        shutil.copytree(story, target / "GameCueStory")
        info["story_model_sha256"] = verify_story(target / "GameCueStory")
    json_file(target / "build.json", info)
    for lang in ("", ".zh-CN"):
        name = "PLAY" + lang + ".md"
        notes = (HERE / name).read_text("utf-8")
        notes = notes.replace("@VERSION@", metadata["version"]).replace("@EDITION@", edition)
        (target / name).write_text(notes, "utf-8", newline="\n")
    archive = out / f"GameCueAI-{metadata['version']}-ThirdChime-Windows-x64-{edition}.zip"
    result = package(target, archive)
    print(f"{edition} {result['bytes']} bytes {result['sha256']}", flush=True)
    if check:
        from verify import inspect
        inspect(archive, result["sha256"], build / "test", diagnostics, require_unicode_story)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--developer", type=Path, required=True)
    p.add_argument("--engine", type=Path, required=True, help="Portable Godot 4.8 console executable")
    p.add_argument("--template", type=Path, required=True, help="Original release x86_64 template")
    p.add_argument("--licenses", type=Path, help="Godot notice directory, default <template parent>/licenses")
    p.add_argument("--story", type=Path, help="Include a second edition with the matching CPU worker")
    p.add_argument("--out", type=Path, required=True, help="New output folder")
    p.add_argument("--scratch", type=Path, help="Local temporary parent, defaults to the output folder")
    p.add_argument("--check", action="store_true", help="Exercise clean launch, saved state and Story relocation")
    p.add_argument("--require-unicode-story", action="store_true",
                   help="Require a real decision after cancellation under a Chinese path")
    args = p.parse_args()
    if args.require_unicode_story and not (args.check and args.story):
        p.error("--require-unicode-story needs --check and --story")
    if os.name != "nt":
        p.error("This exporter requires Windows x64")
    dev = args.developer.resolve(strict=True)
    engine = args.engine.resolve(strict=True)
    template = args.template.resolve(strict=True)
    licenses = (args.licenses or template.parent / "licenses").resolve(strict=True)
    story = args.story.resolve(strict=True) if args.story else None
    out = args.out.resolve()
    scratch = args.scratch.resolve() if args.scratch else out
    if out.exists():
        p.error("Choose a new output folder")
    protected = [dev, engine.parent, licenses, *([story] if story else [])]
    if any(path.is_relative_to(base) for path in (scratch, out) for base in protected):
        p.error("Keep output and scratch outside the input directories")
    if engine.name != next(iter(EDITOR)):
        p.error("Use Godot_v4.8-stable_win64_console.exe from the portable distribution")
    metadata = developer(dev)
    for name, sha in EDITOR.items():
        pin(engine.parent / name, sha)
    pin(template, TEMPLATE)
    for name, sha in GODOT_NOTICES.items():
        pin(licenses / name, sha)
    if story:
        verify_story(story)
    out.mkdir(exist_ok=False, parents=True)
    scratch.mkdir(exist_ok=True, parents=True)
    result = {}
    with TemporaryDirectory(dir=scratch, prefix="chime-") as tmp:
        work = Path(tmp)
        tools = work / "godot"
        tools.mkdir()
        (tools / "_sc_").touch()
        for name, sha in EDITOR.items():
            shutil.copyfile(engine.parent / name, tools / name)
            pin(tools / name, sha)
        for model in ([None, story] if story else [None]):
            entry = assemble(dev, tools / engine.name, template, licenses, model, out, work, metadata, args.check,
                             args.require_unicode_story)
            result["Story" if model else "Local"] = entry
    json_file(out / "packages.json", result)
    (out / "SHA256SUMS.txt").write_text(
        "".join(f"{v['sha256']}  {v['zip']}\n" for v in result.values()), "ascii", newline="\n")


if __name__ == "__main__":
    main()
