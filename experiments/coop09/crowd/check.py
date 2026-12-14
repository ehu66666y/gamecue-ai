"""Verify both manifest orderings against a separate, deterministic host oracle."""
import argparse
from collections import Counter
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import os
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def oracle():
    # Host schedule, independent of the SDK. Each queued slot has been replaced exactly once.
    digest = sha256(bytes([2]) * 65536)
    ends = Counter()
    last = {}
    bids = 0
    for round_id in range(6):
        mass = round_id < 2
        phase = round_id - 2
        for lane in range(1 if mass else 32):
            if mass:
                slot, version = 65528, round_id + 2
                candidates = list(range(1, 257))
                outcome = (1, 0)[round_id]
                bids += 256
            else:
                slot, version = lane * 2048, (2, 4, 6, 8)[phase]
                candidates = list(range(lane * 8 + 1, lane * 8 + 5))
                outcome = (lane + phase) % 8
                bids += 6  # two stale previews miss admission, two further bids are withdrawn
            if lane % 2:
                favored = {1: (2, 3, 4, 1), 3: (4, 1, 2, 3)}[lane % 4][phase]
                winner = candidates[favored - 1]
            else:
                winner = next((a for a in candidates if a > last.get(slot, 0)), candidates[0])
            last[slot] = winner
            ends[outcome] += 1
            digest.update(struct.pack("<10i", round_id, lane, slot, version, len(candidates), winner,
                                      outcome, outcome < 2, outcome == 0, version + (outcome == 5)))
    return dict(sha256=digest.hexdigest(), actors=256, changed=65536, looks=70 * 256 + 64, cancelled=64,
                expired=128, hints=128, replacements=32 + ends[6], late=bids, bids=bids,
                awards=sum(ends.values()), writes=ends[0] + ends[1], verified=ends[0], lost=ends[1],
                reopen_blocked=ends[0] + ends[1], stale_writes=0, duplicate_writes=0)


def run(command, work):
    env = dict(os.environ, DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_GENERATE_ASPNET_CERTIFICATE="false",
               DOTNET_CLI_HOME=str(work / "sdk"), NUGET_PACKAGES=str(work / "packages"))
    result = subprocess.run(command, cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            timeout=60)
    # Unity's Windows Mono can write a UTF-8 preamble on each of the two merged streams.
    output = result.stdout.decode("utf-8", "replace").lstrip("\ufeff")
    if result.returncode:
        raise RuntimeError(f"{command[0]} exited {result.returncode}\n{output[-2000:]}")
    return output.strip()


def managed(editor, work):
    # Reuse the project's exact Unity compiler and .NET Standard references. No editor process.
    sys.dont_write_bytecode = True
    spec = spec_from_file_location("coop_replay", HERE.parent / "replay.py")
    replay = module_from_spec(spec)
    spec.loader.exec_module(replay)
    compiler, mono = replay.unity_commands(editor)
    sdk = work / "LSM.GameAI.dll"
    coop = work / "LSM.GameAI.Cooperation.dll"
    exe = work / "Manifest.exe"
    run([*compiler, "-target:library", f"-out:{sdk}", *sorted(replay.SDK.rglob("*.cs"))], work)
    run([*compiler, "-target:library", f"-out:{coop}", f"-r:{sdk}",
         *(HERE.parent / file for file in replay.PORTABLE)], work)
    run([*compiler, "-target:exe", f"-out:{exe}", f"-r:{sdk}", f"-r:{coop}", *sorted(HERE.glob("*.cs"))], work)
    return run([mono, exe], work)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--editor", type=Path, help="Also compile and run with an installed Unity 2022.3 on Windows")
    args = parser.parse_args()
    cache = ROOT / ".artifacts" / "coop09-crowd"
    cache.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="check-", dir=cache) as directory:
        work = Path(directory).resolve()
        if work.parent != cache.resolve():
            raise RuntimeError("unexpected build directory")
        project = HERE / "Manifest.csproj"
        run(["dotnet", "restore", project, "--configfile", ROOT / "NuGet.Config", "--artifacts-path", work], work)
        run(["dotnet", "build", project, "--no-restore", "-c", "Release", "--disable-build-servers",
             "--artifacts-path", work], work)
        summaries = {"dotnet": run(["dotnet", work / "bin/Manifest/release/Manifest.dll"], work)}
        if args.editor:
            summaries["unity-mono"] = managed(args.editor, work)
        expected = "CROWD_OK " + " ".join(f"{key}={value}" for key, value in oracle().items())
        for engine, summary in summaries.items():
            if summary != expected:
                raise ValueError(f"{engine} diverged\nexpected {expected}\nobserved {summary[-1000:]}")
        print(expected + " checked=" + ",".join(summaries))


if __name__ == "__main__":
    main()
