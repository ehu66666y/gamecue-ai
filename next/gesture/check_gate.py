"""Compare gesture choices and optionally exercise a verified Windows CPU worker."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
NEXT = HERE.parent
DEVELOPER = NEXT / "Developer"
sys.path[:0] = [str(NEXT), str(DEVELOPER), str(DEVELOPER / "tendency")]
import stage_story
import trials
import check as gate

MANIFEST = "1af40e8dd133bccdc8ac70c4604a5f67f63d109129d072499fa59939a0c8f8b7"
OUTPUTS = "6d2af5bc45158d7554d20c1a2585301fc00601dc5f3d6b6e9c3f948adb752799"


def require(ok, why):
    if not ok:
        raise ValueError(why)


def compile_cs(reader, kit, folder, source, editor):
    if editor:
        return reader.compile_mono(editor, folder, source)
    for name in ("NuGet.Config", "Probe.csproj"):
        shutil.copyfile(kit / "probes" / name, folder / name)
    reader.engine_run(["dotnet", "restore", "Probe.csproj", "--configfile", "NuGet.Config"], folder)
    reader.engine_run(["dotnet", "build", "Probe.csproj", "--no-restore", "-c", "Release"], folder)
    return ["dotnet", folder / "bin/Release/net10.0/Probe.dll"]


def managed(reader, kit, folder, editor, live):
    runtime = folder / "Runtime"
    runtime.mkdir()
    gate.copy_files(runtime, kit, DEVELOPER / "direction/runtime", False)
    test = runtime / "TendencyChecks.cs"
    if live:
        source = "HabitProbe.cs"
        test.unlink()
        shutil.copyfile(HERE / source, folder / source)
    else:
        source = test.name
        test.rename(folder / source)
    return compile_cs(reader, kit, folder, source, editor)


def mono(reader, kit, args):
    with TemporaryDirectory(dir=args.scratch) as tmp:
        folder = Path(tmp).resolve()
        command = managed(reader, kit, folder, args.editor, False)
        inputs, expected = zip(*gate.fixtures())
        (folder / "cases.tsv").write_bytes(("\n".join(inputs) + "\n").encode())
        reader.engine_run(command, folder, "TENDENCY_OK")
        rows = (folder / "out.txt").read_text("utf-8-sig").splitlines()
        require(tuple(rows) == expected, "unexpected Mono decisions")
        prompts = (folder / "prompts.txt").read_text("utf-8-sig").splitlines()
        return sha256("\n".join(rows).encode()).hexdigest(), prompts


def scene(reader, kit, args, host, worker, profile):
    with TemporaryDirectory(dir=args.scratch) as tmp:
        folder = Path(tmp).resolve()
        if host == "godot":
            gate.copy_files(folder, kit, DEVELOPER / "direction/runtime", True)
            (folder / "project.godot").write_text('config_version=5\n[application]\nconfig/name="HabitProbe"\n',
                                                 encoding="utf8")
            shutil.copyfile(HERE / "habit_probe.gd", folder / "habit_probe.gd")
            command = [args.engine.resolve(strict=True), "--headless", "--path", folder,
                       "--log-file", folder / "log.txt", "--script", "res://habit_probe.gd", "--"]
        else:
            command = managed(reader, kit, folder, args.editor if host == "unity" else None, True)
        reader.engine_run([*command, args.worker, worker, profile], folder, "HABIT_PROBE_OK")
        rows = (folder / "probe.tsv").read_text("utf-8-sig").splitlines()
        require(len(rows) == 8 and rows[0].startswith("load\t"), "number of trials")
        result = {"loadMs": int(rows[0].split("\t")[1]), "probes": []}
        for i, row in enumerate(rows[1:]):
            offered, reply, elapsed, peak = row.split("\t")
            require(offered == ("touch_cuff" if i == 3 else "raise_finger"), "unexpected candidate")
            require(reply in (("interrupted",) if i == 6 else ("none", offered)), "unexpected result")
            require(0 <= int(elapsed) < 5500 and 0 <= int(peak) <= 10000 and
                    (int(peak) > 0) == (reply == offered), "invalid timing or sample")
            result["probes"].append(dict(offered=offered, outcome=reply, readyMs=int(elapsed),
                                         peak1e4=int(peak)))
        print(host, profile, [p["outcome"] for p in result["probes"]], [p["readyMs"] for p in result["probes"]])
        return result


def main():
    command = argparse.ArgumentParser(description=__doc__)
    command.add_argument("--kit", required=True, type=Path, help="built Developer folder")
    command.add_argument("--scratch", type=Path, help="existing temporary work directory")
    command.add_argument("--engine", type=Path, help="Godot console executable")
    command.add_argument("--editor", type=Path, help="Unity editor path for its compiler and Mono")
    command.add_argument("--worker", type=Path, help="opt into the pinned Windows GameCueStory CPU runtime")
    command.add_argument("--out", type=Path, help="new JSON output file")
    args = command.parse_args()
    if args.out and args.out.exists():
        command.error("choose a new output file")
    if args.worker and sys.platform != "win32":
        command.error("the optional model probe needs Windows x64")
    for area in ("tendency", "direction/runtime"):
        for src in (DEVELOPER / area).rglob("*"):
            if not src.is_file() or src.suffix not in (".cs", ".gd", ".py"):
                continue
            require(src.read_bytes() == (args.kit / src.relative_to(DEVELOPER)).read_bytes(),
                    "tendency or direction file differs from the SDK")
    with trials.verified(args.kit / "DevKit") as (reader, _, kit):
        args.direction = DEVELOPER / "direction/runtime"
        args.kit = kit
        baseline = gate.test(args, False)
        hosts = ["dotnet"]
        require(baseline[0] == OUTPUTS, "unexpected fixture output")
        if args.engine:
            require(gate.test(args, True) == baseline, "Godot choice or prompt mismatch")
            hosts.append("godot")
        if args.editor:
            require(mono(reader, kit, args) == baseline, "Unity Mono choice or prompt mismatch")
            hosts.append("unity")
        report = dict(format="gamecue.gesture-probe.v1", kit=trials.field.KIT,
                      parity=hosts, cases=265, output=OUTPUTS, cloud=False, playMode=False,
                      simulatedReceipt=True, framesRendered=False)
        if args.worker:
            args.worker = stage_story.story._local(args.worker)
            approved = stage_story.story.verify_story(args.worker, expected_manifest_sha256=MANIFEST)
            worker = approved["workerSha256"]
            report.update(worker=worker, manifest=MANIFEST,
                          live={profile: {name: scene(reader, kit, args, name, worker, profile)
                                          for name in hosts} for profile in ("bare", "habit")})
        if args.out:
            with args.out.open("x", encoding="utf8", newline="\n") as f:
                json.dump(report, f, indent=2, sort_keys=True)
                f.write("\n")
        print("Gesture gate verified on", ", ".join(hosts))


if __name__ == "__main__":
    main()
