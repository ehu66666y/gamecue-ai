"""Recheck the 0.9 cooperation simulations and saved observation studies, offline."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SCRATCH = ROOT / ".artifacts" / "coop09-recheck"
BOARD = "4f5b6db4d6f0209bcf41d68325039e30ec5a8cc2d8b5491cac229a8da9281bb9"
EDGES = "4821492369b3498540b601a23401809d20076bf2565ac098b91f84fe02c4a153"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def run(*command):
    p = subprocess.run(command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       encoding="utf-8", errors="replace", timeout=600)
    if p.returncode or "ERROR:" in p.stdout:
        raise RuntimeError(f"{Path(command[0]).name} exited {p.returncode}\n{p.stdout[-2400:]}")
    return p.stdout.lstrip("\ufeff").splitlines()


def script(name, *args):
    print("Checking", name, flush=True)
    # chart.py imports its sibling run.py. Keep the script directory on sys.path.
    return run(sys.executable, "-B", "-E", "-s", "-S", "-X", "utf8", HERE / name, *args)


def one(lines, prefix):
    found = [line for line in lines if line.startswith(prefix)]
    require(len(found) == 1, f"Expected one {prefix!r} line, got {len(found)}")
    return found[0]


def exact(lines, marker):
    require(one(lines, marker) == marker, f"Expected {marker}")


def checkpoint(*command):
    lines = run(*command)
    exact(lines, "CLUE_OK")
    require(one(lines, "CLUE_TRACE ") == "CLUE_TRACE 3322346320", "Journal trace changed")
    value = one(lines, "CLUE_SAVE ").removeprefix("CLUE_SAVE ")
    require(re.fullmatch("[0-9a-f]{408}", value), "Expected one 204-byte journal checkpoint")
    return value


def evidence(work, engine):
    print("Checking evidence/checks", flush=True)
    src = HERE / "evidence"
    project = src / "checks/Checks.csproj"
    build = work / "build"
    opts = ["--artifacts-path", build, "--disable-build-servers"]
    run("dotnet", "restore", project, "--configfile", ROOT / "NuGet.Config", *opts)
    run("dotnet", "build", project, "--no-restore", "-c", "Release", *opts)
    test = build / "bin/Checks/release_net10.0/Checks.dll"
    saved = checkpoint("dotnet", test)
    if not engine:
        print("CLUE_OK .NET (204 bytes, trace 3322346320)")
        return
    game = work / "game"
    (game / "evidence/checks").mkdir(parents=True)
    (game / "project.godot").write_bytes(b'config_version=5\n[application]\nconfig/name="Journal checks"\n')
    for file in ("clue_journal.gd", "checks/check.gd"):
        shutil.copyfile(src / file, game / "evidence" / file)
    peer = checkpoint(engine, "--headless", "--path", game, "--log-file", work / "journal.log",
                      "--script", "res://evidence/checks/check.gd", "--", saved)
    restored = checkpoint("dotnet", test, peer)
    require(saved == peer == restored, "Journal checkpoint bytes diverged")
    print("CLUE_CROSS_OK (204 bytes, trace 3322346320)")


def budgets(godot):
    for folder, marker in (("study", "STUDY_OK"), ("bursts", "BURSTS_OK")):
        lines = script(f"budget/{folder}/run.py", "--check")
        exact(lines, f"{marker} {HERE / 'budget' / folder / 'results'}")
    lines = script("budget/bursts/tests/test_audit.py")
    one(lines, "Ran 3 tests in ")
    exact(lines, "OK")
    lines = script("budget/bursts/chart.py", "--check")
    chart = HERE / "budget/bursts/comparison.svg"
    exact(lines, "BURST_CHART_OK " + sha256(chart.read_bytes()).hexdigest())
    print("STUDIES_OK two pinned replays, audit tests and chart")
    if godot:
        lines = script("budget/tests/verify.py", *godot)
        one(lines, "BUDGET_CS_OK operations=11963 ")
        exact(lines, "BUDGET_GD_OK operations=11963")
        lines = script("budget/bursts/run.py", "--test", *godot)
        exact(lines, "BURST_CS_OK")
        exact(lines, "BURST_GD_OK")
        print("BUDGET_OK .NET + Godot, 11963 operations and burst tests")


def archive(work, godot, unity):
    dest = work / "traces"
    lines = script("replay.py", *godot, *unity, "--out", dest)
    hosts = ["dotnet"] + (["godot"] if godot else []) + (["unity"] if unity else [])
    require({p.name for p in dest.iterdir()} == {h + ".csv" for h in hosts}, "Archive host set differs")
    hashes = {sha256((dest / (h + ".csv")).read_bytes()).hexdigest() for h in hosts}
    require(len(hashes) == 1, "Exported archive traces differ")
    digest = hashes.pop()
    for host in hosts:
        exact(lines, f"{host}: 192 schedules, 32 host attempts, 24 acknowledged, 8 unknown, {digest}")
    print("ARCHIVE_OK", ",".join(hosts), digest)


def visibility(godot):
    baseline = HERE / "visibility/summary.json"
    output = ROOT / ".artifacts/coop09-visibility/summary.json"
    prior = output.stat() if output.exists() else None
    lines = script("visibility/runner.py", *godot, "--controls")
    exact(lines, str(output))
    require(output.stat() != prior, "Missing fresh visibility report")
    expected = json.loads(baseline.read_bytes())
    actual = json.loads(output.read_bytes())
    require([r["observers"] for r in actual["runs"]] == [8, 64, 256], "Visibility population mismatch")
    for row in actual["runs"]:
        t = row["totals"]
        exact(lines, f"PASS {row['observers']} observers, {t['rays']} rays ({t['blocked']} blocked), "
                     f"{t['previews']} previews, {t['starts']} starts, {t['writes']} verified writes")
    exact(lines, "Detected control faults: mask, size, approval, stop, height")
    # The Godot build label and native line endings in two generated project
    # templates can vary across platforms. Compare every trace, count and source.
    for report in (expected, actual):
        require(report.pop("engine").startswith("4.8."), "Expected Godot 4.8")
        if os.linesep != "\r\n":  # The checked-in capture used Windows newlines for these templates.
            for template in ("loft.tscn", "project.godot"):
                report["input_sha256"].pop(template)
    require(actual.keys() == expected.keys(), "Visibility report schema differs")
    for key in expected:
        require(actual[key] == expected[key], f"Visibility field {key} differs from {baseline}")
    print("VISIBILITY_OK 8,64,256 observers, three trace digests and five fault controls")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, help="Godot 4.8 console executable")
    parser.add_argument("--editor", type=Path, help="Unity 2022.3 Unity.exe for Windows compiler and Mono")
    args = parser.parse_args()
    engine = args.engine.resolve(strict=True) if args.engine else None
    godot = ["--engine", engine] if engine else []
    unity = ["--editor", args.editor.resolve(strict=True)] if args.editor else []
    if not godot:
        print("SKIP --engine omitted: Godot claims and archive, cross-save, paired budgets, 3D visibility")
    if not unity:
        print("SKIP --editor omitted: Unity Mono crowd and archive")
    SCRATCH.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=SCRATCH) as temp:
        work = Path(temp)
        os.environ.update(DOTNET_CLI_HOME=temp, DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_NOLOGO="1",
                          DOTNET_GENERATE_ASPNET_CERTIFICATE="false", DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1",
                          MSBUILDDISABLENODEREUSE="1", UseSharedCompilation="false")
        budgets(godot)
        hosts = ".NET + Godot" if godot else ".NET only"
        lines = script("claims/checks/run.py", *godot)
        exact(lines, f"PASS 27465 host operations, 24 permutations, up to 256 actors; {hosts} {BOARD}")
        lines = script("claims/edge/run.py", *(godot or ["--dotnet-only"]))
        exact(lines, f"PASS 74 cases, 1328 operations, {hosts}, {EDGES}")
        print("CLAIMS_OK", hosts, "board and room traces")
        evidence(work, engine)
        crowd = one(script("crowd/check.py", *unity), "CROWD_OK sha256=")
        checked = "dotnet,unity-mono" if unity else "dotnet"
        require(crowd.endswith("stale_writes=0 duplicate_writes=0 checked=" + checked), "Crowd host mismatch")
        print(crowd)
        archive(work, godot, unity)
        if godot:
            visibility(godot)
    print(f"COOP09_OK dotnet=pass godot={'pass' if godot else 'skip'} unity-mono={'pass' if unity else 'skip'}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as error:
        sys.exit(f"COOP09_FAIL {error}")
