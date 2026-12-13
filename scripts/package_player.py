"""Archive a local Windows export and test a fresh extraction before publishing the ZIP locally."""
import argparse
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def package(folder, tier, storage, output):
    folder = folder.resolve(strict=True)
    for name in ("LICENSE", "NOTICE"):
        if (folder / "Licenses" / name).read_bytes() != (ROOT / name).read_bytes():
            raise ValueError("Re-export the game with the current " + name + " before packaging.")
    output = output.resolve()
    if output.exists() or output.is_relative_to(folder) or output.suffix != ".zip":
        raise ValueError("Choose a new ZIP outside the exported game directory.")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        stage = Path(temp)
        target = stage / "player.zip"
        with zipfile.ZipFile(target, "x", zipfile.ZIP_DEFLATED, compresslevel=5) as archive:
            for p in sorted(folder.rglob("*")):
                if p.is_symlink() or not p.resolve().is_relative_to(folder):
                    raise ValueError("Links are not allowed in a player build.")
                if not p.is_file():
                    continue
                name = p.relative_to(folder).as_posix()
                if (name not in ("GameCueAI.exe", "Play - 开始游戏.txt") and
                        not name.startswith(("Licenses/", "gamecue/")) and
                        not (p.parent == folder and p.suffix == ".dll")):
                    raise ValueError("Unexpected player file: " + name)
                archive.write(p, folder.name + "/" + name)
        with zipfile.ZipFile(target) as archive:
            archive.extractall(stage / "fresh")
        player = stage / "fresh" / folder.name / "GameCueAI.exe"
        subprocess.run([sys.executable, ROOT / "tests/verify_player.py", "--player", player,
                        "--tier", tier, "--storage", storage], check=True)
        target.rename(output)
    print(output, output.stat().st_size, "bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--tier", choices=("generate", "intent", "offline"), default="generate")
    parser.add_argument("--storage", choices=("packed", "sidecar"), default="packed")
    package(**vars(parser.parse_args()))
