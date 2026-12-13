"""Build the optional Godot 4.8 Windows adapter from locally verified SDK inputs."""
import argparse
from pathlib import Path
import os
import re
import shutil
import subprocess
import zipfile
from prepare_vendor import SOURCES, verify

ROOT = Path(__file__).resolve().parents[1]


def newest(folder):
    return max((p for p in folder.iterdir() if re.fullmatch(r"[0-9.]+", p.name)),
               key=lambda p: tuple(map(int, p.name.split("."))))


def build(engine, vendor, output):
    programs = Path(os.environ["ProgramFiles(x86)"])
    vswhere = programs / "Microsoft Visual Studio/Installer/vswhere.exe"
    install = subprocess.check_output([vswhere, "-latest", "-products", "*", "-requires",
                                       "Microsoft.VisualStudio.Component.VC.Tools.x86.x64",
                                       "-property", "installationPath", "-utf8"], encoding="utf-8").strip()
    if not install:
        raise RuntimeError("Visual Studio C++ build tools not found.")
    vc = Path(install) / "VC"
    compiler = newest(vc / "Tools/MSVC")
    tools = compiler / "bin/Hostx64/x64"
    kits = programs / "Windows Kits/10"
    sdk = newest(kits / "Include")
    sdk_lib = kits / "Lib" / sdk.name
    crt = newest(vc / "Redist/MSVC") / "x64/Microsoft.VC143.CRT"
    out = output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    work = out.parent / "obj"
    work.mkdir(exist_ok=True)
    subprocess.run([engine, "--headless", "--dump-gdextension-interface"], cwd=work, check=True, timeout=20)

    archive = vendor / "llama-cpu.zip"
    for entry in SOURCES:
        if entry.startswith("include/") or entry == "llama-cpu.zip":
            verify(vendor / entry, entry)
    with zipfile.ZipFile(archive) as files:
        for name in files.namelist():
            if re.fullmatch(r"(llama|ggml|ggml-base|libomp|ggml-cpu-[a-z0-9]+)\.dll", name):
                (out / name).write_bytes(files.read(name))
        (out / "LICENSE-LLVM-OpenMP").write_bytes(files.read("LICENSE-LLVM-OpenMP"))
    for name in ("msvcp140.dll", "vcruntime140.dll", "vcruntime140_1.dll"):
        shutil.copyfile(crt / name, out / name)

    for name in ("llama", "ggml"):
        exports = subprocess.check_output([tools / "dumpbin.exe", "/nologo", "/exports",
                                           out / (name + ".dll")], encoding="utf-8", errors="replace")
        symbols = re.findall(r"^\s*\d+\s+[0-9A-F]+\s+[0-9A-F]+\s+((?:ggml|llama)_\w+)\s*$", exports, re.M)
        if not symbols:
            raise RuntimeError("Missing exports for " + name)
        (work / (name + ".def")).write_text("LIBRARY " + name + ".dll\nEXPORTS\n" + "\n".join(symbols) + "\n",
                                             encoding="ascii")
        subprocess.run([tools / "lib.exe", "/nologo", "/machine:x64", "/def:" + name + ".def",
                        "/out:" + name + ".lib"], cwd=work, check=True)
    includes = [compiler / "include", sdk / "ucrt", sdk / "shared", sdk / "um", work, vendor / "include"]
    libs = [compiler / "lib/x64", sdk_lib / "um/x64", sdk_lib / "ucrt/x64"]
    subprocess.run([tools / "cl.exe", "/nologo", "/LD", "/MT", "/std:c++17", "/EHsc",
                    "/utf-8", "/O2", "/W4", "/permissive-", "/Zc:__cplusplus", "/D_CRT_SECURE_NO_WARNINGS",
                    *["/I" + str(path) for path in includes], ROOT / "native/godot_binding.cpp",
                    ROOT / "native/runtime.cpp", "/link", "/DYNAMICBASE", "/NXCOMPAT", "/INCREMENTAL:NO",
                    "/OUT:" + str(out / "gamecue.dll"), "/IMPLIB:gamecue.lib",
                    *["/LIBPATH:" + str(path) for path in libs], "llama.lib", "ggml.lib"],
                   check=True, cwd=work)
    shutil.copyfile(ROOT / "native/gamecue.gdextension", out / "gamecue.gdextension")
    print("Built", out / "gamecue.dll")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--engine", type=Path, required=True)
    parser.add_argument("--vendor", type=Path, default=ROOT / ".artifacts/vendor")
    parser.add_argument("--output", type=Path, default=ROOT / ".artifacts/native/runtime")
    args = parser.parse_args()
    build(args.engine.resolve(strict=True), args.vendor.resolve(strict=True), args.output)
