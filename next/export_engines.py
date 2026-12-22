"""Build standalone engine packages from one verified GameCue developer kit."""
from __future__ import annotations

import argparse
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path, PurePosixPath
import re
import tarfile
import zipfile

HERE = Path(__file__).resolve().parent
VERSION = "1.0.0-preview.17"
PACKAGE = "com.lsm.gameai"
GODOT = f"GameCue-Godot-{VERSION}.zip"
EXAMPLE = f"GameCue-Godot-Example-{VERSION}.zip"
UNITY = f"{PACKAGE}-{VERSION}.tgz"

# Destinations below are relative to the reader add-on and runtime assembly.
# Keep source names unchanged so relative script references still resolve.
SHARED = (
    ("forecast/runtime", "ObservationForecast", "observation_forecast"),
    ("latent/runtime", "TideProbe", "tide_probe"),
    ("habits/runtime", "GestureHabits", "gesture_habits"),
    ("direction/runtime", "GestureDirection", "gesture_direction"),
    ("habits/retention/runtime", "GestureRetention", "gesture_retention"),
    ("tendency/runtime", "GestureTendency", "gesture_tendency"),
    ("advice", "ReferenceAdvice", "reference_advice"),
    ("prelude", "ReaderPrelude", "reader_prelude"),
)


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def digest(data):
    return sha256(data).hexdigest()


def manifest(files):
    return "".join(f"{digest(b)}  {k}\n" for k, b in sorted(files.items())).encode()


def safe_name(name):
    path = PurePosixPath(name)
    return (path.parts and path.as_posix() == name and not path.is_absolute()
            and all(part not in (".", "..") for part in path.parts)
            and not re.search(r'[\\:\x00-\x1f]', name))


def read_kit(root):
    root = root.resolve(strict=True)
    pins = json.loads((HERE / "distribution.json").read_bytes())
    ledger = (root / "SHA256SUMS.txt").read_bytes()
    require(digest(ledger) == pins["publicDeveloper"], "Build this edition with next/build.py first")
    files = {}
    for row in ledger.decode().splitlines():
        pin, name = row.split("  ", 1)
        require(safe_name(name) and name not in files, "Unsafe or repeated kit member")
        path = root / name
        require(path.resolve(strict=True).is_relative_to(root) and not path.is_symlink(), name)
        raw = path.read_bytes()
        require(digest(raw) == pin, "Unexpected content in " + name)
        files[name] = raw
    require(manifest(files) == ledger, "Noncanonical kit inventory")
    require(digest(files["DevKit/SHA256SUMS.txt"]) == pins["publicKit"], "SDK ledger mismatch")
    return files


def put(files, name, raw):
    require(safe_name(name) and name.casefold() not in {k.casefold() for k in files},
            "Duplicate or unsupported path " + name)
    files[name] = raw


def subset(files, prefix):
    return {key[len(prefix):]: raw for key, raw in files.items() if key.startswith(prefix)}


def godot(files):
    source = subset(files, "DevKit/Godot/")
    addon = {"addons/" + k: v for k, v in subset(source, "addons/").items()}
    for folder, _, script in SHARED:
        put(addon, "addons/gamecue_reader/" + script + ".gd", files[f"{folder}/{script}.gd"])
    path = "addons/gamecue_ai/specialists.gd"
    put(addon, path, files["autofit/" + path])
    # The in-project package must never replace the host project or add an autoload.
    require(all(k.startswith(("addons/gamecue_ai/", "addons/gamecue_reader/")) for k in addon),
            "Unexpected installation root")
    project = dict(addon)
    for k, raw in source.items():
        if not k.startswith("addons/"):
            put(project, k, raw)
    for name in ("LICENSE", "NOTICE", "AUTHORS.txt"):
        put(project, name, files["DevKit/" + name])
    for name in ("README.md", "README.zh-CN.md"):
        put(project, name, (HERE / "engines" / name).read_bytes())
    return addon, project


def unity_meta(name, *, folder=False):
    # Preserve references for existing runtime scripts. New IDs use a stable
    # namespace independent of the archive name, version and build location.
    source = HERE.parent / "packages" / PACKAGE / (name + ".meta")
    if source.is_file():
        return source.read_bytes().replace(b"\r\n", b"\n")
    guid = digest((PACKAGE + "/" + name).encode())[:32]
    extra = ""
    if folder:
        importer = "DefaultImporter"
    elif name.endswith(".cs"):
        importer = "MonoImporter"
        extra = "  serializedVersion: 2\n  defaultReferences: []\n  executionOrder: 0\n  icon: {instanceID: 0}\n"
    elif name.endswith(".asmdef"):
        importer = "AssemblyDefinitionImporter"
    elif name == "package.json":
        importer = "PackageManifestImporter"
    else:
        importer = "TextScriptImporter"
    prefix = "folderAsset: yes\n" if folder else ""
    body = (f"fileFormatVersion: 2\nguid: {guid}\n{prefix}{importer}:\n{extra}"
            "  externalObjects: {}\n  userData:\n  assetBundleName:\n  assetBundleVariant:\n")
    return body.encode()


def unity(files):
    source = subset(files, "DevKit/CSharp/")
    sample = "Samples~/GameCue"
    result = {}
    for name, raw in source.items():
        if name.startswith("Runtime/"):
            put(result, name, raw)
        elif name.startswith("Samples/"):
            put(result, sample + "/" + name.removeprefix("Samples/"), raw)
        elif name == "Resources/GameCueLab.bytes":
            put(result, "Runtime/" + name, raw)
        elif name == "Resources/GameCueRainLane.png":
            put(result, sample + "/" + name, raw)
        elif name in ("LICENSE.txt", "NOTICE.txt"):
            put(result, name.replace(".txt", ".md"), raw)
        else:
            raise ValueError("Unmapped Unity input " + name)
    for folder, script, _ in SHARED:
        put(result, "Runtime/" + script + ".cs", files[f"{folder}/{script}.cs"])
    put(result, "Runtime/ReaderStartup.cs", files["startup/ReaderStartup.cs"])
    put(result, sample + "/GameCueStartup.cs", files["startup/GameCueStartup.cs"])
    for name in ("README.md", "README.zh-CN.md"):
        put(result, name, (HERE / "engines" / name).read_bytes())
    put(result, "AUTHORS.md", files["DevKit/AUTHORS.txt"])
    spec = {
        "name": PACKAGE, "displayName": "GameCue AI", "version": VERSION,
        "description": "Local intent recognition, cancelable proposals and optional gesture memory for game characters.",
        "unity": "2022.3", "license": "Apache-2.0", "author": {"name": "LSM"},
        "keywords": ["npc", "local", "offline", "dialogue", "simulation"],
        "dependencies": {"com.unity.modules.imgui": "1.0.0"},
        "samples": [{"displayName": "GameCue scenes", "path": sample,
                     "description": "Add Stock Desk to an empty object to try local proposals and withdrawals."}],
    }
    put(result, "package.json", (json.dumps(spec, indent=2) + "\n").encode())
    folders = set()
    for name in list(result):
        if name.startswith("Samples~/"):
            continue
        folders.update(p.as_posix() for p in PurePosixPath(name).parents if p.parts)
        put(result, name + ".meta", unity_meta(name))
    for name in sorted(folders):
        put(result, name + ".meta", unity_meta(name, folder=True))
    return {"package/" + k: v for k, v in result.items()}


def check_contents(files, addon, project, package):
    for archive in (addon, project, package):
        require(archive and all(safe_name(k) for k in archive), "Invalid archive path")
        require(len(set(k.casefold() for k in archive)) == len(archive), "Case-insensitive path collision")
    require(all(project[k] == v for k, v in addon.items()), "Different example runtime")
    require(all(k.startswith(("addons/gamecue_ai/", "addons/gamecue_reader/")) for k in addon),
            "Non-runtime material in add-on")
    require(addon["addons/gamecue_reader/speech.bin"] == package["package/Runtime/Resources/GameCueLab.bytes"],
            "Engine models differ")
    for k in ("LICENSE", "NOTICE"):
        require(package["package/" + k + ".md"] == project[k] == files["DevKit/" + k], "License mismatch")
        for folder in ("gamecue_reader", "gamecue_ai"):
            require(addon[f"addons/{folder}/{k}.txt"] == project[k], "Missing notices")
    spec = json.loads(package["package/package.json"])
    require((spec["name"], spec["version"]) == (PACKAGE, VERSION), "Unity manifest")
    guids = set()
    for k, data in package.items():
        if "/Samples~/" in k:
            require(not k.endswith(".meta"), "Do not retain sample import IDs")
        elif k.endswith(".meta"):
            found = re.findall(rb"(?m)^guid: ([0-9a-f]{32})$", data)
            require(len(found) == 1 and found[0] not in guids, "Missing or duplicate asset ID " + k)
            guids.add(found[0])
        else:
            require(k + ".meta" in package, "No import metadata " + k)
            for parent in list(PurePosixPath(k).parents)[:-2]:
                require(str(parent) + ".meta" in package, "Missing folder metadata " + str(parent))
    require("package/" + spec["samples"][0]["path"] + "/GameCueDesk.cs" in package, "Unity sample")
    for tree in (addon, project):
        for name, raw in tree.items():
            if name.endswith((".gd", ".tscn", ".godot")):
                for path in re.findall(r'(?:preload\(|path=|main_scene=)"([^"]+)"', raw.decode()):
                    target = path[6:] if path.startswith("res://") else str(PurePosixPath(name).parent / path)
                    require(target in tree, f"{name} refers to missing {target}")


def archive_bytes(name, files):
    buffer = io.BytesIO()
    if name == UNITY:
        with gzip.GzipFile(fileobj=buffer, mode="wb", mtime=0, filename="") as compressed:
            with tarfile.open(fileobj=compressed, mode="w", format=tarfile.USTAR_FORMAT) as tar:
                for key, raw in sorted(files.items()):
                    entry = tarfile.TarInfo(key)
                    entry.size = len(raw)
                    entry.mode = 0o644
                    tar.addfile(entry, io.BytesIO(raw))
    else:
        with zipfile.ZipFile(buffer, "w") as z:
            for key, raw in sorted(files.items()):
                entry = zipfile.ZipInfo(key)
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
                z.writestr(entry, raw, compress_type=zipfile.ZIP_DEFLATED)
    return buffer.getvalue()


def verify_archive(name, data, files):
    buffer = io.BytesIO(data)
    if name == UNITY:
        with tarfile.open(fileobj=buffer, mode="r:gz") as archive:
            require(archive.getnames() == sorted(files), "Unity archive inventory")
            for entry in archive:
                require(entry.isfile() and entry.size == len(files[entry.name]), "Unity entry " + entry.name)
                require(archive.extractfile(entry).read() == files[entry.name], "Changed " + entry.name)
    else:
        with zipfile.ZipFile(buffer) as archive:
            require(archive.namelist() == sorted(files), "Godot archive inventory")
            for entry in archive.infolist():
                require(entry.file_size == len(files[entry.filename]) and
                        archive.read(entry) == files[entry.filename], "Changed " + entry.filename)


def prepare(root):
    files = read_kit(root)
    addon, project = godot(files)
    package = unity(files)
    check_contents(files, addon, project, package)
    return {GODOT: addon, EXAMPLE: project, UNITY: package}


def export(root, output, *, check=False):
    inventories = prepare(root)
    images = {}
    for name, files in inventories.items():
        raw = archive_bytes(name, files)
        verify_archive(name, raw, files)
        images[name] = raw
        print(name, len(files), "files", digest(raw))
    images["SHA256SUMS.txt"] = manifest(images)
    if check:
        require({p.name for p in output.iterdir()} == set(images), "Unexpected package set")
        for name, expected in images.items():
            path = output / name
            require(not path.is_symlink() and path.read_bytes() == expected, "Different artifact " + name)
    else:
        output.mkdir(parents=True, exist_ok=False)
        for name, raw in images.items():
            with (output / name).open("xb") as f:
                f.write(raw)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--kit", type=Path, required=True, help="Developer folder from next/build.py")
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--check", action="store_true", help="Rebuild in memory and compare to an existing output")
    options = cli.parse_args()
    export(options.kit, options.out, check=options.check)
