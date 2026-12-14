"""Offline observation load study. Python 3.11+, .NET 10, Godot 4.8. See PROTOCOL.md."""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
SCRATCH = ROOT / ".artifacts/coop09-budget"
CAPTURE = HERE / "results"
DOTNET = [HERE / "Probe.cs", HERE.parent / "ObservationBudget.cs",
          *(ROOT / "packages/com.lsm.gameai/Runtime" / name
            for name in ("GameCue.cs", "InteractionSession.cs", "Perception.cs"))]
GODOT = [HERE / "probe.gd", HERE.parent / "observation_budget.gd",
         *(ROOT / "godot/addons/gamecue_ai" / name for name in ("rules.gd", "interaction.gd", "perception.gd"))]
PORTS = ("dotnet", "godot")
ARMS = ("all", "dirty", "bounded")
SIZES = (8, 64, 256)
FIELDS = ("actors arm tick tick_time units step_expired pending queued merged full cancelled expired "
          "dispatched bad events views state served look_times").split()
HEADER = ("\t".join(FIELDS) + "\n").encode()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def encode(value):
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def sources():
    return {p.relative_to(ROOT).as_posix(): sha(p.read_bytes().replace(b"\r\n", b"\n"))
            for p in [HERE / "PROTOCOL.md", HERE / "run.py", *DOTNET, *GODOT]}


def cpu():
    if platform.system() == "Windows":
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k:
            return winreg.QueryValueEx(k, "ProcessorNameString")[0].strip()
    return platform.processor() or "unspecified"


def measure(engine, smoke):
    ticks, warm = (8, 1) if smoke else (128, 16)
    engine = engine.resolve(strict=True)
    if engine.is_dir() and engine.suffix == ".app":
        engine = engine / "Contents/MacOS/Godot"
    meta = {"protocol": 1, "ticks": ticks, "warm": warm, "sources": sources(),
            "host": {"system": platform.system(), "release": platform.release(),
                     "arch": platform.machine(), "processor": cpu(), "logical_cpus": os.cpu_count(),
                     "python": platform.python_version()}, "runtime": {}}
    data = {}
    with tempfile.TemporaryDirectory(dir=SCRATCH, prefix="study-build-") as work:
        base = Path(work)
        net, gd = base / "dotnet", base / "gd"
        net.mkdir()
        (gd / "addons/gamecue_ai").mkdir(parents=True)
        for source in DOTNET:
            shutil.copyfile(source, net / source.name)
        for source in GODOT:
            folder = gd / "addons/gamecue_ai" if source.parent.name == "gamecue_ai" else gd
            shutil.copyfile(source, folder / source.name)
        (gd / "project.godot").write_text('config_version=5\n[application]\nconfig/name="Coop09Study"\n')
        if platform.system() == "Windows":
            binaries = [engine]
            if engine.name.endswith("_console.exe"):
                binaries.append(engine.with_name(engine.name.replace("_console.exe", ".exe")))
            for binary in binaries:
                shutil.copyfile(binary, base / binary.name)
            (base / "_sc_").touch()
            engine = base / engine.name
        project = net / "Probe.csproj"
        project.write_text("""<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <OutputType>Exe</OutputType>
    <LangVersion>8.0</LangVersion>
    <ImplicitUsings>disable</ImplicitUsings>
    <Nullable>disable</Nullable>
  </PropertyGroup>
</Project>""", encoding="utf-8")
        env = dict(os.environ, DOTNET_CLI_HOME=work, DOTNET_CLI_TELEMETRY_OPTOUT="1",
                   DOTNET_GENERATE_ASPNET_CERTIFICATE="false", DOTNET_NOLOGO="1",
                   DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1", DOTNET_TieredCompilation="0",
                   NUGET_PACKAGES=str(base / "packages"), XDG_CONFIG_HOME=work,
                   XDG_DATA_HOME=work, XDG_CACHE_HOME=work)

        def run(*command):
            proc = subprocess.run(command, cwd=base, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                  text=True, encoding="utf-8", errors="replace", timeout=180)
            require(proc.returncode == 0 and "ERROR:" not in proc.stdout, proc.stdout[-2400:])
            return proc.stdout.strip()

        sdk = run("dotnet", "--version").splitlines()[-1]
        require(sdk.startswith("10."), "Use .NET SDK 10")
        meta["host"]["sdk"] = sdk
        run("dotnet", "restore", project, "--configfile", ROOT / "NuGet.Config", "--disable-build-servers")
        run("dotnet", "build", project, "-c", "Release", "--no-restore", "--disable-build-servers",
            "-p:UseSharedCompilation=false")
        commands = {"dotnet": ["dotnet", net / "bin/Release/net10.0/Probe.dll"],
                    "godot": [engine, "--headless", "--path", gd, "--log-file", base / "probe.log",
                              "--script", "res://probe.gd", "--quit-after", "1", "--"]}
        for port, cmd in commands.items():
            path = base / f"{port}.tsv"
            started = datetime.now(timezone.utc).isoformat(timespec="seconds")
            output = run(*cmd, str(ticks), str(warm), path)
            ok = [line for line in output.splitlines() if line.startswith("STUDY_OK ")]
            require(len(ok) == 1, output[-1600:])
            _, version, frequency = ok[0].split()
            require(version.startswith("10." if port == "dotnet" else "4.8."), f"{port} version {version}")
            meta["runtime"][port] = {"started_utc": started, "version": version, "timer_hz": int(frequency)}
            data[path.name] = HEADER + path.read_bytes().replace(b"\r\n", b"\n")
    require(sources() == meta["sources"], "Source changed during measurement")
    meta["sha256"] = {name: sha(raw) for name, raw in data.items()}
    return {"metadata.json": encode(meta), **data}


def distribution(values):
    if not values:
        return {"n": 0}
    ordered = sorted(values)
    n = len(ordered)
    return {"n": n, **{f"p{p}": ordered[(n * p + 99) // 100 - 1] for p in (50, 95, 99)}, "max": ordered[-1]}


def timing(totals, costs, frequency):
    def micros(values):
        return {key: x if key == "n" else round(x * 1_000_000 / frequency, 3)
                for key, x in distribution(values).items()}

    return {"tick_us": micros(totals), "look_us": micros(costs),
            "over_60hz_interval": sum(60 * t > frequency for t in totals)}


def mix(value, *parts):
    for part in parts:
        value = (value * 65537 + int(part) + 1) % 2147483647
    return value


class Request(NamedTuple):
    actor: int
    at: int
    urgent: bool
    slot: int


def counts():
    return dict(requests=0, on_time=0, full=0, expired=0, cancelled=0)


class Replay:
    """Independent list model. Compare every slot choice and filtered view before scoring timings."""

    def __init__(self, n, arm):
        self.n, self.arm = n, arm
        self.people = range(1, n + 1)
        self.active = [True] * (n + 1)
        self.revisions = [1] * (n + 1)
        self.versions = [0] * (n // 4)
        self.last = [-1] * (n + 1)
        self.last_edit = [-1] * (n + 1)
        self.gap = [0] * (n + 1)
        self.worst = [0] * (n + 1)
        self.looks = [0] * (n + 1)
        self.observed_cycles = [set() for _ in range(n + 1)]
        self.stopped = set()
        self.ages, self.delays = [], []
        self.unknown = self.unrefreshed = 0
        self.queue = []
        self.free = list(range(64, 0, -1))
        self.total, self.bursts, self.urgent = counts(), counts(), counts()
        self.by_actor = [counts() for _ in range(n + 1)]
        self.peak = self.queued = self.burst = self.stops = 0
        self.hashes = dict(events=17, views=31, state=23)

    def charge(self, a, at, outcome):
        self.total[outcome] += 1
        self.by_actor[a][outcome] += 1
        if at % 32 == 0:
            self.bursts[outcome] += 1
        if (a - 1 + at // 32) % 4 == 0:
            self.urgent[outcome] += 1

    def remove(self, item, outcome):
        self.queue.remove(item)
        self.free.append(item.slot)
        if outcome:
            self.charge(item.actor, item.at, outcome)

    def admit(self, a, t):
        require(all(r.actor != a for r in self.queue), "Overlapping dirty windows")
        if not self.free:
            earliest = min(self.queue, key=lambda r: (r.at, r.slot))
            if earliest.at + 6 > t:
                self.charge(a, t, "full")
                return
            self.remove(earliest, "expired")
        self.queue.append(Request(a, t, (a - 1 + t // 32) % 4 == 0, self.free.pop()))
        self.queued += 1
        self.peak = max(self.peak, len(self.queue))

    def serve(self, t, served):
        due = 0
        while self.queue and len(served) + due < 8:
            preferred = self.burst < 3
            item = next((j for j in self.queue if j.urgent == preferred), self.queue[0])
            self.burst = self.burst + 1 if item.urgent else 0
            if item.at + 6 <= t:
                self.remove(item, "expired")
                due += 1
            else:
                self.remove(item, None)
                served.append((item.actor, item.at))
        return due

    def view(self, value, a, queued):
        group = (a - 1) // 4
        v = self.versions[group]
        cell = 37 + 127 * group
        cone = {(a + 3 * v + i) % 8 for i in range(6)}
        blocked = {j for j in range(8) if (j + a + v) % 4 == 0}
        denied = {j for j in range(8) if (j + 2 * a + v) % 5 == 0}
        visible = sorted(cone - blocked - denied)
        require(len(visible) >= 2, "Expected the complete set of competing alternatives")
        value = mix(value, a, queued, self.revisions[a], len(visible))
        for j in visible:
            value = mix(value, 1 + (271 * (cell * 8 + j) + 53) % 65536, v)
        return value

    def frame(self, t):
        cycle, phase = divmod(t, 32)
        edited = [phase == 0 or phase == 8 + (5 * g + 3 * cycle) % 16 for g in range(self.n // 4)]
        self.versions = [v + int(changed) for v, changed in zip(self.versions, edited)]
        start = (cycle * (self.n // 4) + 11 * phase) % self.n
        served = []
        bounded = self.arm == "bounded"
        for i in range(self.n):
            a = 1 + (i + start) % self.n
            dirty = edited[(a - 1) // 4]
            if phase == 1 and (a - 1 + 5 * cycle) % 16 == 7:
                self.active[a] = False
                self.last[a] = -1
                self.stops += 1
                self.stopped.add(a)
                for r in list(self.queue):
                    if r.actor == a:
                        self.remove(r, "cancelled")
            if dirty:
                self.last_edit[a] = t
                if not self.active[a]:
                    self.revisions[a] += 1
                    self.active[a] = True
                self.charge(a, t, "requests")
                if bounded:
                    self.admit(a, t)
                else:
                    served.append((a, t))
            elif self.arm == "all" and self.active[a]:
                served.append((a, t))
        due = self.serve(t, served) if bounded else 0
        views, events, state = mix(31, t), mix(17, t), mix(23, t)
        for a, at in served:
            require(self.active[a] and 0 <= t - at < 6, "Stale observation")
            views = self.view(views, a, at)
            self.looks[a] += 1
            self.observed_cycles[a].add(cycle)
            self.last[a] = t
            if bounded or self.last_edit[a] == t:
                self.charge(a, at, "on_time")
                self.delays.append(t - at)
        for a in self.people:
            g = (a - 1) // 4
            events = mix(events, self.active[a], self.revisions[a], self.versions[g], edited[g])
            state = mix(state, self.last[a])
            self.gap[a] = self.gap[a] + 1 if self.active[a] and self.last[a] != t else 0
            self.worst[a] = max(self.worst[a], self.gap[a])
            if self.active[a]:
                self.unrefreshed += self.last[a] < self.last_edit[a]
                if self.last[a] < 0:
                    self.unknown += 1
                else:
                    self.ages.append(t - self.last[a])
        for key, value in zip(("events", "views", "state"), (events, views, state)):
            self.hashes[key] = mix(self.hashes[key], value)
        require(self.total["requests"] == sum(v for k, v in self.total.items() if k != "requests") + len(self.queue),
                "Unaccounted logical work")
        return dict(actors=self.n, arm=self.arm, tick=t, units=len(served) if bounded else 0, step_expired=due,
                    pending=len(self.queue), queued=self.queued, merged=self.queued, full=self.total["full"],
                    cancelled=self.total["cancelled"], expired=self.total["expired"],
                    dispatched=self.total["on_time"] if bounded else 0, bad=0, events=events, views=views,
                    state=state, served=",".join(f"{a}:{at}" for a, at in served) or "-"), len(served)

    def coverage(self, ids, ticks):
        always = [a for a in ids if a not in self.stopped]
        skipped = [(a, c) for a in always for c in range(ticks // 32) if c not in self.observed_cycles[a]]
        return {"actors": [ids[0], ids[-1]], "never_observed": sum(self.looks[a] == 0 for a in ids),
                "continuously_active": len(always), "continuous_never_observed": sum(self.looks[a] == 0 for a in always),
                "continuous_skipped_cycles": len(skipped), "continuous_with_skipped_cycle": len({a for a, _ in skipped}),
                "continuous_longest_gap": max((self.worst[a] for a in always), default=0),
                "fewest_looks": min(self.looks[a] for a in ids), "longest_gap": max(self.worst[a] for a in ids),
                **{k: sum(self.by_actor[a][k] for a in ids) for k in self.total}}

    def summary(self, ticks):
        width = self.n // 4
        return {"actors": self.n, "arm": self.arm, "checksums": self.hashes, "stale_or_invalid": 0,
                "logical": {**self.total, "pending": len(self.queue),
                            "missed": self.total["full"] + self.total["expired"],
                            "delay_ticks_served": distribution(self.delays)},
                "burst_demand": self.bursts, "urgent_demand": self.urgent,
                "stops": self.stops, "coalesced": self.queued, "peak_queue": self.peak,
                "looks": sum(self.looks), "active_actor_ticks": self.unknown + len(self.ages),
                "unknown_actor_ticks": self.unknown, "unrefreshed_actor_ticks": self.unrefreshed,
                "last_sample_age_ticks": distribution(self.ages),
                "coverage": self.coverage(self.people, ticks),
                "quartiles": [self.coverage(range(i + 1, i + width + 1), ticks) for i in range(0, self.n, width)]}


def assess(data):
    meta = json.loads(data["metadata.json"])
    ticks = meta["ticks"]
    require(meta["protocol"] == 1 and (ticks, meta["warm"]) in ((128, 16), (8, 1)), "Protocol mismatch")
    require(meta["sources"] == sources(), "Measured code or protocol differs from checkout")
    streams = {}
    for port in PORTS:
        name = f"{port}.tsv"
        raw = data[name]
        hz = meta["runtime"][port]["timer_hz"]
        require(type(hz) is int and hz > 0 and (port != "godot" or hz == 1_000_000), "Timer frequency")
        require(sha(raw) == meta["sha256"][name] and raw.startswith(HEADER), f"Invalid {name}")
        streams[port] = csv.DictReader(io.StringIO(raw.decode("ascii")), delimiter="\t")
    cases = []
    for rotate, n in enumerate(SIZES):
        for arm in ARMS[rotate:] + ARMS[:rotate]:
            ref = Replay(n, arm)
            totals, costs = ({p: [] for p in PORTS} for _ in range(2))
            for t in range(ticks):
                expected, count = ref.frame(t)
                for port in PORTS:
                    row = next(streams[port], None)
                    label = f"{port}/{n}/{arm}/{t}"
                    require(row is not None and set(row) == set(FIELDS), f"{label} incomplete")
                    for key, val in expected.items():
                        require(row[key] == str(val), f"{label} {key}: {row[key]} != {val}")
                    elapsed = int(row["tick_time"])
                    looks = [] if row["look_times"] == "-" else list(map(int, row["look_times"].split(",")))
                    require(len(looks) == count and all(x >= 0 for x in looks) and sum(looks) <= elapsed,
                            f"{label} inconsistent timings")
                    totals[port].append(elapsed)
                    costs[port].extend(looks)
            case = ref.summary(ticks)
            case["timing"] = {p: timing(totals[p], costs[p], meta["runtime"][p]["timer_hz"]) for p in PORTS}
            cases.append(case)
        require(len({c["checksums"]["events"] for c in cases[-3:]}) == 1, "Changed input schedule")
    require(all(next(stream, None) is None for stream in streams.values()), "Extra ticks")
    return {"ticks_per_arm": ticks, "units": 8, "slots": 64, "deadline_ticks": 6, "cases": cases}


def show(summary):
    print("budget=8 slots=64 deadline=6 exclusive | tick P95 us (.NET / Godot), served, full, expired, "
          "cancelled, pending, served delay P95, longest active gap")
    for case in summary["cases"]:
        q = case["logical"]
        times = [case["timing"][p]["tick_us"]["p95"] for p in PORTS]
        print(f"{case['actors']:3} {case['arm']:7} {times[0]:6}/{times[1]:6} "
              f"{q['on_time']:4}/{q['requests']:4} {q['full']:4} {q['expired']:4} "
              f"{q['cancelled']:3} {q['pending']:3} {q['delay_ticks_served'].get('p95', '-')} "
              f"{case['coverage']['longest_gap']:3}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, help="local Godot 4.8 executable")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--smoke", action="store_true", help="short calibration in scratch space")
    action.add_argument("--record", action="store_true", help="create a first capture, never overwrite one")
    action.add_argument("--check", nargs="?", type=Path, const=CAPTURE, help="verify saved evidence offline")
    args = parser.parse_args()
    if args.check:
        path = args.check.resolve(strict=True)
        files = {name: (path / name).read_bytes() for name in ("metadata.json", "dotnet.tsv", "godot.tsv")}
        report = assess(files)
        require(encode(report) == (path / "summary.json").read_bytes(), "Summary differs from replay")
        if path == CAPTURE:
            require(report["ticks_per_arm"] == 128, "Expected full capture")
    else:
        if not args.engine:
            parser.error("supply --engine or --check")
        require(not args.record or not CAPTURE.exists(), "Existing evidence will not be overwritten")
        SCRATCH.mkdir(parents=True, exist_ok=True)
        require(SCRATCH.resolve() == SCRATCH, "Expected local scratch directory")
        files = measure(args.engine, args.smoke)
        report = assess(files)
        files["summary.json"] = encode(report)
        if args.record:
            path = CAPTURE
            path.mkdir(exist_ok=False)
        else:
            path = Path(tempfile.mkdtemp(prefix="smoke-" if args.smoke else "rerun-", dir=SCRATCH))
        for name, content in files.items():
            with (path / name).open("xb") as out:
                out.write(content)
    show(report)
    print("STUDY_OK", path)


if __name__ == "__main__":
    main()
