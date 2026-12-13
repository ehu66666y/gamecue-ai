"""Exercise the fitted North Bay export, cache reuse, and damaged model repair."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile


def verify(exe):
    manifest = json.loads((exe.parent / "Licenses/model-manifest.json").read_text("utf-8"))
    encoders = [manifest["intent"], *manifest["profile"]["peers"]]
    with tempfile.TemporaryDirectory() as temporary:
        user = Path(temporary)
        cabin_log = user / "room.log"
        subprocess.run([exe, "--headless", "--log-file", cabin_log, "--", "--check-cabin", "--with-encoder"],
                       cwd=exe.parent, env={**os.environ, "APPDATA": temporary, "LOCALAPPDATA": temporary},
                       capture_output=True, timeout=90, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        log_text = cabin_log.read_text("utf-8")
        room = json.loads(log_text.split("GAMECUE_HOUSE ", 1)[1].splitlines()[0])
        if "ERROR:" in log_text or not room["ok"] or len(room["model"]) != 2 or any(
                r[:2] != [True, "clarify"] for r in room["model"]):
            raise RuntimeError(log_text[-1200:])
        print("PASS Rain House", room["model"])
    with tempfile.TemporaryDirectory() as temporary:
        user = Path(temporary)
        for i in range(3):
            log = user / f"specialists-{i}.log"
            result = subprocess.run([exe, "--headless", "--log-file", log, "--", "--check-specialists"],
                                    cwd=exe.parent, capture_output=True, timeout=120,
                                    env={**os.environ, "APPDATA": temporary, "LOCALAPPDATA": temporary},
                                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            text = log.read_text("utf-8")
            if result.returncode or "ERROR:" in text or "GAMECUE_SPECIALISTS " not in text:
                raise RuntimeError(text[-1200:])
            output = json.loads(text.split("GAMECUE_SPECIALISTS ", 1)[1].splitlines()[0])
            if not output["ok"] or len(output["checks"]) != 2 or any(
                    len(row[-1]) != len(encoders) for row in output["checks"]):
                raise ValueError("A language or encoder was skipped.")
            print(i + 1, output)
            for model in encoders:
                cached, = user.rglob(model["sha256"] + ".gguf")
                if cached.is_symlink() or not cached.resolve(strict=True).is_relative_to(user.resolve()):
                    raise ValueError("Unexpected cache path")
                with cached.open("rb") as f:
                    if hashlib.file_digest(f, "sha256").hexdigest() != model["sha256"]:
                        raise ValueError("Cache mismatch")
                if i == 1 and model == encoders[-1]:
                    with cached.open("r+b") as temporary_copy:
                        temporary_copy.write(b"BAD!")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--player", type=Path, required=True)
    verify(parser.parse_args().player.resolve(strict=True))
