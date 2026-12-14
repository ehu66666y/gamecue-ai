"""Import Harbor and the companion demo into a disposable Unity Editor project."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
MODULES = ("ai", "audio", "imgui", "jsonserialize", "physics")


def prepare_project(project):
    """Create a clean, self-contained editor fixture without launching Unity."""
    packages = project / "Packages"
    assets = project / "Assets"
    (assets / "Editor").mkdir(parents=True)
    (project / "ProjectSettings").mkdir()
    package = ROOT / "packages/com.lsm.gameai"
    shutil.copytree(package, packages / package.name)
    shutil.copytree(package / "Samples~/Harbor", assets / "Harbor")
    for name in ("Smoke.cs", "RainShelterEditorSmoke.cs"):
        shutil.copyfile(ROOT / "tests/unity" / name, assets / "Editor" / name)
    manifest = {"dependencies": {"com.unity.modules." + name: "1.0.0" for name in MODULES}}
    (packages / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")


def main(editor):
    editor = Path(editor).resolve(strict=True)
    run = ROOT / ".artifacts" / "unity" / uuid.uuid4().hex[:12]
    project = run / "Test"
    prepare_project(project)
    log = run / "editor.log"
    result = subprocess.run([editor, "-batchmode", "-nographics", "-quit", "-projectPath", project,
                             "-executeMethod", "GameAISmoke.Run", "-logFile", log],
                            cwd=run, timeout=180, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    lines = log.read_text("utf-8", errors="replace").splitlines() if log.is_file() else []
    print("Unity log:", log)
    marker = [line for line in lines if line.startswith("LSM_GAMEAI_UNITY_PASS ")
              and "cues=6 companion=pass" in line]
    errors = [line for line in lines if "error CS" in line or "Exception:" in line]
    if result.returncode != 0 or errors or not marker:
        for line in errors[:10]:
            print(line[:500])
        print("Unity smoke test did not complete.", file=sys.stderr)
        return 1
    print(marker[-1])
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--editor", required=True, help="Full path to an already installed Unity executable")
    sys.exit(main(parser.parse_args().editor))
