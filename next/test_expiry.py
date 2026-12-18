"""Compile an isolated copy of the real port, with deterministic matcher faults."""
import argparse
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent


def inject(folder):
    markers = [
        ("CommandLanguage.cs", "                if (IsLiteralStop(text))"),
        ("SpeechReader.cs", "                var control = ControlTurn(text,first.Route);"),
        ("Decision.cs", "                var scopeRoute = ScopeIntent(text,parsed,offeredVerb);"),
        ("Decision.cs", '                if ((response.Route=="none" || response.Route=="clarify" || response.Route=="cancel" || response.Route=="preview") &&'),
    ]
    for i, (name, site) in enumerate(markers, 1):
        file = folder / "Runtime" / name
        src = file.read_text("utf8")
        if src.count(site) != 1:
            raise RuntimeError("matcher probe must be reviewed for " + name)
        src = src.replace(site, f"                global::ClockFault.Checkpoint({i});\n" + site)
        file.write_bytes(src.encode())


def exercise(kit, editor=None):
    sys.path.insert(0, str(HERE / "Developer"))
    import trials
    with trials.verified(kit) as (_, follow, root):
        with follow.runner(follow.load_files(root), dialogue=True) as probe:
            for mode in (["dotnet","unity"] if editor else ["dotnet"]):
                with TemporaryDirectory(prefix="gamecue-timeout-") as scratch:
                    tmp = Path(scratch)
                    shutil.copytree(root / "CSharp/Runtime", tmp / "Runtime")
                    shutil.copyfile(root / "CSharp/Resources/GameCueLab.bytes", tmp / "speech.bin")
                    fault, program = (HERE / "deadline" / "Probe.cs").read_text("utf8").split("public static class ExpiryProbe")
                    (tmp / "Runtime/ClockFault.cs").write_bytes(fault.encode())
                    usings = fault.split("// This class",1)[0]
                    (tmp / "Probe.cs").write_bytes((usings+"public static class ExpiryProbe"+program).encode())
                    inject(tmp)
                    if mode == "dotnet":
                        for file in ("NuGet.Config","Probe.csproj"):
                            shutil.copyfile(root / "probes" / file, tmp / file)
                        probe.engine_run(["dotnet","restore","Probe.csproj","--configfile","NuGet.Config"],tmp)
                        probe.engine_run(["dotnet","build","Probe.csproj","--no-restore","-c","Release"],tmp)
                        command = ["dotnet", tmp / "bin/Release/net10.0/Probe.dll"]
                    else:
                        command = probe.compile_mono(editor, tmp, "Probe.cs")
                    probe.engine_run(command, tmp, "DEADLINE_OK 128 hits=128")
                    print(mode, "128 deterministic matcher timeouts. 0 unwanted writes. Recovery applied once.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, required=True)
    parser.add_argument("--editor", type=Path)
    options = parser.parse_args()
    exercise(options.kit.resolve(strict=True), options.editor)
