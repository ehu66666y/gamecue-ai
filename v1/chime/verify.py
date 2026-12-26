"""Check a trusted Third Chime archive, then run two isolated release-player sessions."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from integrity import GODOT_NOTICES, TEMPLATE, digest, isolated, pin, tree, verify_story


def unpack(archive, sha, work):
    pin(archive, sha.lower())
    with zipfile.ZipFile(archive) as z:
        names = z.namelist()
        if (not names or len(names) > 64 or len(set(n.lower() for n in names)) != len(names)
                or sum(e.file_size for e in z.infolist()) > 800_000_000):
            raise ValueError("Unexpected package size or duplicate paths")
        top = names[0].split("/")[0]
        if top not in {"ThirdChime-Story", "ThirdChime-Local"}:
            raise ValueError("Unexpected application folder")
        destination = work / ("Offline play" if top == "ThirdChime-Story" else "试演 包")
        if top == "ThirdChime-Story" and not str(destination).isascii():
            raise ValueError("Choose an ASCII scratch path to test the original CPU reviewer")
        destination.mkdir(parents=True, exist_ok=False)
        for name in names:
            if (not name.startswith(top + "/") or not re.fullmatch(r"[A-Za-z0-9_./+-]+", name)
                    or any(s in ("", ".", "..") or s.endswith(".") for s in name.split("/"))):
                raise ValueError("Unexpected archive path")
            path = destination / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with z.open(name) as src, path.open("xb") as dest:
                shutil.copyfileobj(src, dest, 1024 * 1024)
    root = destination / top
    contents = tree(root)
    del contents["SHA256SUMS.txt"]
    expected = "".join(sha + "  " + path + "\n" for path, sha in sorted(contents.items()))
    if (root / "SHA256SUMS.txt").read_bytes() != expected.encode("ascii"):
        raise ValueError("Package inventory mismatch")
    build = json.loads((root / "build.json").read_bytes())
    if (build["edition"] != top.split("-")[-1] or build["template_sha256"] != TEMPLATE or
            build["player_sha256"] != contents.get("ThirdChime.exe") or not build["version"].startswith("1.0.")):
        raise ValueError("Unexpected build metadata")
    expected_names = {"ThirdChime.exe", "build.json", "PLAY.md", "PLAY.zh-CN.md"}
    expected_names.update("licenses/" + name for name in
                          ("NOTICE.txt", "LICENSE.txt", "NOTICE-acting.txt", "NOTICE-gesture.txt", *GODOT_NOTICES))
    for name, sha in GODOT_NOTICES.items():
        pin(root / "licenses" / name, sha)
    if build["edition"] == "Story":
        if verify_story(root / "GameCueStory") != build["story_model_sha256"]:
            raise ValueError("Mismatched story distribution")
        expected_names.update(n for n in contents if n.startswith("GameCueStory/"))
    if contents.keys() != expected_names:
        raise ValueError("Unexpected content in player distribution")
    with (root / "ThirdChime.exe").open("rb") as f:
        if f.read(2) != b"MZ":
            raise ValueError("Missing Windows executable")
        f.seek(60)
        f.seek(struct.unpack("<I", f.read(4))[0])
        if f.read(6) != b"PE\0\0\x64\x86":
            raise ValueError("Expected AMD64 Windows player")
    return root, build


def verify_vote(report, frame):
    vote = report.get("vote")
    if type(vote) is not int or vote not in (0, 1) or report.get("requests") != 2 or not frame:
        raise ValueError("Expected a real CPU vote after the cancelled offer")
    phase, history = (("still", ["none"]), ("visible", ["small_nod"]))[vote]
    if (report.get("vote_state") != phase or frame.get("phase") != phase or frame.get("history") != history
            or "cancel CPU offer" not in report["checks"] or "CPU drained after cancel" not in report["checks"]):
        raise ValueError("Cancelled or mismatched CPU offer affected the visible outcome")


def examine(report, build, stage, require_unicode_story=False):
    if (report["failures"] or report["stage"] != stage or report["display"] != "Windows"
            or report["version"] != build["version"] or report["edition"] != build["edition"]
            or report["engine"] != "4.8-stable (official)"):
        raise ValueError("Player checks or metadata mismatch " + str(report))
    frames = {f["name"]: f for f in report["frames"]}
    if stage == "play":
        if (not {"opening", "english", "lift", "nod"}.issubset(frames)
                or frames["lift"]["finger"] <= .024 or frames["lift"]["nod"] != 0
                or frames["nod"]["nod"] <= .024 or frames["nod"]["finger"] != 0
                or frames["lift"]["history"] != ["small_nod", "index_raise"]
                or frames["nod"]["history"] != ["small_nod"]):
            raise ValueError("Rendered poses or receipts missing")
        if build["edition"] == "Story":
            verify_vote(report, frames.get("review"))
    elif stage == "path":
        if require_unicode_story and report.get("provider_error") != "":
            raise ValueError("CPU reviewer failed under the Chinese installation path")
        if report.get("provider_error") == "":
            verify_vote(report, frames.get("path-review"))
        elif report.get("provider_error") != "path":
            raise ValueError("Unexpected CPU reviewer status")
        if frames["path-local"]["finger"] <= .024 or frames["path-local"]["history"] != ["index_raise"]:
            raise ValueError("Missing explicitly selected local motion in a non-ASCII path")
        if report.get("provider_error") == "path" and not {"path-cn", "path-en"}.issubset(frames):
            raise ValueError("Missing path notices")
    elif (frames["resume"]["history"] != ["small_nod", "index_raise"]
          or frames["resume"]["finger"] or frames["resume"]["nod"]):
        raise ValueError("Second process did not restore the saved ledger at rest")


def inspect(archive, sha, work, diagnostics, require_unicode_story=False):
    diagnostics.mkdir(parents=True, exist_ok=True)
    root, build = unpack(archive, sha, work)
    home = work / "profile"
    edition = build["edition"]
    user = home / "GameCueAI/ThirdChime-v1" / edition
    user.mkdir(parents=True, exist_ok=False)
    (user / "isolated-check.txt").write_bytes(b"third-chime-test\n")
    before = tree(root)
    save_hash = None
    for stage in (("play", "resume", "path") if edition == "Story" else ("play", "resume")):
        if stage == "path":
            # Only relocate the verified, disposable extraction. Never move the archive or source kit.
            alternate = work / "中文 路径" / root.name
            if (not root.resolve(strict=True).is_relative_to(work.resolve(strict=True)) or
                    not alternate.resolve().is_relative_to(work.resolve(strict=True)) or alternate.exists()
                    or tree(root) != before):
                raise ValueError("Unexpected inspection directory")
            alternate.parent.mkdir(exist_ok=False)
            root.rename(alternate)
            root = alternate
        env = dict(isolated(home), GAMECUE_CHIME_STAGE=stage, GAMECUE_CHIME_USER=str(user))
        log = diagnostics / f"{stage}.log"
        resolution = "1440x810" if stage == "play" else "960x540"
        cmd = [root / "ThirdChime.exe", "--windowed", "--resolution", resolution, "--audio-driver", "Dummy",
               "--log-file", log, "--", "--check-chime"]
        run = subprocess.run(cmd, env=env, cwd=root, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, timeout=55,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        trace = log.read_text("utf-8", errors="replace") if log.exists() else ""
        trace += run.stdout.decode("utf-8-sig", "replace")
        result = user / (stage + ".json")
        if result.exists():
            shutil.copyfile(result, diagnostics / result.name)
        for capture in user.glob("*.png"):
            if not re.fullmatch(r"(opening|english|review|nod|lift|resume|path-cn|path-en|path-review|path-local)\.png", capture.name):
                raise ValueError("Unexpected viewport capture")
            shutil.copyfile(capture, diagnostics / capture.name)
        if run.returncode or not result.exists() or "ERROR:" in trace or "leaked at exit" in trace:
            raise RuntimeError(f"{edition} {stage} exit {run.returncode}\n{trace[-2300:]}")
        data = json.loads(result.read_bytes())
        if "Godot Engine v" + build["engine"] not in trace:
            raise ValueError("Player executable does not match its engine version")
        examine(data, build, stage, require_unicode_story)
        this_save = digest(user / "ling.gchs")
        if stage != "play" and this_save != save_hash:
            raise ValueError("Load modified the original save")
        save_hash = this_save
        print(edition, stage, len(data["checks"]), "checks, frames", len(data["frames"]),
              "vote", data.get("vote", "n/a"), flush=True)
    if tree(root) != before:
        raise ValueError("Player wrote into its installation")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive", type=Path, required=True)
    p.add_argument("--sha256", required=True, help="Expected digest from a trusted build record")
    p.add_argument("--out", type=Path, required=True, help="New directory for inspection reports")
    p.add_argument("--scratch", type=Path, help="Temporary folder for a private extraction")
    p.add_argument("--require-unicode-story", action="store_true",
                   help="Require an interrupted CPU offer and a second real decision under a Chinese path")
    args = p.parse_args()
    if os.name != "nt" or not re.fullmatch("[0-9A-Fa-f]{64}", args.sha256):
        p.error("Expected Windows and a SHA-256 digest")
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    scratch = args.scratch.resolve() if args.scratch else out
    scratch.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=scratch, prefix="probe-") as tmp:
        inspect(args.archive.resolve(strict=True), args.sha256, Path(tmp), out, args.require_unicode_story)


if __name__ == "__main__":
    main()
