"""Stage a copy of the Godot demo, embed a verified model pack, then export a portable game."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

from bundle_models import create, publish_folder
from prepare_vendor import SOURCES, verify
from package_fitted import demo_config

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


def import_specialists(kit, destination, threads=None):
    root = kit / "gamecue"
    manifest = json.loads((root / "bundle.json").read_text("utf-8"))
    if manifest.get("storage") != "packed" or manifest.get("runtime") != "llama.cpp" or "generate" in manifest:
        raise ValueError("Expected a packed specialist kit.")
    profile = manifest["profile"]
    peers = profile["peers"]
    if len(peers) > 4:
        raise ValueError("Too many peer encoders.")
    destination.mkdir()
    for i, entry in enumerate([manifest["intent"], *peers, profile]):
        name = "profile.json" if entry is profile else ("intent.gguf" if not i else f"peer{i}.gguf")
        if entry is not profile and entry["file"] != name:
            raise ValueError("Unexpected fitted model name.")
        source = root / name
        if source.is_symlink() or source.stat().st_size != entry["bytes"]:
            raise ValueError(f"Wrong size or link for {name}")
        with source.open("rb") as data:
            if hashlib.file_digest(data, "sha256").hexdigest() != entry["sha256"]:
                raise ValueError(f"Digest mismatch for {name}")
        shutil.copyfile(source, destination / name)
    if threads is None:
        shutil.copyfile(root / "bundle.json", destination / "bundle.json")
    else:
        if type(threads) is not int or not 1 <= threads <= 8:
            raise ValueError("Choose one to eight threads per encoder.")
        manifest["threads"] = threads
        (destination / "bundle.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    return manifest


def export(engine, vendor, runtime, output, tier, storage, chat, intent, licenses, threads, fit_kit=None):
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
        # Stamp only the staged demo. The repository copy is also a frozen test input.
        staged_config = project / "project.godot"
        staged_config.write_bytes(demo_config(staged_config))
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
            if fit_kit:
                manifest = import_specialists(fit_kit, bundle_dir, threads)
            else:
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
            payload_size += sum(p["bytes"] for p in manifest.get("profile", {}).get("peers", []))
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
    parser.add_argument("--fit-kit", type=Path, help="Pack the fitted intent encoders and task profile.")
    parser.add_argument("--threads", type=int, choices=range(1, 9),
                        help="Per encoder. Defaults to 1 for fitted kits and 4 for legacy bundles.")
    args = parser.parse_args()
    if args.threads is None:
        args.threads = 1 if args.fit_kit else 4
    args.engine = args.engine.resolve(strict=True)
    args.output, args.vendor = args.output.resolve(), args.vendor.resolve()
    args.chat = (args.chat or args.vendor / QWEN) if args.tier == "generate" else None
    args.intent = (args.intent or args.vendor / BGE) if args.tier != "offline" else None
    if args.fit_kit:
        if args.tier != "intent" or args.storage != "packed" or not args.licenses or not any(
                p.is_file() for p in args.licenses.rglob("*")):
            parser.error("--fit-kit needs --tier intent, packed storage and --licenses for the fitted models.")
        args.intent = None
        args.runtime = args.fit_kit / "addons/gamecue_ai/native"
    export(**vars(args))
