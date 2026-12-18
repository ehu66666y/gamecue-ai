"""Test the actual kit against same-tick relays, expired observations and invalid peers."""
import argparse
from pathlib import Path
import runpy
import shutil
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
DESK = (
    "example", "relay_is_live", "relay_rejected", "sight_after_relay", "wrong_sequence",
    "foreign_user", "retracted_sight", "relay_after_retraction", "unregistered_sight",
    "wrong_direction", "wrong_tick", "foreign_sight", "sight_expiry", "forecast_expiry", "ring_reuse",
)
PEER = (
    "self", "same_actor", "wrong_world", "wrong_revision", "wrong_session",
    "withdrawal", "withdrawn_report", "valid_peer",
)


def run_suite(root, kit, host, tool):
    # Use the unchanged replay builder on an isolated test source tree. The original
    # 1,548-step replay, its inputs and its output files are never touched.
    source = root / "source"
    (source / "tests").mkdir(parents=True)
    shutil.copyfile(HERE / "Developer/forecast/check.py", source / "check.py")
    for folder in ("examples", "runtime"):
        shutil.copytree(kit.parent / "forecast" / folder, source / folder)
    if host == "godot":
        folder = Path("Godot/addons/gamecue_reader/coop/evidence")
        journal, attention = "clue_journal.gd", "attention.gd"
        test, entry = "sight_checks.gd", "replay.gd"
    else:
        folder = Path("CSharp/Runtime")
        journal, attention = "ClueJournal.cs", "Attention.cs"
        test, entry = "SightChecks.cs", "Replay.cs"
    shutil.copyfile(HERE / "visibility" / test, source / "tests" / entry)
    staging = root / "kit"
    (staging / folder).mkdir(parents=True)
    shutil.copyfile(kit / folder / journal, staging / folder / journal)
    shutil.copyfile(kit / folder / attention, staging / folder / attention)
    builder = runpy.run_path(str(source / "check.py"))
    project = root / "project"
    project.mkdir()
    command = builder["build_" + host](tool, staging, project)
    trace = project / "followup.txt"
    builder["run"]([*command, "current", trace], project, expect=True)
    actual = tuple(trace.read_text("utf8").splitlines())
    expected = DESK + PEER
    if actual != expected:
        raise ValueError(f"{host} incomplete or reordered checks: {actual!r}")
    print(f"{host} SIGHT_OK {len(actual)}")



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, required=True, help="built Developer directory")
    parser.add_argument("--engine", type=Path)
    parser.add_argument("--dotnet", type=Path)
    args = parser.parse_args()
    installed = shutil.which("dotnet")
    tool = args.dotnet or (Path(installed) if installed else None)
    if not (args.engine or tool):
        parser.error("provide an engine or install the .NET SDK")
    kit = args.kit.resolve(strict=True) / "DevKit"
    for host, executable in (("godot", args.engine), ("csharp", tool)):
        if executable:
            with TemporaryDirectory(prefix="gc-sight-") as tmp:
                run_suite(Path(tmp).resolve(), kit, host, executable.resolve(strict=True))


if __name__ == "__main__":
    main()
