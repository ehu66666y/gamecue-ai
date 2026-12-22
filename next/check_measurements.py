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
    (13, "c46ec642cd6aea5df578a46f65b8891949c305ef39cfb2e1385deaee38523edd", 3584, 116),
    (14, "73b59864bf2aed1cf9584a7364b6cd00e5543d9a43a0d34c48275c2a895477c6", 3808, 116),
    (15, "f9af46850f21bd16ebc566450a780d903a9927d2c7a7b0345a4f4e4ebfc6ce18", 4032, 116),
    (16, "d39954e5775364bbf6b3c1da9571696de05f7ba36fa1a510b8e0a41b1b77d878", 4256, 116),
    (17, "8ecbeabac8769001b9a89637693a2224ff726ae44bbbb86deadac4e0eea0341d", 4480, 116),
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


RESULTS = {
    13: dict(kit="3a347ddf55ebf8f95329a0f6ea4242d7fbc498a902e1090444ccbebf37131b3f",
             density="a2fb722cc10d877a87f4db53691f5f83e904c5d801000e698a8c011c9fc2a2e7",
             totals=dict(scored=27741, exact=27529, hold=22854, withdrawn=9102, positive=13960, matched=13773),
             retained=17920, misses=500, panels=("3E", "3F"), prior=703, inputs=50595, scenes=615, sets=32),
    14: dict(kit="94dc8653378f09e9623ff98bec45926d8913abf9dbba54734063009f1a2a41c0",
             density="a2fb722cc10d877a87f4db53691f5f83e904c5d801000e698a8c011c9fc2a2e7",
             totals=dict(scored=28893, exact=28679, hold=23338, withdrawn=9284, positive=14582, matched=14393),
             retained=19040, misses=515, panels=("3G", "3H"), prior=703, inputs=52231, scenes=648, sets=34),
    15: dict(kit="4a059a3ca1f29e0945b132c4a8536b627ce74acbf2a177ec7cf24872c4ff04bd",
             density="a2fb722cc10d877a87f4db53691f5f83e904c5d801000e698a8c011c9fc2a2e7",
             totals=dict(scored=30169, exact=29952, hold=23976, withdrawn=9476, positive=15188, matched=14995),
             retained=20160, misses=533, panels=("3I", "3J"), prior=700, inputs=54145, scenes=678, sets=36),
    17: dict(kit="5562c9c2ca6628d755bc8b48d14d32131c84e46bd7961edd53924840a5d97036",
             density="a2fb722cc10d877a87f4db53691f5f83e904c5d801000e698a8c011c9fc2a2e7",
             totals=dict(scored=36055, exact=35824, hold=25836, withdrawn=13783, positive=16296, matched=16089),
             retained=22400, misses=589, panels=("3M", "3N"), prior=701, inputs=61891, scenes=765, sets=40),
    16: dict(kit="2dc30e7e19f2c071750587317f58b1e3d830997ef4395953aaecd51a3d445ff2",
             density="a2fb722cc10d877a87f4db53691f5f83e904c5d801000e698a8c011c9fc2a2e7",
             totals=dict(scored=31134, exact=30904, hold=24457, withdrawn=9624, positive=15745, matched=15539),
             retained=21280, misses=576, panels=("3K", "3L"), prior=691, inputs=55591, scenes=705, sets=38),
}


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
    if version >= 13:
        components(data, receipt["kit"])
        expected = RESULTS[version]
        density(load(data, "density"), expected["kit"], expected["density"])
        past = comparison["jobs"]["port"]["results"]

        def count(key):
            return sum(row.get(key, 0) for row in past.values())

        for key, value in expected["totals"].items():
            expect(count(key) == value, "wrong total for " + key)
        expect(count("withdrawn") == count("withdrawals") and
               not any(count(k) for k in ("unsolicited", "wrongPair", "violated")), "panel safety")
        expect(sum(row["retained"] for row in replay) == expected["retained"] and
               sum(row["missedRetained"] for row in replay) == expected["misses"], "target retention")
        expect(sum(past[key]["exact"] for key in expected["panels"]) == expected["prior"], "prior panel replay")
        expect(comparison["inputs"] == expected["inputs"] and comparison["scenes"] == expected["scenes"]
               and len(comparison["jobs"]["omission"]["results"]) == expected["sets"], "incomplete comparison")
    return gone


def density(report, kit, script_pin):
    expect(report["format"] == "gamecue.density.v1" and report["kit"] == kit
           and report["script"] == script_pin, "unrecognized density run")
    expect(report["cases"] == 94 and report["frames"] == 48 and report["perSchedule"] == 752
           and tuple(report["modes"]) == SCHEDULES and set(report["hosts"]) == set(HOSTS),
           "incomplete scene-size panel")
    expect(len({record["decisionDigest"] for record in report["hosts"].values()}) == 1,
           "denser scenes changed cross-host parity")
    summaries = {}
    for host, record in report["hosts"].items():
        freq = record["frequency"]
        expect(type(freq) == int and freq > 0 and set(record["levels"]) == {"4", "16", "64", "128"},
               "wrong timer or scene sizes")
        summaries[host] = []
        for size in (4, 16, 64, 128):
            level = record["levels"][str(size)]
            ticks = level["ticks"]
            expect(len(ticks) == 188 and all(type(t) == int and t >= 0 for t in ticks),
                   "missing passive measurements")
            ordered = sorted(ticks)
            times = {"firstUs": round(1e6 * ticks[0] / freq, 4)}
            for q in (50, 95, 99, 100):
                times[f"p{q}Us"] = round(1e6 * ordered[math.ceil(188 * q / 100) - 1] / freq, 4)
            expect(times == level["times"], "wrong passive percentiles")
            summaries[host].append(times["p95Us"])
            expect(level["pairs"] == 40 and level["withheld"] == 148, "component decision drift")
        expect(record["matched"] == 752 and all(record["checks"].values()) and
               all(record[k] == [] for k in ("different", "failedChecks", "failures",
                                              "unsafeProposals", "orderChanges")), host)
        for mode in SCHEDULES:
            allowed = 160 if mode in ("all", "lost_ack") else 0
            expect(record["schedules"][mode] == dict(duplicates=0, gateErrors=0, unintended=0,
                                                     withoutAuthority=0, writes=allowed), mode)
    expect(report["passed"] is True, "density checks failed")
    print("4 / 16 / 64 / 128 visible objects. Local P95 in microseconds", summaries)


def components(data, kit):
    sheet = load(data, "parts")
    expect(sheet["format"] == "gamecue.components.v1" and sheet["kit"] == kit and
           sheet["passed"] is True and sheet["cases"] == 94 and sheet["checksPerSchedule"] == 188,
           "wrong component test")
    expect(sheet["source"] == "afb3a6d4b586fd1b0cfb10bd91ba8c025060042ebb0922fed378e7cf80385b8c" and
           sheet["tool"] == "9ab1f65a87323663ebbff79659510a9c2cb476ffede1e885d43f55c27085da33", "different part names or test program")
    schedules = ["passive", "all", "after", "late_deny", "replace", "lost_ack"]
    expect(set(sheet["hosts"]) == set(HOSTS) and sheet["schedules"] == schedules, "missing replay")
    expected = dict(held=74, matched=94, n=94, previewed=20, stopped=0)
    for host, record in sheet["hosts"].items():
        expect(record["matched"] == 188 and record["counts"] == dict(command=expected, reversed=expected)
               and record["decisionDigest"] == sheet["hosts"]["dotnet"]["decisionDigest"]
               and all(record[k] == [] for k in ("different", "failedChecks", "failures",
                                                 "orderChanges", "unsafeProposals"))
               and record["checks"] == dict.fromkeys(("allPairs", "noUnwantedProposal", "orderInvariant",
                                                      "hostParity", "hostGates"), True), host)
        for mode in schedules:
            allowed = 40 if mode in ("all", "lost_ack") else 0
            expect(record["schedules"][mode] == dict(duplicates=0, gateErrors=0, unintended=0,
                                                     withoutAuthority=0, writes=allowed),
                   host + " component writes on " + mode)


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


def density_chart(series, zh):
    """P95 response time only. The input set is fixed across all columns."""
    text = ("物体越多，选对目标要花多久？" if zh else "How long does a selection take as the scene fills up?")
    subtitle = ("原句和权限相同，每个场景规模测 188 次。虚线标出 1 毫秒。" if zh else
                "Same prompts and permissions. 188 reads at each size. Dashes mark 1 ms.")
    words = ("横轴为可感知物体数，纵轴为本地读取 P95（毫秒）" if zh else
             "Visible objects on the horizontal axis. Local P95 in milliseconds on the vertical axis.")
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="980" height="466" viewBox="0 0 980 466" role="img">',
           f'<title>{text}</title><desc>{words}</desc>',
           '<rect width="980" height="466" fill="#f9f8f3"/>',
           '<g font-family="Segoe UI, Noto Sans CJK SC, sans-serif" fill="#112f38">']
    def write(x, y, label, size=16, fill="#112f38", align="start", weight=500):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" '
                   f'text-anchor="{align}" font-weight="{weight}">{label}</text>')
    write(32, 44, text, 27, weight=680)
    write(32, 76, subtitle, 17, "#385867")
    palette = ("#486580", "#007263", "#ae491f")
    for i, name in enumerate(NAMES):
        x = (103, 265, 434)[i]
        svg.append(f'<rect x="{x}" y="100" width="16" height="16" fill="{palette[i]}"/>')
        write(x + 23, 114, name)
    write(954, 114, "P95  /  ms", 16, "#385867", "end")
    top = max(1.25, max(max(items) for items in series.values()) * 0.0012)
    top = math.ceil(top * 4) / 4
    axis = 377
    height = 220
    for j in (0, 1, 2):
        value = top * j / 2
        y = axis - height * j / 2
        if abs(value - 1) < top * 0.11:
            continue
        svg.append(f'<path d="M85 {y}H946" stroke="#cddbd9"/>')
        write(70, y + 5, f"{value:.2f}", 15, "#385867", "end")
    for point, size in enumerate((4, 16, 64, 128)):
        center = 187 + 215 * point
        for i, host in enumerate(HOSTS):
            x = center + 63 * (i-1)
            v = series[host][point] / 1000
            h = height * v / top
            svg.append(f'<rect x="{x-20}" y="{axis-h:.1f}" width="40" height="{h:.1f}" fill="{palette[i]}"/>')
            write(x, round(axis - h - 9), f"{v:.3f}", 15, palette[i], "middle", 620)
        write(center, 407, f"{size}", 19, align="middle", weight=680)
    target = axis - height / top
    svg.append(f'<path d="M85 {target:.2f}H946" stroke="#112f38" stroke-dasharray="5 5"/>')
    write(70, target+5, "1 ms", 15, "#112f38", "end", 680)
    write(490, 445, words, 16, "#385867", "middle")
    return "\n".join([*svg, "</g>", "</svg>", ""])


def check_launches(version, pin):
    """The supplementary replay cannot replace the original score."""
    import runpy
    d = HERE / f"launch{version}"
    initial = load(HERE / f"proof{version}", "field")
    expect(sha256((d / "first.json").read_bytes()).hexdigest() == initial["capture"],
           "Original 32-turn capture differs")
    expect(sha256((d / "later.json").read_bytes()).hexdigest() ==
           pin, "Changed launch replay")
    timings = runpy.run_path(str(d / "compare.py"))["verify"]()
    for host, pair in timings.items():
        expect(pair[0] == initial["hosts"][host]["time"]["p95Us"], "First launch timing")
    print("Rechecked both 32-input launches", timings)


def check_plain_control():
    """Only the nonindexed managed control changed before the trial."""
    root = HERE / "control16"
    raw_before = (root / "original.json").read_bytes()
    expect(sha256(raw_before).hexdigest() ==
           "b6b70b0c445fd6da3cc21356b8ff1a72d35694ae854cc43157febd8a4d8a9d58", "wrong preflight lock")
    before = json.loads(raw_before)
    after = json.loads((HERE / "transfer/3mn/freeze.json").read_bytes())
    expect(before["files"]["reader"] == after["files"]["reader"] and
           before["files"]["base"] == after["files"]["base"], "changed production reader")
    inputs = "round3/mn/deny.json"
    expect(before["source"][inputs] == after["source"][inputs], "changed exclusions")
    for record, name, key in [(before, "assembly-original.py", "layer.py"),
                              (after, "assembly-revised.py", "layer.py"),
                              (after, "uncached.py", "uncached.py")]:
        expect(sha256((root / name).read_bytes()).hexdigest() == record["source"]["contour/" + key],
               "assembly source changed")
    original = before["files"]["prior_head"]
    updated = after["files"]["prior_head"]
    expect(set(original) == set(updated) and
           [k for k, v in original.items() if updated[k] != v] == ["CSharp/Runtime/Decision.cs"],
           "wrong control change")
    raw = (root / "failed.json").read_bytes()
    expect(sha256(raw).hexdigest() == "fc32d5ec1c8f8d30354275778dc527ca3da93cdf5b10ae7f239961133399a0db", "preflight record changed")
    failed = json.loads(raw)
    final = json.loads((HERE / "proof16/contrast.json").read_bytes())
    expect(failed["stimuli"] == final["stimuli"] and
           failed["manifest"]["indexed"] == final["manifest"]["indexed"], "different preflight")
    for key in ("port", "omission"):
        old = failed["jobs"][key]["runs"]
        new = final["jobs"][key]["runs"]
        expected = {"dotnet/raw", "unity/raw"} if key == "port" else set()
        expect(set(old) == set(new) and {k for k in old if old[k] != new[k]} == expected and
               len(set(new.values())) == 1, "unexpected preflight differences")
    print("Confirmed the original control disagreement and unchanged candidate")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="rebuild the current timing charts")
    args = parser.parse_args()
    check_plain_control()
    check_launches(16, "b3e68ef6fd6b7e3dbdf149ccbb3b8e722421efb9f5bf301100a7bd9ac7833dfa")
    check_launches(17, "0df36e9835b3623c49a141035840374db132290f6db365a8434bd069d5122dce")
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
            if version >= 13:
                levels = load(data, "density")["hosts"]
                series = {h: [levels[h]["levels"][n]["times"]["p95Us"] for n in ("4", "16", "64", "128")]
                          for h in HOSTS}
                chart_path = path.with_name(path.name.replace("startup-", "density-"))
                plot = density_chart(series, lang == "zh").encode("utf-8")
                if args.write and version == TRIALS[-1][0]:
                    chart_path.write_bytes(plot)
                else:
                    expect(chart_path.read_bytes() == plot, "outdated density chart " + chart_path.name)


if __name__ == "__main__":
    main()
