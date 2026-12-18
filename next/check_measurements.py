"""Recount local engineering checks independently of the developer kit."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
TRIALS = (
    (11, "cb714f74292ae4236e77c81145ff8da1b6a79292c974c793710ebdcc722e87d9", 3136, 112),
    (12, "ac885a0fd0f3d4b5605f7d88aed147d5a3e8bd51ea789676e1a38fff0a4ac1b6", 3360, 116),
)
HOSTS = ("dotnet", "godot", "unity")
NAMES = (".NET", "Godot", "Unity Mono")
SCHEDULES = ("passive", "all", "after", "late_deny", "replace", "lost_ack")


def expect(ok, message):
    if not ok:
        raise ValueError(message)


def load(data, name):
    return json.loads((data / (name + ".json")).read_bytes())


def verify_files(data, expected):
    manifest = (data / "SHA256SUMS.txt").read_bytes()
    expect(sha256(manifest).hexdigest() == expected, "measurement manifest changed")
    entries = {}
    for line in manifest.decode("ascii").splitlines():
        pin, name = line.split("  ")
        path = (data / name).resolve()
        expect(path.parent == data and name not in entries, "unexpected path")
        expect(sha256(path.read_bytes()).hexdigest() == pin, "measurement changed " + name)
        entries[name] = pin
    expect(set(entries) == {p.name for p in data.glob("*.json")}, "unlisted record")


def startup(record, field):
    expect(record["receipt"] == field["capture"] and record["identity"]["kit"] == field["kit"],
           "different timing and field snapshots")
    size = field["questionCount"]
    expect(size == 32 and record["order"] == "ABBABAAB", "wrong timing design")
    expect(set(record["hosts"]) == set(HOSTS), "missing host")
    comparisons = {}
    answers = set()
    for host in HOSTS:
        group = record["hosts"][host]
        expect("".join(t["arm"] for t in group["runs"]) == record["order"], "sequence changed")
        pairs = {}
        for arm in "AB":
            samples = []
            for run in group["runs"]:
                if run["arm"] != arm:
                    continue
                answers.add(run["answers"])
                ticks = run["ticks"]
                expect(len(ticks) == size and min(ticks) >= 0 and run["frequency"] > 0, "timing input")
                expect((run["warmTicks"] > 0) == (arm == "B"), "warm-up flag")
                times = dict(setupUs=run["setupTicks"], warmUs=run["warmTicks"], firstUs=ticks[0],
                             totalUs=run["setupTicks"] + run["warmTicks"] + sum(ticks))
                for p in (50, 95, 99, 100):
                    times[f"p{p}Us"] = sorted(ticks)[math.ceil(p * size / 100) - 1]
                samples.append({n: t * 1e6 / run["frequency"] for n, t in times.items()})
            calc = {name: round(median(r[name] for r in samples), 4) for name in samples[0]}
            expect(calc == group["medians"][arm], "median mismatch " + host + arm)
            pairs[arm] = calc
        comparisons[host] = (pairs["A"]["p95Us"], pairs["B"]["p95Us"], pairs["B"]["warmUs"])
    expect(len(answers) == 1, "timing arms gave different answers")
    return comparisons


def roles(data):
    total = 0
    for key in ("display", "quay", "studio"):
        case = load(data, key)
        expect(case["coverageRequired"] and not case["skipped"], "missing generated cases")
        expect(set(case["hosts"]) == set(HOSTS), "incomplete schedule replay")
        total += case["checks"]
        for host in HOSTS:
            run = case["hosts"][host]
            counts = run["counts"]
            expect(sum(c["n"] for c in counts.values()) == run["matched"] == case["checks"], key)
            expect(not any(run[k] for k in ("unsafeProposals", "orderChanges", "different", "failedChecks")),
                   "unexpected proposal or drift")
            for name, count in counts.items():
                expect(count["matched"] == count["n"], key + " " + name)
            proposals = sum(c["previewed"] for c in counts.values())
            expect(proposals > 0 and set(run["schedules"]) == set(SCHEDULES), key + " schedules")
            for name, summary in run["schedules"].items():
                writes = proposals if name in ("all", "lost_ack") else 0
                expect(summary == dict(writes=writes, duplicates=0, gateErrors=0,
                                       unintended=0, withoutAuthority=0), key + " " + name)
    return total


def guardrails(data, version, unique_targets, expected_checks):
    comparison = load(data, "contrast")
    required = {h + "/" + b for h in HOSTS for b in ("indexed", "raw")}
    for job in comparison["jobs"].values():
        expect(set(job["runs"]) == required and len(set(job["runs"].values())) == 1,
               "optimization or runtime changed a decision")
    replay = comparison["jobs"]["omission"]["results"].values()
    expect(not any(r["proposedWhenGone"] or r["wrongRetained"] for r in replay), "unsafe substitution")
    gone = sum(r["gone"] for r in replay)
    expect(gone == unique_targets, "wrong omission denominator")
    steps = load(data, "upgrade")["steps"]
    expect(not steps["repeat"]["starts"] and not steps["repeat"]["activeChanged"], "repeat rebuilt")
    expect(steps["stale"]["error"] == "stale_reader_check" and
           steps["refresh"]["starts"] == {"reader": 1}, "wrong refresh")
    signal = load(data, "forecast")
    expect(signal["steps"] == 1548 and signal["mask_pairs"] == 240 and
           set(signal["hosts"]) == {"dotnet", "godot"} and len(set(signal["hosts"].values())) == 1,
           "observation mismatch")
    player = load(data, "player")
    expect(len(player["audit_sha256"]) == 6, "six windows expected")
    gallery = HERE / f"studio{version}"
    for rel, pin in player["audit_sha256"].items():
        path = (gallery / rel).resolve()
        expect(path.is_relative_to(gallery) and sha256(path.read_bytes()).hexdigest() == pin, rel)
    total = 0
    for mode in ("with-worker", "no-worker"):
        for surface in ("headless", "window"):
            capture = player["checks"][mode][surface]
            expect(capture["model"] == (mode == "with-worker") and
                   capture["withdrawn_writes"] == 0 and capture["restores"] == 1 and
                   capture["languages"] == 2 and capture["switches"] == 4, surface)
            total += capture["checks"]
    expect(total == expected_checks, "player checks")
    if version >= 12:
        receipt = load(data, "receipts")
        render = receipt["window"]
        silent = receipt["headless"]
        expect(render["gui"] and render["checks"] == 168 and render["pose_draws"] > 0
               and render["zero_draws"] > 0 and min(render["hand_samples"]) == 0 < max(render["hand_samples"]),
               "missing displayed pose or deliberate stillness")
        expect(not silent["gui"] and silent["checks"] == 101 and not silent["hand_samples"]
               and silent["pose_draws"] == silent["zero_draws"] == 0, "headless draw")
        managed = receipt["managed"]
        expect(managed["checks"] == 278 and not managed["play_mode"] and not managed["game_camera"]
               and managed["weekly"]["weeks"] == 8 and managed["weekly_cpu"]["days_after_restore"] == 7
               and managed["worker_sha256"] == player["build"]["worker_sha256"]
               and managed["shared_cast"]["stale_receipts_rejected"], "managed receipts")
        expect(receipt["adapters"] == dict(python=118, godot=54, synthetic=True, inference=False),
               "adapter coverage changed")
    return gone


def chart(rows, zh):
    # The bar lengths share one zero-based scale. Loading cost uses a separate column.
    ink, muted, a, b = "#162e36", "#476069", "#b76532", "#007464"
    heading = "把首次读取放到加载阶段" if zh else "Move first-use work into loading"
    sub = ("32 条相同输入  /  每组 4 次独立启动  /  每次取 P95，再取组内中位数" if zh else
           "32 fixed inputs  /  4 launches per arm  /  median of per-run P95 values")
    body = ['<svg xmlns="http://www.w3.org/2000/svg" width="980" height="438" viewBox="0 0 980 438" '
            'role="img" aria-labelledby="title desc">', f'<title id="title">{heading}</title>',
            f'<desc id="desc">{sub}</desc>',
            '<rect width="980" height="438" fill="#f8faf8"/>',
            '<g font-family="system-ui, Segoe UI, Microsoft YaHei, sans-serif">']

    def label(x, y, text, size=16, color=ink, bold=400, anchor="start"):
        body.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{bold}" '
                    f'fill="{color}" text-anchor="{anchor}">{text}</text>')

    label(32, 49, heading, 29, ink, 680)
    label(32, 81, sub, 17, muted)
    label(32, 122, "运行环境" if zh else "Host", 16, muted, 600)
    label(202, 122, "不预热" if zh else "Cold", 16, a, 650)
    label(317, 122, "预热后" if zh else "Warmed", 16, b, 650)
    label(493, 122, "读取延迟 (ms)" if zh else "Read time (ms)", 16, muted, 600)
    label(944, 122, "额外预热 (ms)" if zh else "Warm-up (ms)", 16, ink, 600, "end")
    for y in (138, 216, 294, 372):
        body.append(f'<path d="M32 {y}H948" stroke="#d3ded9"/>')
    for n in range(5):
        body.append(f'<path d="M{202+n*122} 144V370" stroke="#d3ded9" stroke-dasharray="3 5"/>')
        label(202+n*122, 393, n, 14, muted, anchor="middle")
    for i, h in enumerate(HOSTS):
        y = 178 + i * 78
        label(32, y+5, NAMES[i], 19, ink, 620)
        cold, warm, overhead = rows[h]
        for delta, value, color in ((-14, cold, a), (13, warm, b)):
            width = value * 0.122
            expect(width < 565, "data exceeds plot bounds")
            body.append(f'<rect x="202" y="{y+delta-8}" width="{width:.2f}" height="16" fill="{color}"/>')
            label(round(212+width), y+delta+5, f"{value/1000:.3f}", 16, ink, 580)
        label(939, y+5, f"{overhead/1000:.2f}", 19, ink, 600, "end")
    label(32, 423, ("同一台 Windows 电脑的开发对照。读取时间不含加载、生成模型与游戏执行。" if zh else
                    "Windows development test. Read time excludes setup, generation and game execution."), 15, muted)
    return ("\n".join(body + ["</g></svg>"]) + "\n").encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="rebuild the two timing charts")
    args = parser.parse_args()
    for version, pin, targets, checks in TRIALS:
        data = HERE / f"proof{version}"
        verify_files(data, pin)
        rows = startup(load(data, "warmup"), load(data, "field"))
        generated = roles(data)
        gone = guardrails(data, version, targets, checks)
        print("Preview", version, generated, "contrasts per host,", gone, "removals of unique targets")
        for h in HOSTS:
            print(h, "P95 A/B and warmup in microseconds", *rows[h])
        for lang in ("en", "zh"):
            name = f"startup-{lang}.svg"
            path = HERE / name if version == TRIALS[-1][0] else HERE / "history" / f"preview{version}-{name}"
            image = chart(rows, lang == "zh")
            if args.write and version == TRIALS[-1][0]:
                path.write_bytes(image)
            else:
                expect(path.read_bytes() == image, "outdated startup chart " + path.name)


if __name__ == "__main__":
    main()
