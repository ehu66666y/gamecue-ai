"""Check the optional noun filter and real receipt lifecycle with developer-only examples."""
import argparse
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent))
import scope
from scope import capture


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, help="Godot console executable")
    parser.add_argument("--editor", type=Path, help="Unity.exe location for Roslyn and Mono only")
    args = parser.parse_args()
    hosts = ["dotnet"] + (["godot"] if args.engine else []) + (["unity"] if args.editor else [])
    scratch = capture.ROOT / ".artifacts/coop09-refchecks"
    scratch.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=scratch) as tmp, scope.variant(Path(tmp) / "reader"):
        jobs = capture.prepare(Path(tmp), args.engine, args.editor, capture.ART / "speech.bin",
                               b"{}", hosts, ["pair"])
        for (kind, _), (folder, command, _) in jobs.items():
            if kind == "godot":
                (folder / "main.gd").write_bytes((HERE / "glossary_checks.gd").read_bytes())
                command = [*command, "--log-file", folder / "checks.log"]
            else:
                (folder / "TransferReplay.cs").write_bytes((HERE / "GlossaryChecks.cs").read_bytes())
                if kind == "unity":
                    compiler, _ = capture.unity_commands(args.editor)
                    capture.run([*compiler, "-target:exe", "-r:LSM.GameAI.dll", "-r:Routing.dll",
                                 "-out:transfer.exe", "TransferReplay.cs"], folder)
                else:
                    capture.run(["dotnet", "build", "transfer.csproj", "-c", "Release", "--no-restore"], folder)
            # 33 vocabulary checks + 65 receipt checks and one positive effect per language.
            text = capture.run(command, folder, "GLOSSARY 163 2")
            capture.check("SCRIPT ERROR" not in text, "script failure")
            print(kind, "163 checks, 2 acknowledged writes")


if __name__ == "__main__":
    main()
