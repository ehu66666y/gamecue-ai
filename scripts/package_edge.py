"""Package the public 0.8 studies. Python 3.11+, standard library only."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
VERSION = "0.8.0"
ARCHIVE = f"GameCueAI-Edge-Study-{VERSION}.zip"
MANIFEST = "scripts/edge-study.txt"
GUIDES = {"README.md": "docs/EDGE-PACK.md", "README.zh-CN.md": "docs/EDGE-PACK.zh-CN.md"}
SPECIAL = {"LICENSE", "NOTICE", "AUTHORS.md", "Directory.Build.props", "NuGet.Config", "global.json",
           "tests/GameAI.Review.Tests/published_host.py", "native/sources.json",
           "tools/gamecue_review/record.py", "tools/gamecue_review/qualify.py"}
CHIMES = "benchmarks/results/2026-12-14-chimes08/"
CHIMES_FILES = {"benchmarks/chimes08/.gitattributes", "benchmarks/chimes08/host/project.godot",
                CHIMES + ".gitattributes", CHIMES + "original/SHA256SUMS", CHIMES + "replay/SHA256SUMS"}
TYPES = {".cs", ".csproj", ".gd", ".json", ".jsonl", ".md", ".py", ".sha256", ".svg", ".tsv", ".txt"}
PREFIXES = ("benchmarks/", "godot/addons/gamecue_ai/", "packages/com.lsm.gameai/",
            "src/LSM.GameAI/", "src/LSM.GameAI.Review/")
STUDY = re.compile(r"^benchmarks/(?:results/\d{4}-\d\d-\d\d-)?[a-z][a-z0-9]*08/")
DEVICE = re.compile(r"^(?:CON|AUX|PRN|NUL|COM[0-9]|LPT[0-9])(?:\.|$)", re.IGNORECASE)

# All commands run on stored observations. In particular, use the measured
# perception implementation restored by replay.py, not today's SDK.
CHECKS = (
    "panels08/check.py --strict",
    "transfer08/run.py --check",
    "follow08/run.py --check",
    "confirmation08/run.py --check",
    "launch08/run.py --check",
    "absence08/check.py --check",
    "semantic08/verify.py --check",
    "meaning08/check.py --check",
    "context08/check.py --check",
    "chimes08/run.py --check",
    "frames08/measure.py --check",
    "results/2026-12-14-busy08/verify.py --check",
    "senses08/replay/replay.py",
    "senses08/catalog/run_catalog.py --check",
    "providers08/check.py --check",
    "providers08/chart.py --check",
    "order08/check.py --check",
    "windows08/check.py",
    "digest08/render.py --check",
)

# Standalone entry point. Run the original, hash-checked checkers in a fresh
# copy. This keeps even Python's import path free of any extra local files.
ENTRY = '''"""Offline recount of archived GameCue AI measurements. Python 3.11+."""
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
CHECKS = @CHECKS@


def read(name, digest):
    path = ROOT / name
    if path.resolve(strict=True) != path or not path.is_file():
        raise ValueError("Redirected file: " + name)
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError("SHA-256 mismatch: " + name)
    return data


def main():
    if sys.version_info < (3, 11):
        raise SystemExit("Python 3.11 or later required")
    manifest = read("SHA256SUMS.txt", "@DIGEST@").decode("ascii").splitlines()
    with TemporaryDirectory(prefix="edge-") as temp:
        root = Path(temp).resolve()
        for line in manifest:
            digest, name = line.split("  ", 1)
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(read(name, digest))
        print(f"Checked {len(manifest)} SHA-256 hashes.", flush=True)
        env = {k: v for k, v in os.environ.items() if k.upper() in
               {"SYSTEMROOT", "WINDIR", "LANG", "LC_ALL", "LD_LIBRARY_PATH", "DYLD_LIBRARY_PATH"}}
        env.update(TMP=temp, TEMP=temp, TMPDIR=temp, PYTHONNOUSERSITE="1", PYTHONUTF8="1",
                   PYTHONDONTWRITEBYTECODE="1")
        for i, check in enumerate(CHECKS, 1):
            print(f"[{i}/{len(CHECKS)}] {check}", flush=True)
            # The frozen semantic checker imports siblings by name. All other
            # drivers support isolated mode without a script-directory import.
            flags = ["-E", "-s"] if check.startswith("semantic08/verify.py ") else ["-I"]
            subprocess.run([sys.executable, *flags, "-B", "-S", "-X", "utf8",
                            *("benchmarks/" + check).split()], cwd=root, env=env, check=True, timeout=120)
    print(f"PASS: {len(CHECKS)} offline recounts. Quality goals are separate. No models or engines were run.")


if __name__ == "__main__":
    main()
'''


def safe_name(name):
    if name in CHIMES_FILES:
        return
    parts = name.split("/")
    if (any(not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", p) or p.endswith(".")
            or DEVICE.match(p) for p in parts)
            or name not in SPECIAL and (not name.startswith(PREFIXES) or Path(name).suffix not in TYPES)):
        raise ValueError("Unsafe study path: " + name)


def checked(path):
    info = path.lstat()
    if (stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            or path.resolve(strict=True) != path):
        raise ValueError("Redirected input: " + str(path))
    return info


def read(path):
    if not stat.S_ISREG(checked(path).st_mode):
        raise ValueError("Expected a regular file: " + str(path))
    data = path.read_bytes()
    if not data or re.search(rb"[\x00-\x08\x0b\x0c\x0e-\x1f]", data):
        raise ValueError("Empty or binary input: " + str(path))
    data.decode("utf-8")
    return data


def inventory(root):
    # Each reviewed row pins one exact public path and its original bytes,
    # including CRLF in the unmodified Chimes recording. No glob
    # or evidence-controlled path is ever used to add another file.
    entries = {}
    seen, directories = set(), {}
    for row in read(root / MANIFEST).decode("ascii").splitlines():
        digest, name = row.split("  ", 1)
        safe_name(name)
        if (not re.fullmatch("[0-9a-f]{64}", digest) or name.casefold() in seen
                or name.casefold() in directories):
            raise ValueError("Invalid digest or duplicate path: " + name)
        for parent in Path(name).parents:
            key = parent.as_posix().casefold()
            if key in seen or directories.setdefault(key, parent.as_posix()) != parent.as_posix():
                raise ValueError("Directory collision: " + name)
        entries[name] = digest
        seen.add(name.casefold())
    if not SPECIAL <= entries.keys() or list(entries) != sorted(entries):
        raise ValueError("Missing release files or unsorted inventory")
    return entries


def check_tree(folder, root, entries):
    checked(folder)
    for path in folder.iterdir():
        mode = checked(path).st_mode
        if stat.S_ISDIR(mode):
            check_tree(path, root, entries)
        elif folder.name == "__pycache__" and path.suffix == ".pyc" and stat.S_ISREG(mode):
            continue
        elif path.relative_to(root).as_posix() not in entries:
            raise ValueError("Unexpected study file: " + str(path))


def contents(root):
    entries = inventory(root)
    for directory in sorted({m[0] for name in entries if (m := STUDY.match(name))}):
        check_tree(root / directory, root, entries)
    files = {}
    for name, expected in entries.items():
        data = read(root / name)
        if sha256(data).hexdigest() != expected:
            raise ValueError("Changed study input: " + name)
        files[name] = data
    for name, source in GUIDES.items():
        data = read(root / source)
        files[name] = data.replace(b"](../", b"](").replace(b"](EDGE-PACK.", b"](README.")
    sums = "".join(f"{sha256(data).hexdigest()}  {name}\n" for name, data in sorted(files.items()))
    files["SHA256SUMS.txt"] = sums.encode("ascii")
    digest = sha256(files["SHA256SUMS.txt"]).hexdigest()
    checks = "(\n" + "".join(f"    {c!r},\n" for c in CHECKS) + ")"
    files["verify.py"] = ENTRY.replace("@CHECKS@", checks).replace("@DIGEST@", digest).encode("utf-8")
    return files


def package(out, check=False):
    out = out.absolute()
    if out.resolve() != out:
        raise ValueError("Redirected output directory")
    out.mkdir(parents=True, exist_ok=True)
    target = out / ARCHIVE
    if target.is_symlink() or target.exists() and not stat.S_ISREG(checked(target).st_mode):
        raise ValueError("Unexpected archive target")
    files = contents(ROOT)
    with tempfile.TemporaryDirectory(prefix="edge-", dir=out) as work:
        staged = Path(work) / ARCHIVE
        with zipfile.ZipFile(staged, "x") as archive:
            for name, data in sorted(files.items()):
                # Fixed date, host and mode. Stored entries also avoid zlib
                # differences between Python builds on different platforms.
                info = zipfile.ZipInfo(name)
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                archive.writestr(info, data)
        with zipfile.ZipFile(staged) as archive:
            if (archive.namelist() != sorted(files) or archive.testzip() is not None
                    or any(archive.read(name) != data for name, data in files.items())):
                raise RuntimeError("Edge Study ZIP verification failed")
            if check:
                kit = Path(work) / "extract"
                archive.extractall(kit)
                env = dict(os.environ, TMP=work, TEMP=work, TMPDIR=work)
                subprocess.run([sys.executable, "-I", "-B", "-S", "verify.py"], cwd=kit, env=env, check=True)
        digest = sha256(staged.read_bytes()).hexdigest()
        staged.replace(target)
    print(f"{target.name}  {len(files)} files  {target.stat().st_size} bytes  SHA-256 {digest}")
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path, help="Directory for the standalone ZIP")
    parser.add_argument("--check", action="store_true", help="Also extract and recount before publishing")
    args = parser.parse_args()
    package(args.out, args.check)
