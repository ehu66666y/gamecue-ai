"""Run the packing loft in a disposable Godot 4.8 project. Audit every actor, ray and claim."""
import argparse
from collections import Counter
from fractions import Fraction
from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from typing import NamedTuple


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUTPUT = ROOT / ".artifacts" / "coop09-visibility"
COUNTS = (8, 64, 256)
CASES = ("sort", "tie", "rotate", "screened", "private", "decline", "close_early",
         "close_late", "stop", "shift", "mirror", "replace", "revoke", "sweep", "reopen")
BATCH = 8
CORE = ("command_language", "interaction", "live_commands", "perception", "review_client",
        "review_coordinator", "review_plan", "review_wire", "rules")
FIELDS = ("tick", "case", "phase", "seat", "slot", "generation", "rays", "items", "injected",
          "preview", "offered", "started", "settled", "guard", "callbacks", "swaps", "awards", "owner")


class Plan(NamedTuple):
    slot: int
    scans: list[tuple[str, int]]
    preview: bool
    offer: bool
    start: bool
    recheck: bool
    settle: bool


@lru_cache(maxsize=None)
def intersects(end, shutter):
    """Exact segment/box test in eighths of a metre, in the observer's local coordinates.

    The two eyes are mirror images. The segment's X coordinate is 32*t from either
    eye. The shutter occupies [15, 17]. Clip this interval by the Y and Z slabs.
    """
    lo, hi = Fraction(15, 32), Fraction(17, 32)
    for axis, center in zip(end, shutter):
        if axis == 0:
            if abs(center) > 3:
                return False
        else:
            limits = (Fraction(center - 3, axis), Fraction(center + 3, axis))
            lo, hi = max(lo, min(limits)), min(hi, max(limits))
    return lo <= hi


def geometry(case, seat, phase):
    bay, side = divmod(seat - 1, 2)
    y, z = [(8, 0), (0, 16), (8, 16)][bay % 3]
    if case == "mirror":
        y = (y or 4) * (-1 if phase == 2 else 1)
    shift = 2 if case == "shift" and phase == 2 else 0
    points = [(-y + shift, -z + shift), (y + shift, z + shift)]
    center = (16, 0)
    close_at = {"screened": 0, "close_early": 1, "close_late": 2}
    if case == "sort" or phase >= close_at.get(case, 3):
        block = 1 - side if case == "sort" else side
        center = tuple(v // 2 for v in points[block])
    if case == "sweep":
        center = (2 * ((3 * seat + 2 * phase) % 11 - 5), 2 * ((5 * seat + 4 * phase) % 9 - 4))
    rays = "".join("-" if case == "private" and n == side else
                   "b" if intersects(point, center) else "c" for n, point in enumerate(points))
    return rays, sum(1 << n for n, ray in enumerate(rays) if ray == "c")


def plan(case, seat):
    bay, side = divmod(seat - 1, 2)
    shared = case in ("tie", "rotate")
    target = 0 if shared else side
    scans = [geometry(case, seat, phase) for phase in range(3)]
    views = [mask for _, mask in scans]
    preview = bool(views[0] & (1 << target))
    offer = preview and case != "decline" and views[1] == views[0]
    # Sort gave apple to the left seat. The next two equal bids alternate.
    start = offer and (not shared or side == int(case == "tie"))
    recheck = (start and views[2] == views[0] and case not in ("stop", "replace", "shift"))
    settle = recheck and case not in ("revoke", "mirror")
    return Plan(2 * bay + target, scans, preview, offer, start, recheck, settle)


def check_line(lines, expected, fields):
    got = next(lines, "").split()
    want = list(map(str, expected))
    if got != want:
        differences = [f"{key}={actual} expected {value}"
                       for key, actual, value in zip(fields, got, want) if actual != value]
        if len(got) != len(want):
            differences.append(f"{len(got)} fields, expected {len(want)}")
        raise ValueError(f"At {want[:4]}: {', '.join(differences)}")


def audit(path, count):
    """Match a complete ordered trace, including negative outcomes and physical query counts."""
    data = path.read_bytes()
    lines = iter(data.decode("ascii").splitlines())
    total = Counter()
    per_case = {}
    tick = generation = peak_held = peak_rays = 0
    for case in CASES:
        seats = [plan(case, n + 1) for n in range(count)]
        generation += 1
        held = 0
        stats = Counter()
        for phase in range(3):
            tick += 1  # transform barrier
            if phase == 2 and case in ("stop", "replace"):
                held = 0
                generation += int(case == "replace")
            for first in range(0, count, BATCH):
                tick += 1
                rays_used = 0
                end = first + BATCH
                starts = sum(row.start for row in seats[first:end])
                awards = starts if phase == 1 else 0
                for i in range(first, end):
                    slot, scans, preview, offer, start, recheck, settle = seats[i]
                    rays, mask = scans[phase]
                    injected = case in ("screened", "private")
                    both = preview and seats[i ^ 1].preview
                    swaps = (1, 2 * int(both and case != "decline"), int(both))[phase]
                    guard = "-"
                    if (phase == 1 and start) or (phase == 2 and recheck):
                        guard = {"revoke": "denied", "mirror": "stale"}.get(case, "ok") if phase == 2 else "ok"
                        if guard == "ok":
                            rays += "c"
                    offered = int(phase == 1 and offer)
                    started = int(phase == 1 and start)
                    packed = int(phase == 2 and settle)
                    owner = i + 1 if packed else 0
                    if phase == 2 and case in ("tie", "rotate"):
                        owner = slot + (2 if case == "tie" else 1)
                    row = (tick, case, phase, i + 1, slot, generation, rays, mask,
                           int(injected), int(preview), offered, started, packed, guard,
                           packed, swaps, awards, owner)
                    check_line(lines, row, FIELDS)
                    used = rays.count("c") + rays.count("b")
                    rays_used += used
                    stats.update(samples=1, rays=used, blocked=rays.count("b"),
                                 skipped_private=rays.count("-"), misrouted_sights=int(injected),
                                 asks=int(phase == 0), previews=int(phase == 0 and preview),
                                 offers=offered, starts=started, writes=packed,
                                 denied_guards=int(guard == "denied"), stale_guards=int(guard == "stale"),
                                 foreign_rejections=swaps, repeat_settle_rejections=int(phase == 2))
                held += (0, starts, -starts if case not in ("stop", "replace") else 0)[phase]
                check_line(lines, ("held", tick, held, rays_used), ("tag", "tick", "held", "rays"))
                peak_held = max(peak_held, held)
                peak_rays = max(peak_rays, rays_used)
        if held:
            raise ValueError(f"outstanding claim in {case}")
        per_case[case] = dict(stats)
        total.update(stats)
    if next(lines, None) is not None or peak_held != count or peak_rays > BATCH * 3:
        raise ValueError("extra rows, unexercised claim capacity or query budget overrun")
    return {"observers": count, "physics_steps": tick, "peak_held": peak_held,
            "peak_rays_per_step": peak_rays, "totals": dict(total), "cases": per_case,
            "trace_sha256": hashlib.sha256(data).hexdigest()}


def stage(project):
    addon = project / "addons" / "gamecue_ai"
    addon.mkdir(parents=True)
    (project / "claims").mkdir()
    for name in CORE:
        shutil.copyfile(ROOT / "godot" / "addons" / "gamecue_ai" / (name + ".gd"), addon / (name + ".gd"))
    for name in ("claim_board.gd", "claim_room.gd"):
        shutil.copyfile(HERE.parent / "claims" / name, project / "claims" / name)
    shutil.copyfile(HERE / "loft.gd", project / "loft.gd")
    (project / "project.godot").write_text(
        'config_version=5\n[application]\nconfig/name="Packing Loft"\nrun/main_scene="res://loft.tscn"\n'
        '[physics]\n3d/physics_engine="GodotPhysics3D"\ncommon/physics_ticks_per_second=60\n',
        encoding="ascii")
    (project / "loft.tscn").write_text(
        '[gd_scene load_steps=2 format=3]\n[ext_resource type="Script" path="res://loft.gd" id="1"]\n'
        '[node name="Loft" type="Node3D"]\nscript = ExtResource("1")\n', encoding="ascii")


def isolated_env(project):
    home = project / "userdata"
    home.mkdir(exist_ok=True)
    return {**os.environ, **dict.fromkeys(("APPDATA", "LOCALAPPDATA", "XDG_DATA_HOME",
                                           "XDG_CACHE_HOME", "XDG_CONFIG_HOME"), str(home))}


def run(engine, project, count):
    trace = project / f"{count}.txt"
    steps = (count // BATCH + 1) * 3 * len(CASES)
    result = subprocess.run([engine, "--headless", "--fixed-fps", "60", "--path", project,
                             "--log-file", project / "engine.log", "--quit-after", str(steps + 10),
                             "--", str(count), trace], cwd=project, env=isolated_env(project), timeout=180,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                            encoding="utf-8", errors="replace")
    if result.returncode or "ERROR:" in result.stdout or f"LOFT_OK {count} {steps}" not in result.stdout.splitlines():
        raise RuntimeError(f"Godot failed ({result.returncode}) at {count} observers\n{result.stdout[:2400]}")
    return audit(trace, count)


def controls(engine, project):
    """Each fault is inserted alone, solely in a disposable copy of this experiment."""
    variants = (
        ("mask", "bins[slot].node.global_position, SCREENS)",
         "bins[slot].node.global_position, SCREENS | GLASS)", "unexpected collider"),
        ("size", "Vector3(0.25, 0.75, 0.75)", "Vector3(0.25, 0.25, 0.25)", "rays=cc expected bc"),
        ("approval", 'or CASES[trial] == "decline"', "", "offered=1 expected 0"),
        ("stop", "room.interrupt(a.seat)", "pass", "lease retained"),
        ("height", "bin.node.global_position != a.origin or ", "", "guard=ok expected stale"),
    )
    script = project / "loft.gd"
    original = script.read_text(encoding="utf-8")
    for label, removed, inserted, error in variants:
        if original.count(removed) != 1:
            raise ValueError(f"Control {label} needs a unique insertion point")
        script.write_bytes(original.replace(removed, inserted).encode("utf-8"))
        try:
            run(engine, project, 8)
        except (ValueError, RuntimeError) as failure:
            if error not in str(failure):
                raise
        else:
            raise ValueError(f"Undetected control fault: {label}")
    return [label for label, *_ in variants]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, required=True, help="Existing Godot 4.8 console executable")
    parser.add_argument("--controls", action="store_true",
                        help="Also require five deliberately faulty copies to fail at the expected checks")
    args = parser.parse_args()
    engine = args.engine.resolve(strict=True)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="loft-", dir=OUTPUT) as name:
        project = Path(name)
        version = subprocess.check_output([engine, "--version"], cwd=project, env=isolated_env(project),
                                          timeout=20, text=True).strip()
        if not version.startswith("4.8."):
            raise RuntimeError(f"Expected Godot 4.8, got {version}")
        stage(project)
        inputs = {p.relative_to(project).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                  for p in project.rglob("*") if p.suffix in (".gd", ".tscn", ".godot") and p.is_file()}
        inputs["runner.py"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        results = []
        for count in COUNTS:
            report = run(engine, project, count)
            results.append(report)
            t = report["totals"]
            print(f"PASS {count} observers, {t['rays']} rays ({t['blocked']} blocked), "
                  f"{t['previews']} previews, {t['starts']} starts, {t['writes']} verified writes")
        summary = {"engine": version, "physics": "GodotPhysics3D", "batch": BATCH, "runs": results,
                   "input_sha256": inputs}
        if args.controls:
            summary["faults_detected"] = controls(engine, project)
            print("Detected control faults:", ", ".join(summary["faults_detected"]))
        pending = project / "checked.json"
        pending.write_bytes((json.dumps(summary, indent=2, sort_keys=True) + "\n").encode("ascii"))
        pending.replace(OUTPUT / "summary.json")
    print(OUTPUT / "summary.json")


if __name__ == "__main__":
    main()
