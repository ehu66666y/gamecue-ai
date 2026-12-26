"""Rebuild both local Windows x64 workers from the approved 0.9.7 CPU package."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

if __package__:
    from . import source
else:
    import source


HERE = Path(__file__).resolve().parent
WORKER = "StoryWorker.exe"
ADAPTER = "StoryAdapter.exe"
MODEL = "qwen2.5-0.5b-instruct-q4_k_m.gguf"
ORIGINAL_MANIFEST = "1af40e8dd133bccdc8ac70c4604a5f67f63d109129d072499fa59939a0c8f8b7"
LOCK = "173a96573e5e4947156dfd77b3630781c695f68d7f5b263f47a51097461b42bc"
MSVC = "14.44.35207"
SDK = "10.0.26100.0"


def check(ok, why):
    if not ok:
        raise ValueError(why)


def digest(path):
    with path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def read(path, expected):
    data = path.read_bytes()
    check(sha256(data).hexdigest() == expected, "Checksum mismatch " + path.name)
    return data


def check_names(folder, names):
    check({p.name for p in folder.iterdir()} == set(names), "Unexpected contents in " + folder.name)


def write(path, data):
    with path.open("xb") as f:
        f.write(data)


def destination(path, *inputs):
    path = path.absolute()
    check(not path.exists() and not path.is_symlink(), "Choose a fresh output path")
    target = path.resolve()
    check(all(not target.is_relative_to(folder.resolve(strict=True)) for folder in inputs),
          "Choose an output path outside the inputs")
    return path


def json_bytes(record):
    return (json.dumps(record, ensure_ascii=False, indent=2)+"\n").encode()


def environment(temp, host=None):
    system = Path(os.environ["SystemRoot"])
    paths = [system/"System32"] if host is None else [host, system/"System32"]
    return {"SystemRoot": str(system), "WINDIR": str(system),
            "PATH": os.pathsep.join(map(str, paths)), "TEMP": str(temp), "TMP": str(temp)}


@contextmanager
def scratch(base):
    base = base.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="build-", dir=base) as temp:
        root = Path(temp).resolve(strict=True)
        check(root.parent == base, "Temporary directory escaped the requested output")
        yield root


def run(root, command, host=None, **env):
    result = subprocess.run(command, cwd=root, env={**environment(root, host), **env},
                            capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW, timeout=120)
    if result.returncode:
        raise RuntimeError((result.stdout + result.stderr)[-4096:].decode("utf8", "replace"))
    return result.stdout.decode("utf8", "replace")


def microsoft(root, paths):
    # Authenticode is checked before the locator or the build tools run.
    # Arguments are data in a private environment, never shell instructions.
    shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    code = """
    $ErrorActionPreference = 'Stop'
    foreach ($file in ($env:GAMECUE_TOOLS -split ';')) {
        $sig = Get-AuthenticodeSignature -LiteralPath $file
        if ($sig.Status -ne 'Valid' -or $sig.SignerCertificate.Subject -notmatch '(^|, )O=Microsoft Corporation(,|$)') {
            throw "Microsoft signature required for $file"
        }
    }"""
    check(all(p.is_file() and ";" not in str(p) for p in paths), "Missing Microsoft build tool")
    run(root, [shell, "-NoProfile", "-NonInteractive", "-Command", code],
        GAMECUE_TOOLS=";".join(map(str, paths)))


def tools(root):
    programs = Path(os.environ["ProgramFiles(x86)"])
    locator = programs / "Microsoft Visual Studio/Installer/vswhere.exe"
    microsoft(root, [locator])
    locations = run(root, [locator, "-products", "*", "-requires",
                           "Microsoft.VisualStudio.Component.VC.Tools.x86.x64", "-property",
                           "installationPath", "-utf8"], ProgramData=os.environ["ProgramData"]).splitlines()
    candidates = [Path(path)/"VC/Tools/MSVC"/MSVC for path in locations if Path(path).is_absolute()]
    vc = next((folder for folder in candidates if folder.is_dir()), None)
    check(vc is not None, "MSVC " + MSVC + " x64 required")
    host = vc / "bin/Hostx64/x64"
    sdk = programs / "Windows Kits/10/Include" / SDK
    check((sdk/"um/windows.h").is_file(), "Windows SDK " + SDK + " required")
    microsoft(root, [host/name for name in ("cl.exe", "link.exe", "lib.exe", "dumpbin.exe",
                                             "c1xx.dll", "c2.dll", "mspdb140.dll", "mspdbcore.dll")])
    return vc, sdk


def seals(assets):
    return "".join('    {L"' + name + '", "' + pin + '"},\n'
                   for name, pin in assets.items()).encode("ascii")


def compile_worker(root, headers, inputs, assets, pins, cpp, vc, sdk):
    host = vc / "bin/Hostx64/x64"
    sdk_lib = sdk.parents[1] / "Lib" / sdk.name
    for name, pin in inputs["headers"].items():
        write(root/name, read(headers/name, pin))
    write(root/"worker.cpp", cpp)
    write(root/"sealed.hpp", seals(pins))
    for stem in ("llama", "ggml"):
        path = assets / (stem+".dll")
        check(digest(path) == pins[path.name], "Changed import " + path.name)
        exports = run(root, [host/"dumpbin.exe", "/nologo", "/exports", path], host)
        names = re.findall(r"^\s*\d+\s+[0-9A-F]+\s+[0-9A-F]+\s+((?:ggml|llama)_\w+)\s*$", exports, re.M)
        check(names and len(names) == len(set(names)), "Missing or duplicate exports " + stem)
        write(root/(stem+".def"), ("LIBRARY "+stem+".dll\nEXPORTS\n"+"\n".join(names)+"\n").encode("ascii"))
        run(root, [host/"lib.exe", "/nologo", "/machine:x64", "/def:"+stem+".def", "/out:"+stem+".lib"], host)
    include = [vc/"include", sdk/"ucrt", sdk/"shared", sdk/"um"]
    libs = [vc/"lib/x64", sdk_lib/"um/x64", sdk_lib/"ucrt/x64"]
    record = run(root, [host/"cl.exe", "/nologo", "/MT", "/std:c++17", "/EHsc", "/utf-8", "/O2",
                        "/W4", "/permissive-", "/Zc:__cplusplus", "/D_CRT_SECURE_NO_WARNINGS", "/Brepro",
                        *["/I"+str(p) for p in include], "/I.", "worker.cpp", "/link", "/Brepro",
                        "/DYNAMICBASE", "/NXCOMPAT", "/INCREMENTAL:NO", "/DELAYLOAD:llama.dll",
                        "/DELAYLOAD:ggml.dll", "/OUT:"+WORKER, *["/LIBPATH:"+str(p) for p in libs],
                        "delayimp.lib", "bcrypt.lib", "llama.lib", "ggml.lib"], host)
    if len(record.strip().splitlines()) > 1:
        print(record.strip())
    return (root/WORKER).read_bytes()


def original(path):
    manifest = json.loads(read(path/"manifest.json", ORIGINAL_MANIFEST))
    check(len(manifest["assets"]) == 22 and manifest["model"]["sha256"] == manifest["assets"][MODEL],
          "Wrong CPU/model inventory")
    check_names(path, [WORKER, "StoryWorker.sha256", "manifest.json", "assets", "Licenses"])
    read(path/WORKER, manifest["worker"])
    check((path/"StoryWorker.sha256").read_bytes() == (manifest["worker"]+"\n").encode(), "Old pin")
    return manifest


def copy_checked(path, target, expected):
    check_names(path, expected)
    target.mkdir()
    for name, pin in expected.items():
        shutil.copyfile(path/name, target/name)
        check(digest(target/name) == pin, "Checksum mismatch " + name)


def build(story, headers, output, *, repeat=False):
    check(os.name == "nt", "Windows x64 required")
    inputs = json.loads(read(HERE/"inputs.json", LOCK))
    manifest = original(story)
    sources = source.sources()
    dlls = {name: pin for name, pin in manifest["assets"].items() if name.endswith(".dll")}
    check(seals(dlls) == (source.BASE/"autostory/source/sealed.hpp").read_bytes(), "Unexpected adapter seals")
    output = destination(output, story, headers, source.BASE)
    output.mkdir(parents=True)
    output = output.resolve(strict=True)
    with scratch(output) as temp:
        vc, sdk = tools(temp)
        root = temp/"GameCueStory"
        root.mkdir()
        copy_checked(story/"Licenses", root/"Licenses", inputs["licenses"])
        copy_checked(story/"assets", root/"assets", manifest["assets"])
        products = {}
        for name, flags in ((source.STOCK, manifest["assets"]), (source.ADAPTER, dlls)):
            for _ in range(2 if repeat else 1):
                with scratch(temp) as build_dir:
                    binary = compile_worker(build_dir, headers, inputs, root/"assets", flags, sources[name], vc, sdk)
                check(products.setdefault(name, binary) == binary, "Non-reproducible executable " + name)
        worker = products[source.STOCK]
        adapter = products[source.ADAPTER]
        manifest["worker"] = sha256(worker).hexdigest()
        write(root/WORKER, worker)
        write(root/"StoryWorker.sha256", (manifest["worker"]+"\n").encode())
        write(root/"manifest.json", json_bytes(manifest))
        report = dict(worker=manifest["worker"], manifest=digest(root/"manifest.json"),
                      adapter=sha256(adapter).hexdigest(), source={n: sha256(s).hexdigest() for n,s in sources.items()},
                      base=ORIGINAL_MANIFEST, assets=len(manifest["assets"]), licenses=len(inputs["licenses"]),
                      msvc=MSVC, sdk=SDK, repeated=repeat)
        check(root.resolve().parent == temp and temp.parent == output, "Output mismatch")
        root.rename(output/"GameCueStory")
        write(output/ADAPTER, adapter)
        write(output/"build.json", json_bytes(report))
    return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--story", type=Path, required=True, help="The original 0.9.7 GameCueStory")
    cli.add_argument("--headers", type=Path, required=True, help="Pinned b13171 include directory")
    cli.add_argument("--out", type=Path, required=True, help="New output directory")
    cli.add_argument("--repeat", action="store_true", help="Require two byte-identical builds of each program")
    args = cli.parse_args()
    print(json.dumps(build(args.story, args.headers, args.out, repeat=args.repeat), indent=2))
