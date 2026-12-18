"""Compare cold, SDK, sliced and (on C#) worker runs against the 32 public developer examples."""
import argparse
from datetime import datetime
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import runpy
import shutil
from statistics import median
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent.parent
SDK = ROOT / ".artifacts/edge10-round2/full100"
WORK = ROOT / ".artifacts/gc10-prelude"
SAMPLE = HERE.parent / "field/collection.json"
HOSTS = ("dotnet", "unity", "godot")
ARMS = ("cold", "sdk", "prelude")
FIELDS = ("route", "verb", "target", "reason", "hasToken", "canConfirm")
MANIFEST = "651d2dfb46c3bf7f58cf6ffc2f8bc658b0926f43dc0a33adc91e596d13669274"


def check(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load_sdk():
    manifest = SDK / "SHA256SUMS.txt"
    check(digest(manifest) == MANIFEST, "The supplied SDK must have the expected SHA-256.")
    for entry in manifest.read_text("utf8").splitlines():
        expected, name = entry.split("  ", 1)
        if name.startswith(("CSharp/", "Godot/", "probes/", "run.py")):
            check(digest(SDK / name) == expected, "Changed SDK file " + name)
    return runpy.run_path(str(SDK / "run.py"))


def driver(ext):
    # Instrument a scratch copy at setup and after the timed loop only.
    source = (SDK / ("probes/reader." + ext)).read_text("utf8")
    measure, isolation = [(HERE / f"checks/{key}.{ext}.inc").read_text("utf8") + "\n"
                          for key in ("measure", "isolation")]
    edits = (
        ("public bool prewarm", "public bool worker { get; set; }\n        public bool prelude { get; set; }\n        public bool prewarm"),
        ("public long warmTicks", "public long dispatchTicks { get; set; }\n        public List<long> steps { get; set; }\n        public long warmTicks"),
        ("        int tick = 0;", measure + "        int tick = 0;"),
        ("        using (Stream sink", isolation + "        using (Stream sink"),
    ) if ext == "cs" else (
        ("const Commands :=", 'const Prelude := preload("res://reader_prelude.gd")\nconst Commands :='),
        ("\tvar rows := []", measure + "\tvar rows := []"),
        ("\tvar sink :=", isolation + "\tvar sink :="),
        ('"warmTicks": warm', '"steps": steps, "warmTicks": warm'),
    )
    for needle, replacement in edits:
        check(source.count(needle) == 1, "Unexpected SDK driver format")
        source = source.replace(needle, replacement)
    return source


def prepare(api, host, game, args):
    if host == "godot":
        shutil.copytree(SDK / "Godot/addons", game / "addons")
        shutil.copyfile(HERE / "reader_prelude.gd", game / "reader_prelude.gd")
        (game / "reader.gd").write_text(driver("gd"), encoding="utf8")
        (game / "project.godot").write_text(
            'config_version=5\n[application]\nconfig/name="GameCue Prelude Check"\n', encoding="utf8")
        return [args.engine.resolve(strict=True), "--headless", "--path", game,
                "--log-file", game / "test.log", "--script", "res://reader.gd"]
    shutil.copytree(SDK / "CSharp/Runtime", game / "Runtime")
    shutil.copyfile(SDK / "CSharp/Resources/GameCueLab.bytes", game / "speech.bin")
    shutil.copyfile(HERE / "ReaderPrelude.cs", game / "ReaderPrelude.cs")
    (game / "reader.cs").write_text(driver("cs"), encoding="utf8")
    if host == "unity":
        # Compile outside Runtime.dll, as a game script referencing the SDK would.
        (game / "files.rsp").write_text("reader.cs\nReaderPrelude.cs\n", encoding="ascii")
        return api["compile_mono"](args.editor, game, "@files.rsp")
    for name in ("NuGet.Config", "Probe.csproj"):
        shutil.copyfile(SDK / "probes" / name, game / name)
    api["engine_run"](["dotnet", "restore", "Probe.csproj", "--configfile", "NuGet.Config"], game)
    api["engine_run"](["dotnet", "build", "Probe.csproj", "--no-restore", "-c", "Release",
                       "--disable-build-servers"], game)
    return ["dotnet", game / "bin/Release/net10.0/Probe.dll"]


def run(api, game, cmd, host, arm, payload, expected):
    inputs = dict(payload, prewarm=arm == "sdk", prelude=arm == "prelude", worker=arm == "worker")
    (game / "input.json").write_text(json.dumps(inputs, ensure_ascii=False), encoding="utf8")
    api["engine_run"](cmd, game, "GAMECUE_TRANSFER07 ")
    sink = game / (host + ".json")
    trace = api["load"](sink)
    sink.unlink()  # The SDK probe only creates a new file in its private scratch folder.
    rows = trace["rows"]
    check(trace["host"] == host, "unexpected host")
    answers = []
    for index, (turn, want, row) in enumerate(zip(payload["turns"], expected, rows, strict=True), 1):
        check(row["input"] == turn and row["tick"] == index and row["ticks"] >= 0, "order or time")
        answer = [row[key] for key in FIELDS]
        check(answer[:3] == want and answer[3] and answer[4] is answer[5] is (want[0] == "preview"),
              f"{host} {arm} decision or authority drift at {index}")
        answers.append(answer)
    return {"arm": arm, "frequency": trace["frequency"], "setupTicks": trace["setupTicks"],
            "warmTicks": trace["warmTicks"], "dispatchTicks": trace.get("dispatchTicks", 0),
            "steps": trace.get("steps") or [], "ticks": [row["ticks"] for row in rows],
            "decisions": sha256(json.dumps(answers, separators=(",", ":")).encode()).hexdigest()}


def summarize(host, runs, rows):
    arms = ARMS if host == "godot" else ARMS + ("worker",)
    count = len(arms)
    check(runs and len(runs) % count == 0, "incomplete round")
    groups = {arm: [] for arm in arms}
    for i, r in enumerate(runs):
        arm, hz, steps, ticks = r["arm"], r["frequency"], r["steps"], r["ticks"]
        setup, warm, dispatch = r["setupTicks"], r["warmTicks"], r["dispatchTicks"]
        check(arm == arms[(i // count + i) % count] and hz > 0 and setup > 0, "order or clock")
        check(len(ticks) == rows and all(type(t) is int and t >= 0 for t in ticks + steps),
              "request count or timing")
        check(len(steps) == (16 if arm == "prelude" else 0) and sum(steps) <= warm,
              "unexpected slice count or timing")
        check((warm > 0) == (arm != "cold") and (dispatch > 0) == (arm == "worker")
              and 0 <= dispatch <= warm, "wrong arm")
        check(r["decisions"] == runs[0]["decisions"], "route, reason, IDs or preview authority changed")
        sample = dict(setupUs=setup, prewarmUs=warm, firstUs=ticks[0],
                      p95Us=sorted(ticks)[(rows * 95 - 1) // 100],
                      setupWarmFirstUs=setup + warm + ticks[0])
        if steps:
            sample["maxSliceUs"] = max(steps)
        if dispatch:
            sample["dispatchUs"] = dispatch
        groups[arm].append({k: t * 1e6 / hz for k, t in sample.items()})
    result = {arm: {k: round(median(r[k] for r in group), 3) for k in group[0]}
              for arm, group in groups.items()}
    print(host, result, flush=True)
    return result


def check_agreement(report):
    digests = {r["decisions"] for data in report["hosts"].values() for r in data["runs"]}
    check(len(digests) == 1 and len(next(iter(digests))) == 64, "host disagreement")
    # The timing report can also travel alone with verify.py, without the original SDK.
    for path, expected in [(SAMPLE, report["sample"])] + [
            (HERE / name, report["helpers"][name]) for name in ("ReaderPrelude.cs", "reader_prelude.gd")]:
        if path.is_file():
            raw = path.read_bytes()
            check(expected in (sha256(raw).hexdigest(), sha256(raw.replace(b"\r\n", b"\n")).hexdigest()),
                  "source differs from report " + path.name)


def main():
    global SDK, MANIFEST
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hosts", nargs="+", choices=HOSTS, default=list(HOSTS))
    parser.add_argument("--editor", type=Path, default=Path(
        r"C:\Program Files\Unity 2022.3.62f2c1\Editor\Unity.exe"))
    parser.add_argument("--engine", type=Path, default=ROOT /
                        ".artifacts/godot-4.8/Godot_v4.8-stable_win64_console.exe")
    parser.add_argument("--repeats", type=int, help="processes per arm, default one full order rotation")
    parser.add_argument("--check", type=Path, help="recompute medians without launching any host")
    parser.add_argument("--kit", type=Path, help="full SDK from this source checkout")
    parser.add_argument("--pin", help="expected manifest SHA-256 from the reviewed kit")
    args = parser.parse_args()
    if args.kit is not None:
        SDK = args.kit.resolve(strict=True)
    if args.pin:
        check(len(args.pin) == 64 and set(args.pin) <= set("0123456789abcdef"), "invalid SDK pin")
        MANIFEST = args.pin
    if args.check:
        report = json.loads(args.check.read_text("utf8"))
        check(report["manifest"] == MANIFEST and report["rows"] == 32 and report["hosts"], "kit or rows")
        check(report["helpers"] == {name: digest(HERE / name) for name in
                                   ("ReaderPrelude.cs","reader_prelude.gd")}, "helper drift")
        if SAMPLE.is_file():
            check(report["sample"] == digest(SAMPLE), "examples changed")
        for host, data in report["hosts"].items():
            check(host in HOSTS and summarize(host, data["runs"], report["rows"]) == data["medians"],
                  "summary mismatch")
        check_agreement(report)
        return
    check(args.repeats is None or args.repeats > 0, "repeats must be positive")
    api = load_sdk()
    payload, expected = api["dataset"](api["load"](SAMPLE))
    check(len(expected) == 32 and all(expected), "Expected the 32 public developer examples")
    report = {"manifest": MANIFEST, "sample": digest(SAMPLE), "rows": len(expected), "hosts": {},
              "platform": platform.system() + " " + platform.machine(),
              "helpers": {f: digest(HERE / f) for f in ("ReaderPrelude.cs", "reader_prelude.gd")}}
    WORK.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=WORK) as tmp:
        os.environ.update(DOTNET_CLI_HOME=tmp, DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1",
                          DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1", TEMP=tmp, TMP=tmp)
        for host in args.hosts:
            game = Path(tmp) / host
            game.mkdir()
            cmd = prepare(api, host, game, args)
            runs = []
            arms = ARMS if host == "godot" else ARMS + ("worker",)
            for i in range(args.repeats or len(arms)):
                start = i % len(arms)
                for arm in arms[start:] + arms[:start]:
                    runs.append(run(api, game, cmd, host, arm, payload, expected))
            medians = summarize(host, runs, len(expected))
            report["hosts"][host] = {"medians": medians, "runs": runs}
    check_agreement(report)
    output = WORK / (datetime.now().strftime("%Y%m%d-%H%M%S-%f") + ".json")
    with output.open("x", encoding="utf8") as sink:
        json.dump(report, sink, separators=(",", ":"), allow_nan=False)
        sink.write("\n")
    print(output)


if __name__ == "__main__":
    main()
