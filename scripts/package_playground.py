"""Build the self-contained WebGL 2 playground from pinned, local inputs."""
import argparse
from base64 import b64encode
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import zipfile

from package_fitted import ROOT, VERSION, project_sources, demo_config, checked

WEB = ROOT / "examples/playground"
FONT_HASH = "a2b93e6c2db05d6bbbf6f27d413ec73269735b7b679019c8a5aa9670ff0ffbf2"
PRESET = """[preset.0]
name="Web"
platform="Web"
runnable=true
export_filter="all_resources"
include_filter="*.json"
exclude_filter=""
script_export_mode=1

[preset.0.options]
variant/extensions_support=false
variant/thread_support=false
"""


def verified(path, sha256):
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != sha256:
            raise ValueError(f"Release input failed SHA-256 check: {path.name}")
    return path


def stage(path, font):
    files = project_sources()
    config = demo_config(files.pop("project.godot")).decode().replace("demo/cabin.tscn", "launch.tscn")
    (path / "project.godot").write_text(config, encoding="utf8")
    (path / "export_presets.cfg").write_text(PRESET, encoding="utf8")
    shutil.copyfile(font, path / "NotoSansSC.otf")
    for name in ("habits.gd", "harbour.gd", "habits.tscn"):
        files["habits/" + name] = checked(ROOT / "examples/habits" / name)
    files.update({name: WEB / name for name in ("launch.gd", "launch.tscn")})
    for name, source in files.items():
        dst = path / name
        dst.parent.mkdir(exist_ok=True, parents=True)
        if name.endswith(".gd"):
            # Desktop SystemFont selection is not available on the web. Keep native files intact.
            script = source.read_text("utf8")
            script = re.sub(r"^(\s*)(\w+)\.font_names = .+$",
                            r'\1\2.fallbacks = [preload("res://NotoSansSC.otf")]', script, flags=re.M)
            dst.write_text(script, encoding="utf8")
        else:
            shutil.copyfile(source, dst)


def run(engine, project, *args):
    result = subprocess.run([engine, "--headless", "--path", project, *args],
                            encoding="utf8", errors="replace", capture_output=True, timeout=120)
    output = result.stdout + result.stderr
    if result.returncode or "ERROR:" in output:
        raise RuntimeError(output[-2000:])


def build(args):
    vendor = args.templates.resolve().parent
    known = json.loads((ROOT / "native/sources.json").read_text("utf8"))
    with zipfile.ZipFile(verified(args.templates, known["windows.tpz"]["sha256"])) as bundle:
        raw = bundle.read("templates/web_nothreads_release.zip")
    with zipfile.ZipFile(io.BytesIO(raw)) as template:
        engine = template.read("godot.js").decode().replace("</script", r"<\/script")
        # Godot's PWA update probe rejects on file:// origins. This portable build has no PWA.
        probe = '"serviceWorker"in navigator'
        if engine.count(probe) != 2:
            raise ValueError("Review the service-worker hooks in this template")
        engine = "// LSM: skip PWA checks on file URLs. See Godot-LICENSE.txt.\n" + engine.replace(
            probe, '(location.protocol!=="file:"&&"serviceWorker"in navigator)')
        # WebAudio worklets normally live next to the server's loader. A file URL
        # has no server and browsers give this page an opaque origin.
        # Keep the two pinned scripts byte-identical in embedded data URLs.
        for suffix in ("audio.worklet.js", "audio.position.worklet.js"):
            location = "return `${loadPath}." + suffix + "`;"
            if engine.count(location) != 1:
                raise ValueError("Check how this Godot release locates " + suffix)
            data = b64encode(template.read("godot." + suffix)).decode("ascii")
            local = "return 'data:text/javascript;base64," + data + "';"
            engine = engine.replace(location, local)
        engine = "// LSM: load the original WebAudio processors from embedded data URLs.\n" + engine
        wasm = template.read("godot.wasm")
    font = verified(args.font, FONT_HASH)
    notices = {"LICENSE": ROOT / "LICENSE", "NOTICE": ROOT / "NOTICE",
               "NotoSansSC-OFL.txt": ROOT / "docs/brand/NotoSansSC-OFL.txt",
               "README.md": ROOT / "docs/PLAYGROUND.md"}
    for name in ("Godot-LICENSE.txt", "Godot-COPYRIGHT.txt"):
        key = "licenses/" + name
        notices[name] = verified(vendor / key, known[key]["sha256"])
    (ROOT / ".artifacts").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT / ".artifacts") as tmp:
        project = Path(tmp) / "game"
        project.mkdir()
        stage(project, font)
        pack = Path(tmp) / "gamecue.pck"
        run(args.engine, project, "--import")
        with (project / "project.godot").open("a", encoding="utf8") as config:
            config.write('\n[gui]\ntheme/custom_font="res://NotoSansSC.otf"\n')
        run(args.engine, project, "--export-pack", "Web", pack)
        html = (WEB / "index.html").read_text("utf8").replace("@VERSION@", VERSION)
        for name, data in (("ICON", (ROOT / "docs/brand/gamecue.svg").read_bytes()),
                           ("PACK", pack.read_bytes()), ("WASM", wasm)):
            html = html.replace("@" + name + "@", b64encode(data).decode("ascii"))
        html = html.replace("@ENGINE@", engine).replace("\r\n", "\n").replace("\r", "\n")
        # Only our two pinned inline blocks should execute. Hash their exact
        # HTML-parser text, including the leading and trailing line breaks.
        blocks = re.findall(r"<script>(.*?)</script>", html, flags=re.S)
        if len(blocks) != 2 or html.count("@SCRIPTS@") != 1:
            raise ValueError("Unexpected launcher scripts")
        hashes = [b64encode(hashlib.sha256(block.encode()).digest()).decode("ascii") for block in blocks]
        html = html.replace("@SCRIPTS@", " ".join(f"'sha256-{digest}'" for digest in hashes))
        out = Path(tmp) / "play.zip"
        with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            archive.writestr("index.html", html.encode())
            for name, path in notices.items():
                archive.writestr(name, path.read_bytes())
        with zipfile.ZipFile(out) as verify:
            if verify.testzip() is not None:
                raise ValueError("Playground archive failed CRC validation")
        args.output.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(out, args.output)
        print(args.output.name, args.output.stat().st_size, "bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, required=True)
    parser.add_argument("--font", type=Path, required=True)
    parser.add_argument("--templates", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=ROOT / "dist" / VERSION / f"GameCueAI-Playground-{VERSION}.zip")
    build(parser.parse_args())
