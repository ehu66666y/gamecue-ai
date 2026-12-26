"""Compare the original and installed clause policy in one isolated Godot process.

python -I -B -S v1/gd_lexical/check.py --engine PATH_TO_GODOT
"""
import argparse
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import install

LANGUAGE = "addons/gamecue_ai/command_language.gd"


def replace(files, path, old, new):
    if path != LANGUAGE or files[path].count(old.encode()) != 1:
        raise ValueError("unexpected lexical patch")
    files[path] = files[path].replace(old.encode(), new.encode(), 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, required=True)
    parser.add_argument("--godot", type=Path, default=HERE.parents[1] / "next/Developer/DevKit/Godot")
    parser.add_argument("--scratch", type=Path)
    args = parser.parse_args()
    original = (args.godot / LANGUAGE).read_text("utf8").encode()
    files = {LANGUAGE: original}
    install.install(files, "", "addons/gamecue_reader/", replace)
    files["lexical_before.gd"] = original
    for name in ("interaction.gd", "rules.gd"):
        path = "addons/gamecue_ai/" + name
        files[path] = (args.godot / path).read_bytes()
    files["project.godot"] = b'config_version=5\n[application]\nconfig/name="Clause differential"\n'
    files["compare.gd"] = (HERE / "compare.gd.inc").read_bytes()
    with TemporaryDirectory(prefix="clause-", dir=args.scratch) as temporary:
        root = Path(temporary).resolve()
        for name, data in files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        env = dict(os.environ, APPDATA=str(root), LOCALAPPDATA=str(root), TEMP=str(root), TMP=str(root))
        command = [args.engine.resolve(strict=True), "--headless", "--quit-after", "2", "--path", root,
                   "--log-file", root/"test.log", "--script", "res://compare.gd"]
        run = subprocess.run(command, cwd=root, env=env, timeout=90,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        output = run.stdout.decode("utf8", "replace")
        expected = "CLAUSE_DIFFERENTIAL 11000 failed=false"
        if run.returncode or "ERROR:" in output or expected not in output:
            raise RuntimeError(output[-1800:])
        print(expected)


if __name__ == "__main__":
    main()
