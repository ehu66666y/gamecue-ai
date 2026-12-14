"""Compare three policies on the same dirty cells. Python 3.11+, .NET 10, Godot 4.8."""
import argparse
import csv
from datetime import datetime, timezone
import importlib.util
import io
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import wire

# Share the scene, accounting, percentile and hash definitions with the first study.
# The two policies, capture process and deadline oracle below are separate.
spec = importlib.util.spec_from_file_location("observation_study", wire.SCENE / "run.py")
study = importlib.util.module_from_spec(spec)
spec.loader.exec_module(study)
require, encode, sha = study.require, study.encode, study.sha
SCRATCH, ROOT, PORTS = study.SCRATCH, study.ROOT, study.PORTS
RESULT = HERE / "results"
FIELDS = study.FIELDS + ["required", "planned", "overloaded", "plan_time"]
HEADER = ("\t".join(FIELDS) + "\n").encode()
ARMS = ("dirty", "cap8", "adaptive")


def sources():
    files = [HERE / p for p in ("PROTOCOL.md", "run.py", "wire.py", "BurstBudget.cs", "burst_budget.gd")]
    files += [wire.SCENE / p for p in ("run.py", "Probe.cs", "probe.gd", "PROTOCOL.md")]
    files += [*study.DOTNET[2:], *study.GODOT[2:]]
    return {**{p.relative_to(ROOT).as_posix(): sha(p.read_bytes().replace(b"\r\n", b"\n")) for p in files},
            "generated/Probe.cs": sha(wire.csharp().encode()), "generated/probe.gd": sha(wire.gdscript().encode())}


def execute(engine, tests, smoke):
    engine = engine.resolve(strict=True)
    if engine.is_dir() and engine.suffix == ".app":
        engine = engine / "Contents/MacOS/Godot"
    ticks, warm = (8, 1) if smoke else (128, 16)
    with tempfile.TemporaryDirectory(dir=SCRATCH, prefix="burst-build-") as work:
        base = Path(work)
        net, gd = base / "net", base / "gd"
        net.mkdir()
        gd.mkdir()
        if platform.system() == "Windows":
            binaries = [engine]
            if engine.name.endswith("_console.exe"):
                binaries.append(engine.with_name(engine.name.replace("_console.exe", ".exe")))
            for binary in binaries:
                shutil.copyfile(binary, base / binary.name)
            engine = base / engine.name
            (base / "_sc_").touch()
        library = base / "library" if tests else net
        library.mkdir(exist_ok=True)
        shutil.copyfile(HERE / "BurstBudget.cs", library / "BurstBudget.cs")
        shutil.copyfile(HERE / "burst_budget.gd", gd / "burst_budget.gd")
        if tests:
            shutil.copyfile(HERE / "tests/Checks.cs", net / "Checks.cs")
            shutil.copyfile(HERE / "tests/checks.gd", gd / "probe.gd")
        else:
            stamps = sources()
            for p in study.DOTNET[2:]:
                shutil.copyfile(p, net / p.name)
            (gd / "addons/gamecue_ai").mkdir(parents=True)
            for p in study.GODOT[2:]:
                shutil.copyfile(p, gd / "addons/gamecue_ai" / p.name)
            (net / "Probe.cs").write_bytes(wire.csharp().encode())
            (gd / "probe.gd").write_bytes(wire.gdscript().encode())
        (gd / "project.godot").write_text('config_version=5\n[application]\nconfig/name="BurstStudy"\n')
        project = net / "Burst.csproj"
        props = """<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <OutputType>Exe</OutputType>
    <LangVersion>8.0</LangVersion>
    <ImplicitUsings>disable</ImplicitUsings>
    <Nullable>disable</Nullable>
  </PropertyGroup>
</Project>"""
        if tests:
            (library / "Library.csproj").write_text(
                props.replace("net10.0", "netstandard2.1").replace("Exe", "Library"), encoding="utf-8")
            props = props.replace("</Project>", '  <ItemGroup><ProjectReference Include="../library/Library.csproj" />'
                                  '</ItemGroup>\n</Project>')
        project.write_text(props, encoding="utf-8")
        env = dict(os.environ, DOTNET_CLI_HOME=work, DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_TieredCompilation="0",
                   DOTNET_GENERATE_ASPNET_CERTIFICATE="false", DOTNET_NOLOGO="1",
                   DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1", NUGET_PACKAGES=str(base / "packages"),
                   XDG_CONFIG_HOME=work, XDG_DATA_HOME=work, XDG_CACHE_HOME=work)

        def run(*cmd):
            proc = subprocess.run(cmd, cwd=base, env=env, timeout=180, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
            require(proc.returncode == 0 and "ERROR:" not in proc.stdout, proc.stdout[-2400:])
            return proc.stdout.strip()

        sdk = run("dotnet", "--version").splitlines()[-1]
        require(sdk.startswith("10."), "Use the .NET 10 SDK")
        run("dotnet", "restore", project, "--configfile", ROOT / "NuGet.Config", "--disable-build-servers")
        run("dotnet", "build", project, "-c", "Release", "--no-restore", "--disable-build-servers",
            "-p:UseSharedCompilation=false")
        commands = {"dotnet": ["dotnet", net / "bin/Release/net10.0/Burst.dll"],
                    "godot": [engine, "--headless", "--path", gd, "--log-file", base / "probe.log",
                              "--script", "res://probe.gd", "--quit-after", "1", "--"]}
        if tests:
            for port, marker in zip(PORTS, ("BURST_CS_OK", "BURST_GD_OK")):
                output = run(*commands[port])
                require(marker in output, output[-1600:])
                print(marker)
            return
        meta = {"protocol": 1, "ticks": ticks, "warm": warm, "sources": stamps,
                "host": {"system": platform.system(), "release": platform.release(), "arch": platform.machine(),
                         "processor": study.cpu(), "logical_cpus": os.cpu_count(),
                         "python": platform.python_version(), "sdk": sdk}, "runtime": {}}
        data = {}
        for port in PORTS:
            path = base / f"{port}.tsv"
            started = datetime.now(timezone.utc).isoformat(timespec="seconds")
            out = run(*commands[port], str(ticks), str(warm), path)
            ok = [line for line in out.splitlines() if line.startswith("STUDY_OK ")]
            require(len(ok) == 1, out[-1600:])
            _, version, frequency = ok[0].split()
            require(version.startswith("10." if port == "dotnet" else "4.8."), f"{port} version {version}")
            meta["runtime"][port] = {"started_utc": started, "version": version, "timer_hz": int(frequency)}
            data[path.name] = HEADER + path.read_bytes().replace(b"\r\n", b"\n")
        require(stamps == sources(), "Source changed during capture")
        meta["sha256"] = {name: sha(raw) for name, raw in data.items()}
        return {"metadata.json": encode(meta), **data}


class Replay(study.Replay):
    def __init__(self, n, policy):
        super().__init__(n, "dirty" if policy == "dirty" else "bounded")
        self.policy = policy
        self.ceiling = max(8, (n + 5) // 6) if policy == "adaptive" else 8
        self.rates, self.volumes, self.expirations = [], [], []
        self.required = self.planned = 0

    def admit(self, a, t):
        require(all(r.actor != a for r in self.queue), "Overlapping requests")
        self.queue.append(study.Request(a, t, (a - 1 + t // 32) % 4 == 0, a))
        self.queued += 1
        self.peak = max(self.peak, len(self.queue))

    def remove(self, item, outcome):
        self.queue.remove(item)
        if outcome:
            self.charge(item.actor, item.at, outcome)

    def serve(self, t, served):
        due = [job for job in self.queue if job.at + 6 <= t]
        for item in due:
            self.remove(item, "expired")
        # Brute-force the smallest feasible integer rate for all six possible prefixes.
        needs = [sum(job.at + 6 <= t + dt for job in self.queue) for dt in range(1, 7)]
        self.required = next(r for r in range(len(self.queue) + 1)
                             if all(r * dt >= need for dt, need in enumerate(needs, 1)))
        self.planned = min(len(self.queue), self.ceiling, max(8, self.required))
        for item in sorted(self.queue, key=lambda j: (j.at, not j.urgent))[:self.planned]:
            self.remove(item, None)
            served.append((item.actor, item.at))
        return len(due)

    def frame(self, t):
        row, count = super().frame(t)
        row.update(arm=self.policy, required=self.required, planned=self.planned,
                   overloaded=int(self.required > self.ceiling))
        self.volumes.append(count)
        self.expirations.append(row["step_expired"])
        self.rates.append(self.required)
        return row, count

    def summary(self, ticks):
        case = super().summary(ticks)
        case.update(arm=self.policy, ceiling=self.ceiling if self.policy != "dirty" else None,
                    looks_per_tick=study.distribution(self.volumes), peak_required=max(self.rates),
                    peak_expired=max(self.expirations), ticks_over_target=sum(x > 8 for x in self.volumes),
                    overloaded_ticks=sum(x > self.ceiling for x in self.rates))
        return case


def assess(data):
    meta = json.loads(data["metadata.json"])
    ticks = meta["ticks"]
    require(meta["protocol"] == 1 and (ticks, meta["warm"]) in ((128, 16), (8, 1)), "Wrong protocol")
    require(meta["sources"] == sources(), "Source or generated probe mismatch")
    streams = {}
    for p in PORTS:
        name = f"{p}.tsv"
        raw = data[name]
        hz = meta["runtime"][p]["timer_hz"]
        require(type(hz) is int and hz > 0 and (p != "godot" or hz == 1_000_000), "Timer frequency")
        require(raw.startswith(HEADER) and sha(raw) == meta["sha256"][name], f"Invalid {name}")
        streams[p] = csv.DictReader(io.StringIO(raw.decode("ascii")), delimiter="\t")
    cases = []
    for rotation, n in enumerate(study.SIZES):
        for arm in ARMS[rotation:] + ARMS[:rotation]:
            model = Replay(n, arm)
            totals, costs, plans, cleanup = ({p: [] for p in PORTS} for _ in range(4))
            for t in range(ticks):
                expected, count = model.frame(t)
                for p in PORTS:
                    row = next(streams[p], None)
                    label = f"{p}/{n}/{arm}/{t}"
                    require(row is not None and set(row) == set(FIELDS), f"Missing row {label}")
                    for key, value in expected.items():
                        require(row[key] == str(value), f"{label} {key}: {row[key]} != {value}")
                    elapsed, plan = int(row["tick_time"]), int(row["plan_time"])
                    looks = [] if row["look_times"] == "-" else list(map(int, row["look_times"].split(",")))
                    require(len(looks) == count and all(x >= 0 for x in looks) and 0 <= plan <= elapsed - sum(looks),
                            f"Inconsistent timing {label}")
                    if arm == "dirty":
                        require(plan == 0, "Control must bypass scheduler")
                    else:
                        plans[p].append(plan)
                        if expected["step_expired"]:
                            cleanup[p].append(plan)
                    totals[p].append(elapsed)
                    costs[p].extend(looks)
            case = model.summary(ticks)
            case["timing"] = {}
            for p in PORTS:
                hz = meta["runtime"][p]["timer_hz"]
                case["timing"][p] = {**study.timing(totals[p], costs[p], hz),
                                     "plan_us": study.timing(plans[p], [], hz)["tick_us"],
                                     "plan_with_expiry_us": study.timing(cleanup[p], [], hz)["tick_us"]}
            cases.append(case)
        require(len({c["checksums"]["events"] for c in cases[-3:]}) == 1, "Changed input schedule")
    require(all(next(stream, None) is None for stream in streams.values()), "Unexpected extra ticks")
    return {"ticks_per_arm": ticks, "target": 8, "deadline_ticks": 6, "cases": cases}


def show(summary):
    print("target=8 horizon=6 | actors arm cap peak on-time/issued expired cancelled pending P95-delay "
          "P99-tick-us .NET/Godot")
    for case in summary["cases"]:
        q = case["logical"]
        dt = [case["timing"][p]["tick_us"]["p99"] for p in PORTS]
        print(f"{case['actors']:3} {case['arm']:8} {case['ceiling'] or '-':>2} {case['looks_per_tick']['max']:3} "
              f"{q['on_time']:4}/{q['requests']:4} {q['expired']:4} {q['cancelled']:3} {q['pending']:3} "
              f"{q['delay_ticks_served'].get('p95', '-')} {dt[0]:6}/{dt[1]:6}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, help="local Godot 4.8 executable")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--test", action="store_true", help="isolated functional tests")
    action.add_argument("--smoke", action="store_true", help="short calibration in scratch space")
    action.add_argument("--record", action="store_true", help="create a new comparison once")
    action.add_argument("--check", nargs="?", type=Path, const=RESULT, help="verify saved evidence offline")
    args = parser.parse_args()
    if args.check:
        path = args.check.resolve(strict=True)
        files = {name: (path / name).read_bytes() for name in ("metadata.json", "dotnet.tsv", "godot.tsv")}
        report = assess(files)
        require(encode(report) == (path / "summary.json").read_bytes(), "Replay differs from report")
        if path == RESULT:
            require(report["ticks_per_arm"] == 128, "Full comparison required")
    else:
        if not args.engine:
            parser.error("supply --engine or --check")
        require(not args.record or not RESULT.exists(), "Existing evidence will not be overwritten")
        SCRATCH.mkdir(parents=True, exist_ok=True)
        require(SCRATCH.resolve() == SCRATCH, "Expected local scratch directory")
        files = execute(args.engine, args.test, args.smoke)
        if args.test:
            return
        report = assess(files)
        files["summary.json"] = encode(report)
        if args.record:
            path = RESULT
            path.mkdir(exist_ok=False)
        else:
            path = Path(tempfile.mkdtemp(prefix="bursts-", dir=SCRATCH))
        for name, content in files.items():
            with (path / name).open("xb") as out:
                out.write(content)
    show(report)
    print("BURSTS_OK", path)


if __name__ == "__main__":
    main()
