"""Fit reusable unitless animation curves to local CSV takes. No network or ML dependencies."""
import argparse
from bisect import bisect_right
import csv
import json
import math
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from data import check_id, digest, save


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load(path):
    groups = {}
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        rows = csv.reader(source)
        header = next(rows, [])
        names = [check_id(key) for key in header[3:]]
        require(header[:3] == ["clip", "take", "ms"] and 1 <= len(names) <= 64
                and len(set(header)) == len(header), "Expected clip,take,ms and 1–64 unique channels.")
        for n, row in enumerate(rows, 2):
            require(n <= 100001 and len(row) == len(header), f"Unexpected row {n}")
            clip, take = (check_id(token) for token in row[:2])
            require(row[2].isascii() and row[2].isdigit(), "Use integer milliseconds.")
            t = int(row[2])
            values = [float(s) for s in row[3:]]
            require(all(-1 <= v <= 1 for v in values), f"Expected finite values in [-1,1] on row {n}")
            samples = groups.setdefault(clip, {}).setdefault(take, [])
            require(len(groups) <= 64 and len(groups[clip]) <= 64, "Too many clips or takes.")
            require((0 < t <= 60000 and t > samples[-1][0]) if samples else t == 0,
                    f"Start each take at 0 and increase time strictly through at most 60000 ms, row {n}")
            samples.append((t, values))
    require(groups and all(len(s) >= 2 for takes in groups.values() for s in takes.values()),
            "Every take needs at least two samples.")
    return names, groups


def sample(times, values, t):
    index = min(len(times) - 2, max(0, bisect_right(times, t) - 1))
    u = (t - times[index]) / (times[index + 1] - times[index])
    return values[index] + u * (values[index + 1] - values[index])


def simplify(points, tolerance):
    """Retain the worst residual until the linear reconstruction fits every sampled point."""
    x, y = zip(*points)
    stack, keep = [(0, len(y)-1)], {0, len(y)-1}
    while stack:
        left, right = stack.pop()
        slope = (y[right] - y[left]) / (x[right] - x[left])
        error, worst = max(((abs(y[i] - y[left] - slope * (x[i] - x[left])), i)
                            for i in range(left + 1, right)), default=(0, left))
        if error > tolerance:
            keep.add(worst)
            require(len(keep) <= 1024, "Over 1024 keys. Increase tolerance or reduce the sample rate.")
            stack.extend(((left, worst), (worst, right)))
    return sorted(keep)


def _align(takes, anchor):
    """Align every channel of a take to one shared, unique interior peak."""
    phases = []
    for rows in takes.values():
        values = [abs(row[anchor]) for _, row in rows]
        peak = max(values)
        at = values.index(peak)
        require(0 < at < len(rows) - 1 and values.count(peak) == 1,
                "Choose a channel with one clear interior peak in each take.")
        phases.append(rows[at][0] / rows[-1][0])
    common = median(phases)
    result = {}
    for (key, rows), peak in zip(takes.items(), phases, strict=True):
        end = rows[-1][0]
        def warp(t):
            u = t / end
            return end * (u * common / peak if u <= peak else
                          common + (u - peak) * (1 - common) / (1 - peak))
        result[key] = [(warp(t), row) for t, row in rows]
    return result


def fit(path, check=None, hz=60, tolerance=.015, align_peak=None):
    require(1 <= hz <= 240 and 0 <= tolerance <= 1, "Use 1–240 Hz and tolerance in [0,1].")
    channels, groups = load(path)
    validation = {}
    if check:
        other, validation = load(check)
        require(other == channels and groups.keys() == validation.keys(), "Check clips and channels must match.")
        for name, takes in validation.items():
            require(not takes.keys() & groups[name].keys(), "Use separate check take IDs.")
            require(all(rows not in groups[name].values() for rows in takes.values()), "Duplicate check take.")
    pack = {"version": 1, "clips": []}
    report = {"inputSha256": digest(path), "checkSha256": digest(check) if check else None, "hz": hz,
              "tolerance": tolerance, "clips": []}
    if align_peak is not None:
        require(align_peak in channels, "No such alignment channel.")
        report["alignPeak"] = align_peak
    count = 0
    for name, takes in groups.items():
        if align_peak is not None:
            takes = _align(takes, channels.index(align_peak))
        duration = round(median([rows[-1][0] for rows in takes.values()]))
        intervals = min(duration, math.ceil(duration * hz / 1000))
        grid = [round(i * duration / intervals) for i in range(intervals + 1)]
        result = {"id": name, "durationMs": duration, "channels": []}
        stats = {"id": name, "takes": len(takes), "gridPoints": len(grid), "channels": {}}
        for i, channel in enumerate(channels):
            curves = [([r[0] for r in rows], [r[1][i] for r in rows]) for rows in takes.values()]
            # Each take contributes one vote per phase. Dense samples do not outweigh sparse ones.
            y = [median(sample(ts, vs, t * ts[-1] / duration) for ts, vs in curves) for t in grid]
            y = [min(1., max(-1., round(v, 7))) for v in y]
            # Use rounded millisecond positions, including non-integral frame intervals.
            indices = simplify(list(zip(grid, y)), tolerance)
            times = [grid[j] for j in indices]
            values = [y[j] for j in indices]
            count += len(times)
            require(count <= 65536, "Over 65536 keys. Split this library or raise tolerance.")
            keys = [{"ms": t, "value": v} for t, v in zip(times, values, strict=True)]
            result["channels"].append({"name": channel, "keys": keys})
            err = max(abs(v - sample(times, values, t)) for v, t in zip(y, grid, strict=True))
            metrics = {"keys": len(keys), "gridMaxAbs": round(err, 8)}
            if check:
                errors = [abs(row[i] - sample(times, values, ms * duration / rows[-1][0]))
                          for rows in validation[name].values() for ms, row in rows]
                metrics.update(checkSamples=len(errors), checkMAE=round(sum(errors) / len(errors), 7),
                               checkMaxAbs=round(max(errors), 7))
            stats["channels"][channel] = metrics
        pack["clips"].append(result)
        report["clips"].append(stats)
    return pack, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--takes", type=Path, required=True)
    parser.add_argument("--check", type=Path, help="Separate takes used only for reconstruction metrics.")
    parser.add_argument("--out", type=Path, required=True, help="New local output directory.")
    parser.add_argument("--hz", type=int, default=60)
    parser.add_argument("--tolerance", type=float, default=.015)
    parser.add_argument("--align-peak", help="Align all channels by a single distinct, interior absolute peak.")
    args = parser.parse_args()
    pack, result = fit(args.takes, args.check, args.hz, args.tolerance, args.align_peak)
    args.out.mkdir(parents=True)
    save(args.out / "clips.json", pack)
    result["sha256"] = digest(args.out / "clips.json")
    save(args.out / "fit.json", result)
    print(json.dumps({"ok": True, **result}))


if __name__ == "__main__":
    main()
