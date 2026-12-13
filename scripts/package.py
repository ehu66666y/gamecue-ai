"""Build local, framework-dependent distribution packages. No publishing or downloads."""
import gzip
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tarfile
import tempfile
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "packages/com.lsm.gameai"
VERSION = json.loads((PACK / "package.json").read_text(encoding="utf-8"))["version"]
OUT = ROOT / "dist"


def checked_files(root):
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise ValueError(f"Symlink in release input: {path}")
        if path.is_file():
            if path.suffix.lower() not in {".json", ".cs", ".md", ".meta", ".asmdef", ".gd",
                                          ".py", ".dll", ".xml", ".config", ".yml"}:
                raise ValueError(f"Unexpected file in release: {path}")
            yield path


def package_unity(target):
    with target.open("wb") as output, gzip.GzipFile(fileobj=output, mode="wb", mtime=0) as gz:
        with tarfile.open(fileobj=gz, mode="w", format=tarfile.USTAR_FORMAT) as archive:
            for path in checked_files(PACK):
                entry = tarfile.TarInfo("package/" + path.relative_to(PACK).as_posix())
                data = path.read_bytes()
                entry.size = len(data)
                entry.mode = 0o644
                archive.addfile(entry, io.BytesIO(data))
    with tarfile.open(target) as archive:
        for name in ("package.json", "Runtime/GameAIClient.cs", "Samples~/Harbor/harbor.json",
                     "LICENSE.md", "Samples~/LLMUnity/LLMUnityModel.cs"):
            archive.getmember("package/" + name)


def package_tools(target, work):
    for project, folder in (("tools/GameAI.Cli", "cli"), ("src/LSM.GameAI.Bridge", "bridge")):
        subprocess.run(["dotnet", "publish", project, "--no-restore", "--nologo", "-c", "Release",
                        "-p:UseAppHost=false", "-p:IsTransformWebConfigDisabled=true",
                        "-o", work / folder], cwd=ROOT, check=True)
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        def write(path, name):
            item = zipfile.ZipInfo(name)
            item.compress_type = zipfile.ZIP_DEFLATED
            item.external_attr = 0o100644 << 16
            archive.writestr(item, path.read_bytes())

        for path in checked_files(work):
            write(path, path.relative_to(work).as_posix())
        for name in ("LICENSE", "AUTHORS.md", "docs/API.md", "docs/MODELS.md", "docs/INTEGRATION.md",
                     "docs/openapi.json", "examples/godot/game_ai.gd", "examples/python/game_ai.py",
                     "examples/pocket/intent.json", "examples/pocket/lines.json",
                     "packages/com.lsm.gameai/Samples~/Harbor/harbor.json"):
            write(ROOT / name, name)
        write(ROOT / "TOOLS.md", "README.md")
        write(ROOT / "src/LSM.GameAI/bin/Release/netstandard2.1/LSM.GameAI.dll",
              "sdk/netstandard2.1/LSM.GameAI.dll")
    with zipfile.ZipFile(target) as archive:
        if archive.testzip() is not None:
            raise RuntimeError("ZIP integrity check failed.")
        for path in (p for p in archive.namelist() if p.endswith(".dll")):
            data = archive.read(path)
            if any(str(ROOT).encode(encoding) in data for encoding in ("utf-8", "utf-16le")):
                raise RuntimeError("Local build path in " + path)
        for name in ("cli/GameAI.Cli.dll", "bridge/LSM.GameAI.Bridge.dll", "sdk/netstandard2.1/LSM.GameAI.dll"):
            archive.getinfo(name)
        archive.extractall(work / "smoke")
    subprocess.run(["dotnet", "cli/GameAI.Cli.dll", "validate",
                    "packages/com.lsm.gameai/Samples~/Harbor/harbor.json"],
                   cwd=work / "smoke", check=True)


def main():
    version = ET.parse(ROOT / "Directory.Build.props").findtext(".//Version")
    if VERSION != version or (PACK / "LICENSE.md").read_bytes() != (ROOT / "LICENSE").read_bytes():
        raise RuntimeError("Version or license mismatch between SDK and Unity package.")
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUT) as folder:
        stage = Path(folder)
        unity = stage / f"com.lsm.gameai-{VERSION}.tgz"
        tools = stage / f"LSM.GameAI-tools-{VERSION}.zip"
        package_unity(unity)
        package_tools(tools, stage / "tools")
        sums = stage / "SHA256SUMS.txt"
        sums.write_text("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n"
                                for p in (unity, tools)), encoding="ascii", newline="\n")
        for item in (unity, tools, sums):
            print(item.name, item.stat().st_size, "bytes")
            item.replace(OUT / item.name)


if __name__ == "__main__":
    main()
