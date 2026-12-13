"""Stage a copy of the Godot demo, embed a verified model pack, then export a portable game."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

from bundle_models import create, publish_folder
from prepare_vendor import SOURCES, verify

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / ".artifacts/vendor"
QWEN = "qwen2.5-0.5b-instruct-q4_k_m.gguf"
BGE = "bge-small-zh-v1.5-q8_0.gguf"


def run_engine(engine, project, *args):
    result = subprocess.run([engine, "--headless", "--path", project, *args], cwd=project, timeout=240,
                            capture_output=True, encoding="utf-8", errors="replace",
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    log = result.stdout + "\n" + result.stderr
    if result.returncode or "ERROR:" in log:
        raise RuntimeError("\n".join([s for s in log.splitlines() if "ERROR:" in s or "WARNING:" in s][-20:]
                                     + log.splitlines()[-5:]))


def export(engine, vendor, runtime, output, tier, storage, chat, intent, licenses, threads):
    if output.exists():
        raise FileExistsError("Use a new destination. Player builds are never overwritten.")
    output.parent.mkdir(parents=True, exist_ok=True)
    verify(vendor / "windows.tpz", "windows.tpz")
    for model, expected in ((chat, QWEN), (intent, BGE)):
        if model and model.name in (QWEN, BGE):
            if model.name != expected:
                raise ValueError("Reference model roles cannot be reversed.")
            verify(model, expected)
        elif model and (not licenses or not any(p.is_file() for p in licenses.rglob("*"))):
            raise ValueError("Supply --licenses with the replacement model's redistribution notices.")
    for name in SOURCES:
        if not name.startswith("licenses/"):
            continue
        if tier == "offline" and not name.startswith("licenses/Godot-"):
            continue
        if name.startswith("licenses/Qwen") and (not chat or chat.name != QWEN):
            continue
        if name.startswith("licenses/BGE") and (not intent or intent.name != BGE):
            continue
        verify(vendor / name, name)
    with tempfile.TemporaryDirectory(dir=output.parent) as temporary:
        stage = Path(temporary)
        project, game = stage / "project", stage / "game"
        game.mkdir()
        shutil.copytree(ROOT / "godot", project,
                        ignore=shutil.ignore_patterns(".godot", "tests", "gamecue", "native", "*.gguf"))
        target = game / "GameCueAI.exe"
        template = stage / "windows_release_x86_64.exe"
        with zipfile.ZipFile(vendor / "windows.tpz") as archive, \
                archive.open("templates/windows_release_x86_64.exe") as src, template.open("wb") as dst:
            shutil.copyfileobj(src, dst, 1024 * 1024)
        config = (ROOT / "native/export_presets.cfg").read_text("utf-8").replace("@TEMPLATE@", template.as_posix())
        (project / "export_presets.cfg").write_text(config, encoding="utf-8")
        notices = game / "Licenses"
        notices.mkdir()
        for name in ["Godot-LICENSE.txt", "Godot-COPYRIGHT.txt"]:
            shutil.copyfile(vendor / "licenses" / name, notices / name)
        for name in ["LICENSE", "NOTICE", "AUTHORS.md"]:
            shutil.copyfile(ROOT / name, notices / name)

        if tier != "offline":
            native = project / "addons/gamecue_ai/native"
            native.mkdir()
            for path in runtime.glob("*.dll"):
                if path.name == "gamecue.dll" or path.name.startswith("ggml-cpu-") or path.name in (
                        "ggml.dll", "ggml-base.dll", "llama.dll", "libomp.dll", "msvcp140.dll",
                        "vcruntime140.dll", "vcruntime140_1.dll"):
                    shutil.copyfile(path, native / path.name)
                    if path.name != "gamecue.dll":
                        shutil.copyfile(path, game / path.name)
            for name in ("gamecue.dll", "llama.dll", "ggml.dll", "ggml-base.dll", "libomp.dll",
                         "ggml-cpu-x64.dll", "msvcp140.dll", "vcruntime140.dll", "vcruntime140_1.dll"):
                if not (native / name).is_file():
                    raise RuntimeError("Missing runtime component: " + name)
            shutil.copyfile(runtime / "gamecue.gdextension", native / "gamecue.gdextension")
            for name in ("llama.cpp-LICENSE.txt", "ggml-LICENSE.txt"):
                shutil.copyfile(vendor / "licenses" / name, notices / name)
            shutil.copyfile(runtime / "LICENSE-LLVM-OpenMP", notices / "OpenMP.txt")
            shutil.copyfile(ROOT / "native/THIRD-PARTY.md", notices / "THIRD-PARTY.md")
            if licenses:
                shutil.copytree(licenses, notices / "Models")
            for name, path in (("Qwen", chat), ("BGE", intent)):
                if path and path.name in (QWEN, BGE):
                    shutil.copyfile(vendor / "licenses" / (name + "-LICENSE.txt"), notices / (name + ".txt"))
            bundle_dir = (game if storage == "sidecar" else project) / "gamecue"
            manifest = create(bundle_dir, chat=chat, intent=intent, storage=storage, threads=threads)
            if storage == "sidecar":
                (project / "gamecue").mkdir()
                shutil.copyfile(bundle_dir / "bundle.json", project / "gamecue/bundle.json")
            shutil.copyfile(bundle_dir / "bundle.json", notices / "model-manifest.json")
            print("Model roles:", ", ".join(key for key in ("generate", "intent") if key in manifest))
        run_engine(engine, project, "--editor", "--quit")
        run_engine(engine, project, "--export-release", "GameCue Windows", target)
        if not target.is_file() or (tier != "offline" and not (game / "gamecue.dll").is_file()):
            raise RuntimeError("Missing game binary or native adapter.")
        if tier != "offline" and storage == "packed":
            payload_size = sum(m.get("bytes", 0) for m in manifest.values() if isinstance(m, dict))
            if target.stat().st_size <= payload_size:
                raise RuntimeError("Embedded payload is incomplete.")
        shutil.copyfile(ROOT / "native/PLAYER.txt", game / "Play - 开始游戏.txt")
        publish_folder(game, output)
    print("Player:", output / "GameCueAI.exe")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--engine", type=Path, required=True)
    parser.add_argument("--vendor", type=Path, default=DEFAULT)
    parser.add_argument("--runtime", type=Path, default=ROOT / ".artifacts/native/runtime")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--tier", choices=("offline", "intent", "generate"), default="generate")
    parser.add_argument("--storage", choices=("packed", "sidecar"), default="packed")
    parser.add_argument("--chat", type=Path)
    parser.add_argument("--intent", type=Path)
    parser.add_argument("--licenses", type=Path)
    parser.add_argument("--threads", type=int, default=4)
    args = parser.parse_args()
    args.engine = args.engine.resolve(strict=True)
    args.output, args.vendor = args.output.resolve(), args.vendor.resolve()
    args.chat = (args.chat or args.vendor / QWEN) if args.tier == "generate" else None
    args.intent = (args.intent or args.vendor / BGE) if args.tier != "offline" else None
    export(**vars(args))
