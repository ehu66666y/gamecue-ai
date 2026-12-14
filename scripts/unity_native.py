"""Build and probe the optional Windows x64 Unity Assets overlay, entirely offline."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

import package_unity_kit as kit
from build_native import newest
from bundle_models import create
from prepare_vendor import SOURCES, verify

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / ".artifacts/vendor"
BGE = "bge-small-zh-v1.5-q8_0.gguf"
QWEN = "qwen2.5-0.5b-instruct-q4_k_m.gguf"
NOTICES = ("llama.cpp", "ggml", "BGE", "Qwen")
PLUGIN = Path("Assets/Plugins/x86_64")
STREAMING = Path("Assets/StreamingAssets")

# Reviewed inputs from the 0.7.0 Unity and source releases. The native digest
# is also enforced independently by LSM.GameAI.Review/LocalGguf.cs.
KIT_070 = "87ae34d62ae9d70fe933b3b4b639572b07ba4daea0a557116a853f6f4ac0d31d"
NATIVE_070 = "51A589FAE03DE7086CF35D48281C28B012CB2F729BC0974ECD3558D504C08100"
OPENMP_070 = "fdad1758a9e1f9d5a81e18879b3406772115edc92c24bfa36b70c654f325e8e4"
SOURCES_070 = {
    "runtime.cpp": "159c217311de188155e4e174eef0acc1e05ce6ba3460077c2ba0ceb90dd0bf80",
    "runtime.hpp": "b7979432e5d088b20a9ac92d1d7abeb468279ad5fc3f9340e7dd9766849d6269",
    "unity_binding.cpp": "ea118cb90da80198335553320be0cc467a488fa533358686a7b53575ab69b842",
    "sources.json": "8622a6c35d804892586e0c5f55177e9bd816134afd98a056cb8cedd1764e6afe",
}


def digest(file):
    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_inputs(vendor):
    for name in (BGE, QWEN, "llama-cpu.zip", *(f"licenses/{n}-LICENSE.txt" for n in NOTICES),
                 *(item for item in SOURCES if item.startswith("include/"))):
        verify(vendor / name, name)


def build_native(vendor, out):
    plugins = out / PLUGIN
    work = out / "obj"
    notices = out / STREAMING / "GameCue-Licenses"
    for path in (plugins, notices, work, out / "reports"):
        path.mkdir(parents=True)
    programs = Path(os.environ["ProgramFiles(x86)"])
    vswhere = programs / "Microsoft Visual Studio/Installer/vswhere.exe"
    install = subprocess.check_output([vswhere, "-latest", "-products", "*", "-requires",
                                       "Microsoft.VisualStudio.Component.VC.Tools.x86.x64",
                                       "-property", "installationPath", "-utf8"], encoding="utf-8").strip()
    if not install:
        raise RuntimeError("Install the Visual Studio x64 C++ build tools before building this overlay.")
    vc = Path(install) / "VC"
    compiler = newest(vc / "Tools/MSVC")
    tools = compiler / "bin/Hostx64/x64"
    kits = programs / "Windows Kits/10"
    sdk = newest(kits / "Include")
    sdk_lib = kits / "Lib" / sdk.name
    crt = newest(vc / "Redist/MSVC") / "x64/Microsoft.VC143.CRT"
    with zipfile.ZipFile(vendor / "llama-cpu.zip") as archive:
        for name in archive.namelist():
            if re.fullmatch(r"(llama|ggml|ggml-base|libomp|ggml-cpu-[a-z0-9]+)\.dll", name):
                (plugins / name).write_bytes(archive.read(name))
        (notices / "OpenMP.txt").write_bytes(archive.read("LICENSE-LLVM-OpenMP"))
    for name in ("msvcp140.dll", "vcruntime140.dll", "vcruntime140_1.dll"):
        shutil.copyfile(crt / name, plugins / name)
    for name in ("llama", "ggml"):
        table = subprocess.check_output([tools / "dumpbin.exe", "/nologo", "/exports",
                                         plugins / (name + ".dll")], encoding="utf-8", errors="replace")
        symbols = re.findall(r"^\s*\d+\s+[0-9A-F]+\s+[0-9A-F]+\s+((?:ggml|llama)_\w+)\s*$", table, re.M)
        if not symbols:
            raise RuntimeError("Missing exports for " + name)
        (work / (name + ".def")).write_text(f"LIBRARY {name}.dll\nEXPORTS\n" + "\n".join(symbols) + "\n",
                                            encoding="ascii")
        subprocess.run([tools / "lib.exe", "/nologo", "/machine:x64", "/def:" + name + ".def",
                        "/out:" + name + ".lib"], cwd=work, check=True, timeout=60)
    includes = [compiler / "include", sdk / "ucrt", sdk / "shared", sdk / "um", vendor / "include"]
    libs = [compiler / "lib/x64", sdk_lib / "um/x64", sdk_lib / "ucrt/x64"]
    subprocess.run([tools / "cl.exe", "/nologo", "/LD", "/MT", "/std:c++17", "/EHsc",
                    "/utf-8", "/O2", "/W4", "/permissive-", "/Zc:__cplusplus", "/D_CRT_SECURE_NO_WARNINGS",
                    *["/I" + str(path) for path in includes], ROOT / "native/unity_binding.cpp",
                    ROOT / "native/runtime.cpp", "/link", "/DYNAMICBASE", "/NXCOMPAT", "/INCREMENTAL:NO",
                    "/OUT:" + str(plugins / "GameCueUnity.dll"), "/IMPLIB:GameCueUnity.lib",
                    *["/LIBPATH:" + str(path) for path in libs], "llama.lib", "ggml.lib"],
                   check=True, cwd=work, timeout=180)
    for name in NOTICES:
        filename = name + "-LICENSE.txt"
        shutil.copyfile(vendor / "licenses" / filename, notices / filename)
    write_notices(notices)


def third_party_notice():
    return (
        "GameCueUnity.dll and the managed SDK · LSM · Apache-2.0\n"
        "llama.cpp b13171 CPU and ggml · MIT. libomp · see OpenMP.txt.\n"
        "BGE small zh v1.5 Q8_0 from CompendiumLabs · MIT. Qwen2.5 0.5B Instruct Q4_K_M · Apache-2.0.\n"
        "Microsoft Visual C++ Redistributable (x64) · Microsoft terms apply. Verify redistribution "
        "rights for your build before shipping. Unity is supplied separately.\n\n" +
        "\n".join(f"{name}\n{SOURCES[name]['url']}\nSHA-256 {SOURCES[name]['sha256']}\n"
                  for name in ("llama-cpu.zip", BGE, QWEN)))


def write_notices(notices):
    for name in kit.DOCS:
        shutil.copyfile(kit.plain(ROOT / name), notices / name)
    (notices / "THIRD-PARTY.txt").write_text(third_party_notice(), encoding="utf-8")


def read_070(archive, out, threads):
    # Never unpack the old managed package, README, project notices or manifest.
    # All destination names come from the current kit's explicit allowlist.
    assets = [entry for entry in archive.infolist() if entry.filename.startswith("Assets/")]
    if sorted(entry.filename for entry in assets) != sorted(kit.ASSETS):
        raise ValueError("Unexpected, duplicate or missing 0.7.0 Assets member.")
    approved = ({(PLUGIN / (name + ".dll")).as_posix() for name in kit.DLLS}
                | {kit.LICENSES + name for name in kit.THIRD_PARTY | {"OpenMP.txt"}}
                | {kit.BUNDLE + key + ".gguf" for key in kit.MODELS})
    for name in sorted(approved):
        entry = archive.getinfo(name)
        canonical = kit.entry(name)
        if (entry.orig_filename != name or entry.create_system != canonical.create_system or
                entry.external_attr != canonical.external_attr or entry.compress_type != canonical.compress_type):
            raise ValueError("Unexpected 0.7.0 member metadata: " + name)
        target = out / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with archive.open(entry) as source, target.open("xb") as dest:
            shutil.copyfileobj(source, dest, 1024 * 1024)
    write_notices(out / kit.LICENSES)
    manifest = dict(version=1, runtime="llama.cpp", storage="sidecar", threads=threads)
    for key, pin in kit.MODELS.items():
        model = out / kit.BUNDLE / (key + ".gguf")
        manifest[key] = dict(file=model.name, sha256=SOURCES[pin]["sha256"], bytes=model.stat().st_size)
    (out / kit.BUNDLE / "bundle.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (out / "obj").mkdir()
    (out / "reports").mkdir()
    (out / "reports" / kit.CHECKSUMS).write_text(checksums(out), encoding="utf-8", newline="\n")


def verify_reuse(out):
    # Re-hash the staged files, including both GGUF models, independently of
    # the generated checksums and manifest before compiling or loading code.
    files, values = kit.native_files(out, SOURCES)
    lines = []
    for name in sorted(name + ".dll" for name in kit.DLLS):
        key = (PLUGIN / name).as_posix()
        lines.append(f"{name} {files[key].stat().st_size} {values[key].upper()}")
    seal = hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest().upper()
    if len(lines) != 22 or seal != NATIVE_070:
        raise ValueError("Native DLL manifest differs from the 0.7.0 review runtime.")
    if (values[kit.LICENSES + "OpenMP.txt"] != OPENMP_070 or
            files[kit.LICENSES + "THIRD-PARTY.txt"].read_text("utf-8") != third_party_notice()):
        raise ValueError("Unexpected OpenMP or third-party notice.")


def reuse_070(path, version, out, threads, data, *, check, compile_only):
    if version != "0.8.0":
        raise ValueError("The 0.7.0 runtime is approved for 0.8.0 only.")
    for name, pin in SOURCES_070.items():
        if digest(kit.plain(ROOT / "native" / name)) != pin:
            raise ValueError("Changed native source or dependency pins: " + name)
    if not check and (out.exists() or out.is_symlink()):
        raise FileExistsError("Choose a new directory for the overlay, or use --check.")
    out.parent.mkdir(parents=True, exist_ok=True)
    kit.plain(out.parent, folder=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage = out if check else Path(tmp) / "overlay"
        # Check and read the same open file. Never trust an adjacent checksum.
        with kit.plain(path).open("rb") as stream:
            if kit.digest(stream) != KIT_070:
                raise ValueError("Unity 0.7.0 ZIP SHA-256 mismatch.")
            if not check:
                stream.seek(0)
                with zipfile.ZipFile(stream) as archive:
                    read_070(archive, stage, threads)
        verify_reuse(stage)
        kit.plain(stage / "obj", folder=True)
        if check:
            # The compiler and probe rewrite these outputs. Do not follow
            # a link to a file outside the build, even for a trusted recheck.
            for name in ("obj/LSM.GameAI.dll", "obj/NativeSmoke.exe", "reports/mono.log"):
                target = stage / name
                if target.exists() or target.is_symlink():
                    kit.plain(target)
        probe = compile_probe(data, stage)
        if not compile_only:
            smoke(data, stage, probe)
        if not check:
            stage.rename(out)


def compile_probe(data, out):
    net = data / "NetStandard"
    common = [data / "NetCoreRuntime/dotnet.exe", data / "DotNetSdkRoslyn/csc.dll",
              "-nologo", "-noconfig", "-nostdlib", "-langversion:8.0", "-warnaserror+",
              "-define:UNITY_2022_3_OR_NEWER;UNITY_2021_3_OR_NEWER;UNITY_STANDALONE_WIN",
              "-r:" + str(net / "ref/2.1.0/netstandard.dll")]
    common += ["-r:" + str(dll) for dll in sorted((net / "compat/2.1.0/shims/netfx").glob("*.dll"))]
    runtime = out / "obj/LSM.GameAI.dll"
    probe = out / "obj/NativeSmoke.exe"
    sources = sorted((ROOT / "packages/com.lsm.gameai/Runtime").rglob("*.cs"))
    subprocess.run([*common, "-target:library", "-out:" + str(runtime), *sources],
                   check=True, cwd=out / "obj", timeout=60)
    subprocess.run([*common, "-target:exe", "-out:" + str(probe), "-r:" + str(runtime),
                    ROOT / "tests/unity/NativeSmoke.cs"], check=True, cwd=out / "obj", timeout=60)
    return probe


def checksums(out):
    return "".join(f"{digest(path)}  {path.relative_to(out).as_posix()}\n"
                   for path in sorted((out / "Assets").rglob("*")) if path.is_file())


def check_assets(out, vendor):
    """Validate packaged notices and binaries independently of the build's checksums."""
    plugins = out / PLUGIN
    notices = out / STREAMING / "GameCue-Licenses"
    verify(vendor / "llama-cpu.zip", "llama-cpu.zip")
    with zipfile.ZipFile(vendor / "llama-cpu.zip") as archive:
        packaged = {name for name in archive.namelist()
                    if re.fullmatch(r"(llama|ggml|ggml-base|libomp|ggml-cpu-[a-z0-9]+)\.dll", name)}
        if not {"llama.dll", "ggml-base.dll", "ggml.dll", "ggml-cpu-x64.dll", "libomp.dll"} <= packaged:
            raise ValueError("Missing required CPU backend.")
        for name in packaged:
            if (plugins / name).read_bytes() != archive.read(name):
                raise ValueError("Unexpected CPU runtime: " + name)
        if (notices / "OpenMP.txt").read_bytes() != archive.read("LICENSE-LLVM-OpenMP"):
            raise ValueError("Unexpected LLVM OpenMP notice.")
    for name in ("LICENSE", "NOTICE", "AUTHORS.md"):
        if (notices / name).read_bytes() != (ROOT / name).read_bytes():
            raise ValueError("Unexpected GameCue notice: " + name)
    licenses = {name + "-LICENSE.txt" for name in NOTICES}
    for name in licenses:
        verify(notices / name, "licenses/" + name)
    licenses.update(("LICENSE", "NOTICE", "AUTHORS.md", "OpenMP.txt", "THIRD-PARTY.txt"))
    packaged.update(("GameCueUnity.dll", "msvcp140.dll", "vcruntime140.dll", "vcruntime140_1.dll"))
    expected = {plugins / name for name in packaged} | {notices / name for name in licenses}
    expected.update(out / STREAMING / "gamecue" / name for name in ("bundle.json", "intent.gguf", "generate.gguf"))
    if expected != {p for p in (out / "Assets").rglob("*") if p.is_file()}:
        raise ValueError("Unexpected Unity overlay contents.")


def run_mono(editor, argv):
    # Unity 2022.3 ships a 32-bit bin/mono.exe even for a 64-bit Editor.
    # Host its real x64 Mono runtime in a fresh child with no UnityEngine.
    import ctypes as c
    if c.sizeof(c.c_void_p) != 8:
        raise RuntimeError("Use Windows x64 Python to host Unity's embedded Mono.")
    base = Path(editor).resolve(strict=True).parent / "Data/MonoBleedingEdge"
    # There is no Editor plugin importer in this process. Resolve the exact
    # packaged module, including its app-local dependencies, by absolute path.
    plugin = Path(argv[0]).resolve(strict=True).parents[1] / PLUGIN
    directory = os.add_dll_directory(str(plugin))
    library = c.CDLL(str(plugin / "GameCueUnity.dll"))
    if library.gc_abi() != 1:
        raise RuntimeError("Unexpected native ABI.")
    mono = c.CDLL(str(base / "EmbedRuntime/mono-2.0-bdwgc.dll"))
    ptr, text = c.c_void_p, c.c_char_p

    def bind(name, result, *args):
        fn = getattr(mono, name)
        fn.argtypes, fn.restype = args, result
        return fn

    bind("mono_set_dirs", None, text, text)(str(base / "lib").encode(), str(base / "etc").encode())
    bind("mono_config_parse", None, text)(None)
    domain = bind("mono_jit_init_version", ptr, text, text)(b"GameCueNative", b"v4.0.30319")
    if not domain:
        raise RuntimeError("Unity x64 Mono failed to initialize.")
    try:
        assembly = bind("mono_domain_assembly_open", ptr, ptr, text)(domain, argv[0].encode())
        if not assembly:
            raise RuntimeError("Failed to load the native smoke assembly.")
        arguments = (text * (len(argv) + 1))(*(arg.encode() for arg in argv))
        execute = bind("mono_jit_exec", c.c_int, ptr, ptr, c.c_int, c.POINTER(text))
        return execute(domain, assembly, len(argv), arguments)
    finally:
        bind("mono_jit_cleanup", None, ptr)(domain)
        directory.close()


def smoke(data, out, probe):
    root = out / STREAMING / "gamecue"
    manifest = json.loads((root / "bundle.json").read_text("utf-8"))
    args = [root, str(manifest["threads"])]
    for kind, name in (("intent", BGE), ("generate", QWEN)):
        file = root / (kind + ".gguf")
        row = manifest[kind]
        if row != {"file": file.name, "sha256": SOURCES[name]["sha256"], "bytes": file.stat().st_size}:
            raise ValueError("Bundle mismatch: " + kind)
        args.extend([str(row["bytes"]), row["sha256"]])
    if manifest["version"] != 1 or manifest["runtime"] != "llama.cpp" or manifest["storage"] != "sidecar":
        raise ValueError("Unexpected gamecue/bundle.json")
    result = subprocess.run([sys.executable, Path(__file__).resolve(), "--mono-host",
                             data.parent / "Unity.exe", probe, *args], cwd=out / "obj", stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, timeout=180)
    (out / "reports/mono.log").write_bytes(result.stdout)
    log = result.stdout.decode("utf-8-sig", errors="replace").lstrip("\ufeff").replace("\r", "")
    print(log[-2600:].encode(sys.stdout.encoding, errors="replace").decode(sys.stdout.encoding), flush=True)
    result.check_returncode()
    if not re.search(r"^GAMECUE_UNITY_NATIVE checks=[1-9]\d* failures=0\s*$", log, re.M):
        raise RuntimeError("Unity Mono did not confirm native inference.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--editor", type=Path, required=True, help="Existing Unity 2022.3 Editor/Unity.exe")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--vendor", type=Path, default=VENDOR)
    source.add_argument("--reuse-0.7.0", dest="reuse", type=Path, metavar="ZIP",
                        help="Use the pinned 0.7.0 Windows x64 Unity ZIP for 0.8.0, without vendor files or MSVC")
    parser.add_argument("--output", type=Path, help="New native directory, defaults to the current package version")
    parser.add_argument("--threads", type=int, choices=range(1, 9), default=4)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--compile-only", action="store_true", help="Build without loading models in Mono")
    mode.add_argument("--check", action="store_true", help="Recheck your own trusted build and rerun Mono")
    args = parser.parse_args()
    data = args.editor.resolve(strict=True).parent / "Data"
    version = json.loads((ROOT / "packages/com.lsm.gameai/package.json").read_text("utf8"))["version"]
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        raise ValueError("Unexpected Unity version")
    out = args.output or ROOT / ".artifacts" / f"unity-native-{version}"
    if args.reuse:
        reuse_070(args.reuse.absolute(), version, out.absolute(), args.threads, data,
                  check=args.check, compile_only=args.compile_only)
        print("Unity Windows x64 overlay (verified 0.7.0 DLLs):", out / "Assets")
        return
    out = out.resolve()
    vendor = args.vendor.resolve(strict=True)
    lock = out / "reports/SHA256SUMS.txt"
    if args.check:
        if not lock.is_file() or lock.read_text("utf-8") != checksums(out):
            raise ValueError("Assets have changed. Rebuild the overlay in a fresh directory.")
    else:
        if out.exists():
            raise FileExistsError("Choose a new directory for the overlay, or use --check.")
        verify_inputs(vendor)
        build_native(vendor, out)
        create(out / STREAMING / "gamecue", chat=vendor / QWEN, intent=vendor / BGE,
               storage="sidecar", threads=args.threads)
        lock.write_text(checksums(out), encoding="utf-8", newline="\n")
    check_assets(out, vendor)
    probe = compile_probe(data, out)
    if not args.compile_only:
        smoke(data, out, probe)
    print("Unity Windows x64 overlay:", out / "Assets")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--mono-host"]:
        sys.exit(run_mono(sys.argv[2], sys.argv[3:]))
    main()
