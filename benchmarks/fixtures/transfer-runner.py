"""Offline Godot runner. Only the supplied trusted native adapter and this project's addon run."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def copy_addon(runtime, dest):
    folder = dest / "addons/gamecue_ai"
    shutil.copytree(ROOT / "godot/addons/gamecue_ai", folder,
                    ignore=shutil.ignore_patterns("native", ".godot", "__pycache__"))
    shutil.copytree(runtime, folder / "native")


def run(engine, kit, job, scratch):
    with tempfile.TemporaryDirectory(dir=scratch) as temporary:
        root = Path(temporary).resolve()
        project = root / "game"
        shutil.copytree(kit, project)
        shutil.copyfile(HERE / "driver.gd", project / "driver.gd")
        (project / "project.godot").write_text(
            'config_version=5\n[application]\nconfig/name="GameCueFit"\n'
            '[autoload]\nGameCueAI="*res://addons/gamecue_ai/client.gd"\n', encoding="utf-8")
        (project / "job.json").write_text(json.dumps(job, ensure_ascii=False), encoding="utf-8")
        for flags in (["--editor", "--quit"], ["--script", "res://driver.gd"]):
            result = subprocess.run([engine, "--headless", "--path", project, *flags],
                                    cwd=project, env={**os.environ, "APPDATA": str(root),
                                    "LOCALAPPDATA": str(root), "XDG_DATA_HOME": str(root)},
                                    capture_output=True, timeout=max(120, len(job["inputs"]) * 2),
                                    encoding="utf-8", errors="replace",
                                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            log = result.stdout + result.stderr
            if result.returncode or "ERROR:" in log:
                raise RuntimeError(f"Godot failed ({result.returncode}) {log[-1500:]}")
        lines = (project / "result.jsonl").read_text("utf-8").splitlines()
        if len(lines) != len(job["inputs"]):
            raise RuntimeError("Incomplete engine output.")
        return [json.loads(line) for line in lines]
