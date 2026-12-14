"""Generate or check the Godot 4.8 paired frame experiment. Python 3.11+, standard library."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REVISION = "7a796195768e7c3a4b87da1bb4f0a9613b760e86"
ADDON = "godot/addons/gamecue_ai"
ORIGINAL = {
    "command_language": "aedc0021162527838abbef1432b6d9ee020a8292f32a96e07caba8806a644b25",
    "interaction": "29efdefcf1543e05bd03dc8465f1efacc65b728b6ffb63eababa04aebcab87cb",
    "rules": "cfd15c11c5e1a1b00665a6741cae528976c08c2f98fdb59919cce1ec9f7265fc",
    "live_commands": "fae558dd64ae35cd15ec033efc54ac8462ef6b0cfe9f3807ea815538aa16dbfc",
    "perception": "870d97d6f7eba1a2ac523c77bb28d0bd1461acff81273731b1d9b638fd93b822",
}
REPLACEMENTS = {
    "live_commands": "feb4e0726893fbfdb3c409569556ead7c516b68761b47ee33e18142a0e7781d3",
    "perception": "16d1e82f1cbe866b547d97700a8d509113cad15af05467175414fbebd428df99",
}
GROUPS = [(mode, actors) for mode in ("direct", "dynamic", "sense", "sense_dynamic") for actors in (1, 8)]
ARMS = ("before", "after", "prepared")
ORDERS = ((0, 1, 2), (2, 1, 0), (1, 2, 0), (0, 2, 1), (2, 0, 1), (1, 0, 2))
WARMUP, SAMPLES = 18, 72
STAGES = ("select", "sight", "sample", "ask", "confirm", "settle", "retry", "wall")
HEADER = "\t".join(("path", "actors", "trial", "arm", *STAGES, "decision_sha256"))
ENGINE = "4.8-stable (official)"
BUILD = "4.8.stable.official.6b1d9928d"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read(path):
    return path.read_text(encoding="utf-8")


def write(path, text):
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def inputs():
    return {"base": REVISION, "original": ORIGINAL, "replacements": REPLACEMENTS,
            "scripts": {name: digest(read(HERE / name)) for name in ("measure.py", "pair.gd.txt", "workload.gd.txt")},
            "warmup": WARMUP, "samples": SAMPLES, "engine": BUILD}


def stage(project, sdk):
    write(project / "project.godot", 'config_version=5\n[application]\nconfig/name="PairedFrames"\n'
          '[debug]\nfile_logging/enable_file_logging=false\n')
    write(project / "pair.gd", read(HERE / "pair.gd.txt"))
    original = {}
    for name, expected in ORIGINAL.items():
        data = subprocess.check_output(["git", "show", f"{REVISION}:{ADDON}/{name}.gd"], cwd=ROOT)
        original[name] = data.decode("utf-8").replace("\r\n", "\n")
        require(digest(original[name]) == expected, f"Changed baseline {name}")
    candidate = original.copy()
    for name, expected in REPLACEMENTS.items():
        candidate[name] = read(sdk / f"{name}.gd")
        require(digest(candidate[name]) == expected, f"Use --sdk with the pinned version of {name}.gd")
    for arm, sources in (("before", original), ("after", candidate)):
        # Relocate only local preload roots to let both implementations share a process.
        def relocate(text):
            return text.replace("res://addons/", f"res://{arm}/addons/")
        write(project / arm / "workload.gd", relocate(read(HERE / "workload.gd.txt")))
        for name, text in sources.items():
            write(project / arm / "addons" / "gamecue_ai" / f"{name}.gd", relocate(text))


def expected(mode, actors, trial):
    # Explicit oracle independent of the engine. Keep the 64-bit integer generation.
    rows = []
    for i in range(actors):
        j = 2 * ((trial * 13 + i * 7) % 128)
        target = f"p_{27000 + (53 * j + 11) % 341}"
        generation = 9007199254741113 + j + (512 * (trial + 1) if mode.endswith("dynamic") else 0)
        rows.append(f"pilot_{i:02d}|preview|name|mark|{target}|1|1|0|2|{target}|{generation}")
    return digest("\n".join(rows))


def summary(raw, setup):
    require(set(setup) == {f"{m}/{n}" for m, n in GROUPS}, "Invalid setup matrix")
    lines = raw.splitlines()
    require(len(lines) == 1 + len(GROUPS) * SAMPLES * len(ARMS) and lines[0] == HEADER, "Row count or header")
    records = iter(lines[1:])
    report = {}
    for mode, actors in GROUPS:
        key = f"{mode}/{actors}"
        groups = {arm: [] for arm in ARMS}
        require(set(setup[key]) == set(ARMS), f"{key}: setup arms")
        for arm in ARMS:
            total, prepare = setup[key][arm]
            require(type(total) is int and type(prepare) is int and total >= prepare >= 0 and
                    (prepare > 0) == (arm == "prepared"), f"{key}/{arm}: invalid setup")
        for trial in range(WARMUP, WARMUP + SAMPLES):
            actual = expected(mode, actors, trial)
            for arm in (ARMS[i] for i in ORDERS[trial % 6]):
                row = next(records).split("\t")
                context = f"{key}/{arm}/{trial}"
                require(len(row) == 13 and row[:4] == [mode, str(actors), str(trial), arm], f"{context}: order")
                require(row[-1] == actual, f"{context}: decision, guard calls or effects")
                times = tuple(map(int, row[4:-1]))
                require(min(times) >= 0 and times[-1] >= sum(times[:-1]) and times[3] > 0, f"{context}: time")
                require(all((t > 0) == mode.startswith("sense") for t in times[1:3]), f"{context}: sensor path")
                groups[arm].append(times)
        report[key] = {}
        for arm, rows in groups.items():
            report[key][arm] = {
                stage: [ordered[math.ceil(len(rows) * q / 100) - 1] for q in (50, 95)]
                for stage, ordered in zip(STAGES, map(sorted, zip(*rows)))
            }
    return report


def run(executable, sdk, out):
    require(not out.exists(), "Choose a new output directory")
    out.mkdir(parents=True)
    meta, raw = {}, [HEADER]
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        project = Path(tmp)
        env = os.environ.copy()
        for key in ("APPDATA", "LOCALAPPDATA", "TMP", "TEMP", "XDG_DATA_HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME"):
            local = project / key
            local.mkdir()
            env[key] = str(local)
        stage(project, sdk)
        for mode, actors in GROUPS:
            cmd = [executable, "--headless", "--audio-driver", "Dummy", "--path", str(project),
                   "--log-file", str(project / "engine.log"), "--script", "res://pair.gd",
                   "--", mode, str(actors), str(WARMUP), str(SAMPLES)]
            proc = subprocess.run(cmd, env=env, cwd=project, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                  timeout=180, encoding="utf-8", errors="replace")
            require(proc.returncode == 0 and "ERROR" not in proc.stdout and BUILD in proc.stdout,
                    proc.stdout[:1800])
            lines = proc.stdout.splitlines()
            metadata, = [json.loads(line[5:]) for line in lines if line.startswith("META ")]
            require(metadata["engine"] == ENGINE, "Wrong engine")
            meta[f"{mode}/{actors}"] = metadata["setup"]
            raw.extend(line[4:] for line in lines if line.startswith("ROW "))
            print(f"Completed {mode}/{actors}", flush=True)
    raw = "\n".join(raw) + "\n"
    record = {"inputs": inputs(), "setup_us": meta, "setup_sha256": digest(json.dumps(meta, sort_keys=True)),
              "raw_sha256": digest(raw), "us": summary(raw, meta)}
    write(out / "batches.tsv", raw)
    write(out / "report.json", json.dumps(record, indent=2) + "\n")


def check(folder):
    record = json.loads(read(folder / "report.json"))
    raw = read(folder / "batches.tsv")
    require(record["inputs"] == inputs() and digest(raw) == record["raw_sha256"], "Source or raw checksum")
    require(digest(json.dumps(record["setup_us"], sort_keys=True)) == record["setup_sha256"], "Setup checksum")
    report = summary(raw, record["setup_us"])
    require(report == record["us"], "Incorrect statistics")
    print("Checked", len(GROUPS) * SAMPLES * len(ARMS), "batches. Wall P95 us: before / after / prepared")
    for key, arms in report.items():
        print(key, *(arm["wall"][1] for arm in arms.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true")
    action.add_argument("--run", action="store_true")
    parser.add_argument("--godot", default="godot")
    parser.add_argument("--out", type=Path, help="new directory for --run, existing results for --check")
    parser.add_argument("--sdk", type=Path, default=ROOT / ADDON, help="candidate addon directory")
    opts = parser.parse_args()
    location = (opts.out or HERE / "results").resolve()
    if opts.run:
        exe = shutil.which(opts.godot)
        if not exe or not opts.out:
            parser.error("--run needs the Godot 4.8 console executable and --out NEW_DIRECTORY")
        run(str(Path(exe).resolve()), opts.sdk.resolve(), location)
    check(location)
