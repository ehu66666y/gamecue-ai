"""Compile and exercise the optional review adapter on verified SDK copies."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
RUNTIME = HERE.parent / "Developer/advice"
sys.path.insert(0, str(HERE.parent / "Developer"))
import trials


def local_test(work, command, args):
    """Use the repo's isolated review server and pinned CPU model. No cloud requests."""
    import importlib.util
    import subprocess
    source = HERE.parents[1] / "tests/review_bridge/run.py"
    spec = importlib.util.spec_from_file_location("isolated_gamecue_review", source)
    bridge = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bridge)
    if args.gguf.stat().st_size != 491400032:
        raise ValueError("expected the documented Qwen GGUF")
    with args.gguf.open("rb") as src:
        digest = sha256()
        while chunk := src.read(2**20):
            digest.update(chunk)
    if digest.hexdigest() != bridge.QWEN:
        raise ValueError("unexpected model SHA-256")
    server = work / "broker"
    server.mkdir()
    broker = bridge.prepare(server, None)
    with bridge.broker(server, broker, args, True) as (port, token):
        env = bridge.environment(server)
        env.update(GAMECUE_BRIDGE_PORT=port, GAMECUE_BRIDGE_TOKEN=token)
        proc = subprocess.run(command, cwd=work, env=env, creationflags=bridge.FLAGS,
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              timeout=105)
        log = bridge.verify_output(proc.stdout, token)
        lines = [line.split(" ", 1)[1] for line in log.splitlines() if line.startswith("REFERENCE_ADVICE_NATIVE ")]
        if proc.returncode or len(lines) != 7 or "ERROR:" in log or "FAIL:" in log:
            import re
            safe = re.findall(r"^ERROR: REFERENCE_ADVICE ([a-zA-Z0-9 ,-]{1,75})\r?$", log, re.M)
            frames = re.findall(r"\b(?:checks|review_client|reference_advice)\.gd:[0-9]+\b", log)
            raise RuntimeError(f"Local probe failed, exit {proc.returncode}, {len(lines)} rows, "
                               f"{safe!r}, {frames[:6]!r}, {log.count('ERROR:')} engine errors")
        result = [json.loads(line) for line in lines]
        for i, item in enumerate(result):
            if set(item) != {"suggested", "expected", "kind", "cancel", "latency_ms"}:
                raise ValueError("unexpected diagnostic fields")
            if item["kind"] not in ("preview", "clarify", "abstain", "cancelled", "unavailable",
                                    "limit", "timeout", "replay", "invalid", "disabled"):
                raise ValueError("unsupported local result")
            if (item["cancel"] is not (i == 6) or item["suggested"] not in (-1, 0, 1)
                    or item["expected"] not in ((0, 1) if i in (3, 4) else (-1,))
                    or not 0 <= item["latency_ms"] <= 20000):
                raise ValueError("malformed local timing or label")
        if not all(item["kind"] in ("preview", "clarify", "abstain") for item in result[3:6]):
            raise RuntimeError("Incomplete local review over engine transport")
        if result[-1]["suggested"] != -1 or result[-1]["kind"] != "cancelled":
            raise RuntimeError("In-flight cancellation failed")
    return result


def run_host(host, engine, editor, reader, kit, args):
    with TemporaryDirectory(prefix="gamecue-advice-") as temp:
        target = Path(temp)
        if host == "godot":
            shutil.copytree(kit / "Godot", target, dirs_exist_ok=True)
            shutil.copyfile(RUNTIME / "reference_advice.gd", target / "addons/gamecue_reader/reference_advice.gd")
            shutil.copyfile(HERE / "checks.gd", target / "checks.gd")
            (target / "project.godot").write_text(
                'config_version=5\n[application]\nconfig/name="GameCue Suggestions"\n', encoding="utf-8")
            command = [engine.resolve(strict=True), "--headless", "--path", target,
                       "--log-file", target / "run.log", "--script", "res://checks.gd"]
            marker = "REFERENCE_ADVICE_OK"
        else:
            shutil.copytree(kit / "CSharp/Runtime", target / "Runtime")
            shutil.copyfile(kit / "CSharp/Resources/GameCueLab.bytes", target / "speech.bin")
            shutil.copyfile(RUNTIME / "ReferenceAdvice.cs", target / "Runtime/ReferenceAdvice.cs")
            shutil.copyfile(HERE / "Checks.cs", target / "Checks.cs")
            if host == "unity":
                command = reader.compile_mono(editor, target, "Checks.cs")
            else:
                for file in ("NuGet.Config", "Probe.csproj"):
                    shutil.copyfile(kit / "probes" / file, target / file)
                reader.engine_run(["dotnet", "restore", "Probe.csproj", "--configfile", "NuGet.Config"], target)
                reader.engine_run(["dotnet", "build", "Probe.csproj", "--no-restore", "-c", "Release"], target)
                command = ["dotnet", target / "bin/Release/net10.0/Probe.dll"]
            marker = "REFERENCE_ADVICE_CS_OK"
        if args.local:
            result = local_test(target, [*command, *(["--"] if host == "godot" else []), "--local"], args)
            print(host, "local probe completed")
            return result
        reader.engine_run(command, target, marker)
        print(host, marker)
        return marker


def main():
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("--kit", type=Path, required=True, help="developer kit root containing DevKit")
    cmd.add_argument("--engine", type=Path, help="optional Godot 4.8 console executable")
    cmd.add_argument("--editor", type=Path, help="optional Unity 2022.3 editor path for its C# compiler and Mono")
    cmd.add_argument("--out", type=Path, help="optional JSON report, must be a new path")
    cmd.add_argument("--local", action="store_true", help="opt in to the Windows CPU GGUF smoke check")
    cmd.add_argument("--native-dir", type=Path, help="approved native x86_64 plugin directory")
    cmd.add_argument("--gguf", type=Path, help="pinned Qwen2.5 0.5B Instruct Q4_K_M file")
    args = cmd.parse_args()
    if args.local and (sys.platform != "win32" or not args.native_dir or not args.gguf):
        cmd.error("--local requires Windows and both --native-dir and --gguf")
    if args.out and args.out.exists():
        cmd.error("choose a new report path")
    hosts = ["dotnet"] + (["godot"] if args.engine else []) + (["unity"] if args.editor else [])
    with trials.verified(args.kit / "DevKit") as (reader, _, kit):
        for runtime in ("ReferenceAdvice.cs", "reference_advice.gd"):
            if (RUNTIME / runtime).read_bytes() != (args.kit / "advice" / runtime).read_bytes():
                raise ValueError("SDK advice files differ from the test sources")
        checks = {name: run_host(name, args.engine, args.editor, reader, kit, args) for name in hosts}
        if args.out:
            names = ("ReferenceAdvice.cs", "Checks.cs", "reference_advice.gd", "checks.gd", "check.py")
            files = {name: sha256(((RUNTIME if name in ("ReferenceAdvice.cs", "reference_advice.gd") else HERE) / name).read_bytes()).hexdigest() for name in names}
            result = dict(format="gamecue.advice.v1", sdk=trials.field.KIT, sources=files, hosts=checks,
                          localModel=args.local, cloud=False, playMode=False)
            with args.out.open("x", encoding="utf-8", newline="\n") as output:
                json.dump(result, output, sort_keys=True, indent=2)
                output.write("\n")


if __name__ == "__main__":
    main()
