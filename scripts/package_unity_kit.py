"""Build or verify a local Unity Windows x64 kit. Use only in a fresh project.

The kit adds Assets and one embedded package. It leaves Unity's own
Packages/manifest.json and ProjectSettings intact. No download or editor needed.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import stat
import tarfile
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "com.lsm.gameai"
PACK = ROOT / "packages" / PACKAGE
DOCS = {"AUTHORS.md", "LICENSE", "NOTICE"}
COMMAND_GUIDES = ("COMMANDS.md", "COMMANDS.zh-CN.md")
CHECKSUMS = "SHA256SUMS.txt"
MODELS = {
    "intent": "bge-small-zh-v1.5-q8_0.gguf",
    "generate": "qwen2.5-0.5b-instruct-q4_k_m.gguf",
}
STREAM = "Assets/StreamingAssets/"
BUNDLE = STREAM + "gamecue/"
LICENSES = STREAM + "GameCue-Licenses/"
THIRD_PARTY = {name + "-LICENSE.txt" for name in ("llama.cpp", "ggml", "Qwen", "BGE")}
BACKENDS = "alderlake cannonlake cascadelake cooperlake haswell icelake ivybridge " \
           "piledriver sandybridge sapphirerapids skylakex sse42 x64 zen4"
DLLS = {"GameCueUnity", "ggml", "ggml-base", "libomp", "llama", "msvcp140",
        "vcruntime140", "vcruntime140_1", *("ggml-cpu-" + name for name in BACKENDS.split())}
ASSETS = ({"Assets/Plugins/x86_64/" + name + ".dll" for name in DLLS}
          | {LICENSES + name for name in DOCS | THIRD_PARTY | {"OpenMP.txt", "THIRD-PARTY.txt"}}
          | {BUNDLE + name for name in ("intent.gguf", "generate.gguf", "bundle.json")})

# A new release input must be deliberate, even if it has a normally allowed
# extension or somebody regenerated the native checksum file after adding it.
RUNTIME = ("Affordances CommandLanguage Control ControlChecks ControlPanel GameAIClient GameBundle GameCue GroundedTurns "
           "IntentMatcher InteractionSession LiveCommands Media MicroMotion Model MotionClips MotionPersonality "
           "ReviewCoordinator ReviewPlan ReviewProtocol ReviewTransport Perception PerceptionCone SceneReference AttributeEvidence "
           "NativeBundleRuntime Prompts RoleData RoleSignals SceneData SceneIntent ScopedTurns Search SideDialogue").split()
SOURCE = {"README.md", "LICENSE.md", "NOTICE.md", "package.json",
          "Runtime/LSM.GameAI.asmdef", *("Runtime/" + name + ".cs" for name in RUNTIME),
          "Components/GameCueCompanion.cs", "Components/GameCuePlayground.cs",
          "Components/GameCueSensor.cs", "Components/GameCuePerceptionPlayground.cs",
          "Components/RainShelterStage.cs", "Components/RainShelterSession.cs", "Editor/GameCuePerceptionMenu.cs",
          "Components/Dialogue.json", "Components/LSM.GameAI.Unity.asmdef",
          "Editor/GameCueStudio.cs", "Editor/LSM.GameAI.Editor.asmdef",
          "Samples~/LLMUnity/LLMUnityModel.cs", "Samples~/Harbor/harbor.json",
          *("Samples~/Harbor/" + name + ".cs" for name in
            ("GuideMotor", "HarborExample", "HarborMotion", "SceneAffordance"))}
EDGE = {name + ".json" for name in ("checks checks.en clips control control.en gameplay "
                                   "gameplay.en image motion personality search search.en video").split()}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def plain(path, *, folder=False):
    """Reject links, including Windows directory junctions, before following paths."""
    for part in (*reversed(path.parents), path):
        info = part.lstat()
        require(not stat.S_ISLNK(info.st_mode) and
                not getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT,
                f"Linked release path: {part}")
    require(stat.S_ISDIR(info.st_mode) if folder else stat.S_ISREG(info.st_mode) and info.st_nlink == 1,
            f"Expected ordinary {'directory' if folder else 'file'}: {path}")
    return path


def inventory(base, required, optional=()):
    """Walk only declared directories. No untrusted name is used for output."""
    allowed = required | set(optional)
    folders = {parent.as_posix() for name in allowed for parent in Path(name).parents}
    pending, result = [base], {}
    while pending:
        for item in plain(pending.pop(), folder=True).iterdir():
            name = item.relative_to(base).as_posix()
            if name in folders:
                pending.append(item)
            else:
                require(name in allowed, "Unexpected file: " + name)
                result[name] = plain(item)
    require(required <= result.keys(), f"Missing files: {sorted(required - result.keys())}")
    return result


def source_files():
    metas = {name + ".meta" for name in SOURCE | {"Runtime", "Components", "Editor"}}
    required = {name for name in metas if not name.startswith("Samples~/")}
    required.update({"Samples~/Harbor/HarborMotion.cs.meta", "Samples~/Harbor/SceneAffordance.cs.meta"})
    files = inventory(PACK, SOURCE | required, metas - required)
    for guide in COMMAND_GUIDES:
        files["Documentation~/" + guide] = plain(ROOT / "docs" / guide)
    data = ROOT / "godot/data"
    for name, path in inventory(data / "edge", EDGE).items():
        files["Samples~/Harbor/Edge/" + name] = path
    files["Samples~/Harbor/side_dialogue.json"] = plain(data / "side_dialogue.json")
    return files


def package_files(tgz):
    expected = {"package/" + key: path for key, path in source_files().items()}
    files = {}
    # Never extract members to disk. Require exact names, contents and cardinality.
    with tarfile.open(plain(tgz), "r:gz") as archive:
        for member in archive:
            source = expected.pop(member.name, None)
            require(source is not None and member.type == tarfile.REGTYPE and
                    member.size == source.stat().st_size and not member.pax_headers,
                    "Unexpected, duplicate or stale package member: " + member.name)
            with archive.extractfile(member) as stream:
                contents = stream.read()
            require(contents == source.read_bytes(), "Stale package member: " + member.name)
            files["Packages/" + PACKAGE + "/" + member.name[len("package/"):]] = contents
    require(not expected, f"Incomplete Unity package: {sorted(expected)}")
    files["START-HERE.md"] = files["Packages/" + PACKAGE + "/README.md"]
    for name in DOCS:
        files[name] = plain(ROOT / name).read_bytes()
    return files


def digest(stream):
    return hashlib.file_digest(stream, "sha256").hexdigest()


def hashes(files):
    result = {}
    for name, source in files.items():
        if isinstance(source, bytes):
            result[name] = hashlib.sha256(source).hexdigest()
        else:
            with source.open("rb") as stream:
                result[name] = digest(stream)
    return result


def sums(values):
    return "".join(f"{values[key]}  {key}\n" for key in sorted(values)).encode("ascii")


def unique_fields(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "Duplicate field in bundle.json")
    return result


def native_files(base, pins):
    files = {"Assets/" + key: value for key, value in
             inventory(base / "Assets", {key[len("Assets/"):] for key in ASSETS}).items()}
    values = hashes(files)
    report = plain(base / "reports" / CHECKSUMS).read_text("ascii").splitlines()
    # Native builds use host-specific path sorting. Compare the whole multiset.
    require(sorted(report) == sorted(sums(values).decode("ascii").splitlines()),
            "Native SHA256SUMS.txt does not exactly cover Assets")
    manifest = json.loads(files[BUNDLE + "bundle.json"].read_text("utf-8"), object_pairs_hook=unique_fields)
    require(isinstance(manifest, dict), "Invalid bundle.json")
    threads = manifest.get("threads")
    require(type(threads) is int and 1 <= threads <= 8, "Invalid CPU thread budget")
    expected = dict(version=1, runtime="llama.cpp", storage="sidecar", threads=threads)
    for key, pin in MODELS.items():
        name = key + ".gguf"
        path = BUNDLE + name
        require(values[path] == pins[pin]["sha256"], "Unrecognized model: " + key)
        expected[key] = dict(file=name, bytes=files[path].stat().st_size, sha256=values[path])
    # Comparing JSON representations also distinguishes booleans from integer 1.
    require(json.dumps(manifest, sort_keys=True) == json.dumps(expected, sort_keys=True),
            "bundle.json does not describe the packaged models")
    for name in DOCS:
        require(files[LICENSES + name].read_bytes() == plain(ROOT / name).read_bytes(),
                "Outdated native notice: " + name)
    for name in THIRD_PARTY:
        require(values[LICENSES + name] == pins["licenses/" + name]["sha256"],
                "Unrecognized license: " + name)
    return files, values


def entry(name):
    info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
    info.create_system = 3
    info.external_attr = (stat.S_IFREG | 0o644) << 16
    # Already quantized weights dominate the package. Stream them without recompression.
    info.compress_type = zipfile.ZIP_STORED if name.endswith(".gguf") else zipfile.ZIP_DEFLATED
    return info


def write_zip(path, files):
    with zipfile.ZipFile(path, "x") as archive:
        for name in sorted(files):
            source = files[name]
            with archive.open(entry(name), "w") as target:
                if isinstance(source, bytes):
                    target.write(source)
                else:
                    with plain(source).open("rb") as stream:
                        shutil.copyfileobj(stream, target, 1024 * 1024)


def verify(path, values):
    outer = sums(hashes({path.name: plain(path)}))
    require(plain(path.parent / CHECKSUMS).read_bytes() == outer, "External ZIP checksum mismatch")
    with zipfile.ZipFile(path) as archive:
        require(not archive.comment and archive.namelist() == sorted(values), "Unexpected ZIP inventory")
        for info in archive.infolist():
            name = info.filename
            canonical = entry(name)
            require(info.orig_filename == name and not info.extra and not info.comment and
                    info.external_attr == canonical.external_attr and info.create_system == 3 and
                    info.compress_type == canonical.compress_type and info.date_time == canonical.date_time,
                    "Unexpected ZIP metadata: " + name)
            with archive.open(info) as stream:
                require(digest(stream) == values[name], "ZIP content mismatch: " + name)
    return outer.decode("ascii").split()[0]


def build(tgz, native, output, *, check=False):
    files = package_files(tgz)
    pins = json.loads(plain(ROOT / "native/sources.json").read_text("utf-8"))
    assets, values = native_files(native, pins)
    values.update(hashes(files))
    files.update(assets)
    files[CHECKSUMS] = sums(values)
    values.update(hashes({CHECKSUMS: files[CHECKSUMS]}))
    if check:
        return verify(output, values)
    plain(output.parent.parent, folder=True)
    output.parent.mkdir(exist_ok=True)
    plain(output.parent, folder=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / output.name
        write_zip(stage, files)
        (stage.parent / CHECKSUMS).write_bytes(sums(hashes({stage.name: stage})))
        seal = verify(stage, values)
        for target in (output, output.parent / CHECKSUMS):
            if target.exists() or target.is_symlink():
                plain(target)
        stage.replace(output)
        (stage.parent / CHECKSUMS).replace(output.parent / CHECKSUMS)
        return seal


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify the existing kit against all local inputs")
    parser.add_argument("--native", type=Path, help="Override the matching unity_native.py output directory")
    args = parser.parse_args()
    package = json.loads(plain(PACK / "package.json").read_text("utf-8"))
    version = package["version"]
    require(package["name"] == PACKAGE and re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version),
            "Invalid Unity package identity")
    release = ROOT / "dist" / version
    output = release / "Unity" / f"GameCueAI-Unity-Windows-x64-{version}.zip"
    native = args.native or ROOT / ".artifacts" / f"unity-native-{version}"
    seal = build(release / f"{PACKAGE}-{version}.tgz", native, output, check=args.check)
    print("Verified" if args.check else "Built and verified", output, output.stat().st_size, "bytes")
    print("SHA-256", seal)


if __name__ == "__main__":
    main()
