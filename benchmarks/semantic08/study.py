"""Capture from public inputs, then separately audit and join the sealed predictions to a key."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from tempfile import TemporaryDirectory

from audit import audit, check, evaluate, inputs, load

ROOT = Path.cwd()
HERE = Path(__file__).resolve().parent
PUBLIC = ROOT / "benchmarks/panels08/R"
ARCHIVE = ROOT / "benchmarks/results/2026-12-14-advice08/predictions.json"
ART = ROOT / ".artifacts"
UNITY = ART / "unity-native-0.7.0/Assets"
SOURCE = ("Semantic.csproj", "NativeHost.cs", "Program.cs", "Retrieval.cs", "Checks.cs")
METHOD = SOURCE + ("study.py", "audit.py")
LANGS = ("zh", "en")
WEIGHTS = {
    "zh": "5A88D266870FBD27C6F329DF60DE80E2D4CF3BBD5E6F080BD5C1B2E5ABB12039",
    "en": "B6A17EA36A2961F946861C805C5E94E2726CA3EB943868D79EE3F9CB75EEF14A",
}
MANIFEST = "51A589FAE03DE7086CF35D48281C28B012CB2F729BC0974ECD3558D504C08100"


def sha(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest().upper()


def save(path, data, indent=None):
    with path.open("xb") as out:
        out.write(json.dumps(data, sort_keys=True, ensure_ascii=False, allow_nan=False,
                             separators=(",", ":"), indent=indent).encode("utf-8") + b"\n")


def input_hashes(panel, archive):
    result = {name: sha(panel / name) for name in ("worlds.json", "masked.json")}
    result["predictions.json" if archive else "routes.json"] = sha(archive or panel / "routes.json")
    return result


def method_hashes():
    return {name: sha(HERE / name) for name in METHOD}


def native_hash(native):
    libraries = sorted(native.glob("*.dll"), key=lambda p: p.name)
    check(len(libraries) == 22, "DLL count")
    lines = [f"{p.name} {p.stat().st_size} {sha(p)}" for p in libraries]
    return hashlib.sha256("\n".join(lines).encode()).hexdigest().upper()


def timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def build(work):
    env = dict(os.environ, DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_NOLOGO="1",
               DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="true", DOTNET_CLI_HOME=str(work / ".cli"),
               NUGET_PACKAGES=str(work / ".nuget"))
    # Use a throwaway project directory. Never write bin/obj under the benchmark sources.
    for name in SOURCE:
        shutil.copyfile(HERE / name, work / name)
    project = work / "Semantic.csproj"
    dll = work / "bin/Release/net10.0/Semantic.dll"
    config = work / "offline.config"
    config.write_text("<configuration><packageSources><clear/></packageSources></configuration>",
                      encoding="utf-8")

    def dotnet(*args):
        return subprocess.run(["dotnet", *args], check=True, env=env, timeout=180,
                              stdout=subprocess.PIPE, encoding="utf-8", errors="replace").stdout.strip()

    version = dotnet("--version")
    check(version.startswith("10."), ".NET 10 SDK required")
    dotnet("restore", project, "--configfile", config)
    dotnet("build", project, "--no-restore", "-c", "Release", "-p:UseSharedCompilation=false")
    print(dotnet(dll, "--test"))
    return dotnet, dll, version


def capture(options, panel, archive, work):
    hashes = method_hashes()
    sources = input_hashes(panel, archive)
    # Project the scope and its public descriptions before creating any model process.
    # No labels, groups, item IDs, previous scores or expected outcomes go to the worker.
    _, batches = inputs(panel, archive)
    native = options.native.resolve()
    models = {lang: getattr(options, lang).resolve() for lang in LANGS}
    check(native_hash(native) == MANIFEST and {k: sha(p) for k, p in models.items()} == WEIGHTS,
          "Unrecognized model or native package")
    dotnet, dll, version = build(work)
    run = dict(schema=1, inputs=sources, sources=hashes, native=MANIFEST, weights=WEIGHTS,
               started=timestamp(), passes=options.passes, threads=2, sdk=version, assembly=sha(dll),
               python=platform.python_version(), system=platform.platform(), cpu=os.getenv("PROCESSOR_IDENTIFIER"),
               runs=[])
    for lang in LANGS:
        batch = batches[lang]
        if not batch["trials"]:
            continue
        batch_file = work / f"{lang}.json"
        save(batch_file, batch)
        for mode in ("raw", "semantic"):
            out = work / f"{lang}-{mode}.json"
            dotnet(dll, mode, native, models[lang], batch_file, out, str(options.passes))
            run["runs"].append(load(out))
            print(lang, mode, len(batch["trials"]), "scoped queries verified")
    run["finished"] = timestamp()
    check(method_hashes() == hashes and input_hashes(panel, archive) == sources,
          "Source changed during inference")
    output = options.capture
    save(output / "raw.json", run)
    seal = sha(output / "raw.json")
    save(output / "seal.json", dict(rawSha256=seal, sealed=timestamp()))
    print("Raw SHA-256", seal)


def inspect(options, panel, archive, folder):
    path = folder / "raw.json"
    seal = load(folder / "seal.json")
    check(sha(path) == seal["rawSha256"], "Raw checksum")
    run = load(path)
    check(run["schema"] == 1 and run["sources"] == method_hashes(), "Method changed")
    check(run["inputs"] == input_hashes(panel, archive), "Inputs changed")
    check(run["native"] == MANIFEST and run["weights"] == WEIGHTS and run["threads"] == 2,
          "Model configuration")
    rows, batches = inputs(panel, archive)
    predictions, costs = audit(run, rows, batches, archive)
    print("Verified", len(rows), "rows and", len(predictions["raw"]), "policy outcomes")
    report = folder / "report.json"
    if options.score or options.check and report.exists():
        key = options.labels or panel / "cases.json"
        check(not options.transfer or options.labels, "Transfer scoring needs an explicit answer key")
        result = evaluate(load(key), rows, predictions)
        result.update(seal=seal, casesSha256=sha(key), time=costs)
        if options.score:
            save(report, result, indent=2)
        else:
            check(load(report) == result, "Report differs from the independent replay")
        for method, totals in result["all"].items():
            print(method, "exact", totals["exact"], "correct previews", totals["correct"],
                  "wrong previews", totals["wrong"], "missed", totals["missed"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--capture", type=Path, metavar="NEW_DIR")
    action.add_argument("--score", type=Path, metavar="DIR")
    action.add_argument("--check", type=Path, metavar="DIR")
    action.add_argument("--test", action="store_true")
    parser.add_argument("--transfer", type=Path, metavar="UNLABELLED_DIR")
    parser.add_argument("--labels", type=Path, metavar="CASES_JSON")
    parser.add_argument("--passes", type=int, default=5, choices=range(2, 21))
    parser.add_argument("--native", type=Path, default=UNITY / "Plugins/x86_64")
    parser.add_argument("--zh", type=Path, default=UNITY / "StreamingAssets/gamecue/intent.gguf")
    parser.add_argument("--en", type=Path, default=ART / "fit040/en-Q8_0.gguf")
    options = parser.parse_args()
    if (options.capture or options.test) and options.labels:
        parser.error("A capture or test cannot receive --labels.")
    panel, archive = (options.transfer, None) if options.transfer else (PUBLIC, ARCHIVE)
    if options.capture or options.test:
        if options.capture:
            options.capture.mkdir(parents=True, exist_ok=False)
        scratch = ART / "semantic08"
        scratch.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=scratch) as directory:
            if options.test:
                build(Path(directory))
                return
            capture(options, panel, archive, Path(directory))
    inspect(options, panel, archive, options.capture or options.score or options.check)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        print(exc.stdout, file=sys.stderr)
        raise
