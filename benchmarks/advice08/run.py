"""Run the independent synthetic pilot or capture masked inputs. Scoring is a separate sealed step."""

import argparse
from contextlib import contextmanager
import os
from pathlib import Path
import queue
import re
import secrets
import shutil
import socket
import subprocess
import tempfile
import threading
import time
from xml.etree import ElementTree

from audit import (BENCH, HERE, HOST, LANGS, MODELS, ROOT, SETTINGS, binaries, canonical, digest,
                   inputs, method_hash, read_bytes, require, sha, source_hashes, verify, verify_native)

BASE = ROOT / ".artifacts/advice08"
PILOT = HERE / "pilot"
FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def options():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--pilot", action="store_true", help="Capture the bundled pilot, seal it, then score")
    mode.add_argument("--capture", action="store_true", help="Capture without reading a reference file")
    mode.add_argument("--check", action="store_true", help="Audit a sealed run, optionally score with --cases")
    mode.add_argument("--method", action="store_true", help="Print the current method fingerprint only")
    parser.add_argument("--inputs", type=Path, help="Directory containing worlds.json and masked.json")
    parser.add_argument("--out", type=Path, help="New result directory for capture, existing one for check")
    parser.add_argument("--cases", type=Path, help="Scoring only. Supply after recording the raw SHA-256")
    parser.add_argument("--expect", help="Independent SHA-256 commitment from the capture step")
    parser.add_argument("--check-files", action="store_true", help="Also verify the three weights and 22 DLLs")
    parser.add_argument("--snapshot", type=Path, help="Check the original isolated sources and managed binaries")
    parser.add_argument("--assets", type=Path, default=ROOT / ".artifacts/unity-native-0.7.0/Assets")
    parser.add_argument("--zh", type=Path, help="Chinese BGE Q8_0. Defaults to the SDK intent.gguf")
    parser.add_argument("--en", type=Path, default=ROOT / ".artifacts/fit040/en-Q8_0.gguf")
    parser.add_argument("--qwen", type=Path, default=ROOT / ".artifacts/vendor/qwen2.5-0.5b-instruct-q4_k_m.gguf")
    args = parser.parse_args()
    if (args.cases or args.expect or args.check_files or args.snapshot) and not args.check:
        parser.error("--cases, --expect, --snapshot and --check-files require --check")
    if args.pilot and args.inputs:
        parser.error("--pilot uses the bundled pilot inputs only")
    if args.capture and not args.inputs:
        parser.error("--capture needs --inputs")
    if args.check and not args.out:
        parser.error("--check needs --out")
    return args


def native_files(args):
    dlls = (args.assets / "Plugins/x86_64").resolve(strict=True)
    paths = {"zh": args.zh or args.assets / "StreamingAssets/gamecue/intent.gguf",
             "en": args.en, "qwen": args.qwen}
    paths = {k: path.resolve(strict=True) for k, path in paths.items()}
    require({k: sha(file) for k, file in paths.items()} == MODELS, "model digest mismatch")
    manifest = [[p.name, p.stat().st_size, sha(p)] for p in sorted(dlls.glob("*.dll"), key=lambda p: p.name)]
    verify_native(manifest)
    return dlls, paths, manifest


def environment(work):
    # Fixed allowlist, no proxy, credentials, hooks or external model settings from the user environment.
    keep = {"PATH", "SYSTEMROOT", "WINDIR", "PROGRAMFILES", "PROGRAMFILES(X86)", "PROGRAMDATA", "LANG", "DOTNET_ROOT"}
    env = {key: val for key, val in os.environ.items() if key.upper() in keep}
    home = work / "home"
    home.mkdir(exist_ok=True)
    for key in ("HOME", "USERPROFILE", "TEMP", "TMP", "TMPDIR", "LOCALAPPDATA", "APPDATA",
                "XDG_DATA_HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME", "DOTNET_CLI_HOME", "NUGET_PACKAGES"):
        env[key] = str(home)
    env.update(DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1", DOTNET_NOLOGO="1")
    return env


def prepare(work, sources):
    for name in sources:
        dest = work / name
        dest.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(ROOT / name, dest)
    require(source_hashes(work) == sources, "source snapshot changed")
    package_sources = ElementTree.parse(work / "NuGet.Config").find("packageSources")
    require(package_sources is not None and [e.tag for e in package_sources] == ["clear"], "NuGet must be offline")

    def dotnet(*args):
        return subprocess.run(["dotnet", *args], cwd=work, env=environment(work), creationflags=FLAGS, check=True,
                              timeout=150, stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout.decode(errors="replace")

    sdk = dotnet("--version").strip()
    require(sdk.startswith("10."), "expected .NET 10 SDK")
    for project, folder in ((BENCH, "client"), (HOST, "host")):
        dotnet("restore", project, "--configfile", "NuGet.Config", "-p:EnableSourceControlManagerQueries=false")
        dotnet("publish", project, "--no-restore", "-c", "Release", "--no-self-contained", "-p:UseAppHost=false",
               "-p:EnableSourceControlManagerQueries=false", "-o", work / folder)
    return sdk, binaries(work)


@contextmanager
def broker(work, dlls, weights):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = str(reservation.getsockname()[1])
    token = secrets.token_hex(32)
    config = {"ENABLED": "1", "PROVIDER": "local", "TOKEN": token, "PORT": port, "MAX_CALLS": "10000",
              "BUDGET_MS": "10000", "PER_MINUTE": "60", "CONCURRENCY": "1", "THREADS": "2",
              "NATIVE_DIR": str(dlls), "GGUF": str(weights["qwen"]), "GGUF_SHA256": MODELS["qwen"]}
    env = environment(work)
    env.update({"GAMECUE_REVIEW_" + key: value for key, value in config.items()})
    start = time.perf_counter_ns()
    with subprocess.Popen(["dotnet", "LSM.GameAI.Review.dll"], cwd=work / "host", env=env, creationflags=FLAGS,
                          stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT) as child:
        # Always drain native diagnostics. Never copy them or sensitive strings into the report.
        startup = queue.Queue()
        leaked = threading.Event()

        def drain():
            startup.put(child.stdout.readline().strip())
            for line in child.stdout:
                if token.encode() in line:
                    leaked.set()

        thread = threading.Thread(target=drain, daemon=True)
        thread.start()
        try:
            expected = f"GameCue review | 127.0.0.1:{port} | Gguf | bearer required".encode()
            require(startup.get(timeout=45) == expected and child.poll() is None, "verified local broker unavailable")
            yield port, token, (time.perf_counter_ns() - start) // 1000
            require(child.poll() is None, "broker exited during capture")
        finally:
            if child.poll() is None:
                child.terminate()
                try:
                    child.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()
            thread.join(timeout=5)
            require(not thread.is_alive() and not leaked.is_set(), "broker output check failed")


def measure(work, batches, dlls, weights):
    runs = []
    with broker(work, dlls, weights) as (port, token, startup_us):
        for lang in LANGS:
            payload = batches[lang]
            count = len(read_bytes(payload)["rows"])
            (work / "client/batch.json").write_bytes(payload)
            env = dict(environment(work), ADVICE08_PORT=port, ADVICE08_TOKEN=token, ADVICE08_DLLS=str(dlls),
                       ADVICE08_WEIGHTS=str(weights[lang]))
            result = subprocess.run(["dotnet", "Advice08.dll"], cwd=work / "client", env=env,
                                    stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    timeout=120 + count * 13, creationflags=FLAGS)
            require(token.encode() not in result.stdout, "worker output check failed")
            if result.returncode:
                diagnostic = re.search(rb"Worker failed at row -?\d+ \([A-Za-z0-9_]+\)\.", result.stdout)
                raise RuntimeError(diagnostic[0].decode() if diagnostic else f"{lang} worker failed with status {result.returncode}")
            path = work / "client/measured.json"
            runs.append(read_bytes(path.read_bytes()))
            # Keep only masked inputs inside worker scratch, never the reference labels.
            path.rename(work / f"{lang}.json")
            print(f"{lang} worker complete, {count} rows.", flush=True)
    return startup_us, runs


def commitment(out, expected):
    payload = (out / "predictions.json").read_bytes()
    checksum = digest(payload)
    require((out / "SHA256SUMS.txt").read_bytes() == f"{checksum}  predictions.json\n".encode(),
            "prediction seal mismatch")
    require(expected is None or checksum == expected.lower(), "independent commitment mismatch")
    raw = read_bytes(payload)
    require(canonical(raw) + b"\n" == payload, "noncanonical prediction bytes")
    return raw, checksum


def main():
    args = options()
    sources = source_hashes(args.snapshot or ROOT)
    method = method_hash(sources)
    if args.method:
        print(method)
        return
    out = args.out
    if args.check:
        raw, checksum = commitment(out, args.expect)
        pilot = raw["mode"] == "pilot"
        if args.snapshot:
            require(method_hash(source_hashes()) == method, "snapshot method differs from the verifying program")
            require(raw["binaries"] == binaries(args.snapshot), "managed binary mismatch")
    else:
        pilot = args.pilot
    if not pilot:
        freeze = HERE / "method.sha256"
        require(freeze.is_file() and freeze.read_text(encoding="ascii").strip() == method, "method is not frozen")
    if pilot and args.inputs:
        require(args.inputs.resolve() == PILOT, "pilot uses only the bundled inputs")
    directory = PILOT if pilot else args.inputs
    require(directory is not None, "supply --inputs for a masked capture")
    worlds, rows, batches, hashes = inputs(directory)
    if args.check:
        if args.check_files:
            require(native_files(args)[2] == raw["native"], "native files mismatch")
    else:
        require(out is None or not out.exists(), "choose a new output directory")
        dlls, weights, manifest = native_files(args)
        BASE.mkdir(exist_ok=True, parents=True)
        work = Path(tempfile.mkdtemp(prefix="isolated-", dir=BASE))
        print("Isolated build:", work, flush=True)
        sdk, published = prepare(work, sources)
        startup, runs = measure(work, batches, dlls, weights)
        raw = {"schema": "advice08-v1", "mode": "pilot" if pilot else "capture", "inputs": hashes,
               "sources": sources, "method": method, "settings": SETTINGS, "models": MODELS, "native": manifest,
               "binaries": published, "sdk": sdk, "brokerStartUs": startup, "runs": runs}
        require(binaries(work) == published and source_hashes(work) == sources, "isolated build changed during run")
        verify(raw, worlds, rows, hashes, sources)
        if out is None:
            out = BASE / (raw["mode"] + "-" + secrets.token_hex(5))
        out.mkdir(parents=True, exist_ok=False)
        data = canonical(raw) + b"\n"
        (out / "predictions.json").write_bytes(data)
        (out / "SHA256SUMS.txt").write_bytes(f"{digest(data)}  predictions.json\n".encode())
        raw, checksum = commitment(out, digest(data))
    paired = verify(raw, worlds, rows, hashes, sources)
    print(f"Audited {len(rows)} rows. SHA-256 {checksum}\nResults: {out}", flush=True)
    # This is the first place the reference loader may run. A masked capture never reaches it.
    cases = PILOT / "cases.json" if args.pilot else args.cases
    if cases:
        from scoring import score
        score(raw, rows, worlds, paired, checksum, cases, out)


if __name__ == "__main__":
    main()
