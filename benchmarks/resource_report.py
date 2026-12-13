"""Verify the two CPU sweeps and CUDA fits, then draw the offline resource chart."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
ARCHIVE = HERE / "results/2026-12-13-specialists/resources"
sys.path.insert(0, str(HERE))
import gpu_budget
import limits


def require(condition, message):
    if not condition:
        raise ValueError(message)


def rows(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def cpu(version):
    folder = ARCHIVE / version
    result = limits.report(folder)
    require(result == json.loads((folder / "limits.json").read_bytes()), f"Stale {version} CPU summary.")
    header, *runs = rows(folder / "limits.jsonl")
    # Match the exact UTF-8 serialization of limits.prepare, including case order.
    requests = [req for _, _, _, req in limits.cases()]
    encoded = (json.dumps(requests, ensure_ascii=False, indent=2) + "\n").encode()
    require(header["dataset"] == hashlib.sha256(encoded).hexdigest(), "CPU inputs changed.")
    records, totals = {}, Counter()
    for run, values in zip(runs, result["records"], strict=True):
        job = run["job"]
        mask, siblings = job["affinityMask"], job["coreMasks"]
        require(len(siblings) == job["physicalCores"] and len(job["logicalIds"]) == job["cores"]
                and sum(1 << n for n in job["logicalIds"]) == mask
                and sum(bool(mask & m) for m in siblings) == job["cores"], "Invalid CPU binding.")
        require(job["wallUs"] > 0 and job["cpuUs"] == job["userUs"] + job["kernelUs"]
                and job["dutyCores"] == round(job["cpuUs"] / job["wallUs"], 6)
                and job["capCores"] == job["cpuRate"] * job["logicalCpus"] / 10000, "Invalid CPU accounting.")
        records[values["targetCores"], values["threads"]] = (values["fresh"], job["dutyCores"])
        for phase in ("fresh", "repeat"):
            s = values[phase]
            require(s["guide"] + s["answers"] == s["correct"] == 104 - s["missed"] - s["wrongActive"],
                    "Outcome totals disagree.")
            totals.update({k: s[k] for k in ("correct", "budget", "timeouts", "errors", "lateActive", "wrongMove")})
        totals["calls"] += len(run["results"])
    return header, records, totals


def compare():
    before, old, a = cpu("baseline")
    after, new, b = cpu("current")
    # Compare archived sources, without tying a historical report to a moving checkout.
    policy = "frame_policy.gd"
    require(before["sources"].pop(policy) != after["sources"].pop(policy) and before == after,
            "Expected only a frame-policy change between CPU captures.")
    require(old.keys() == new.keys() and a["calls"] == b["calls"] == 2080, "Missing CPU runs.")
    gpu = gpu_budget.report(ARCHIVE)
    require(gpu == json.loads((ARCHIVE / "gpu.json").read_bytes()), "Stale CUDA summary.")
    require(gpu["modelSha256"] == before["models"][0] and gpu["uniqueHeads"] == gpu["uniqueMetrics"] == 1,
            "Different encoder, trained heads or metrics.")
    _, *fits = rows(ARCHIVE / "gpu.jsonl")
    for r in gpu["records"]:
        r["maxMs"] = max(t["wallNs"] for t in fits if 1 / t["divisor"] == r["targetDuty"]) / 1e6
    return old, new, a, b, gpu


def chart(old, new, a, b, gpu):
    svg = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", viewBox="0 0 1120 1078", role="img")
    ET.SubElement(svg, "title").text = "North Bay Ferry · CPU and CUDA budgets / 渡口场景资源实测"
    ET.SubElement(svg, "desc").text = (
        "Correct decisions out of 104 at five CPU limits, with one and two encoder threads. "
        "Training time and measured pacing for four CUDA schedules. "
        "上半图对比两版首轮命中数，下半图记录四档训练节奏与耗时。")
    ET.SubElement(svg, "style").text = """
    svg{color:#103936;font:17px 'Segoe UI','Microsoft YaHei',sans-serif}
    .paper{fill:#faf9f3} text{fill:currentColor;font-variant-numeric:tabular-nums}
    .title{font-size:26px;font-weight:650}.section{font-size:21px;font-weight:650}
    .small{font-size:15px;fill:#44625f}.bold{font-weight:650}.alert{fill:#ac3627;font-weight:600}
    .rule{stroke:#b2c3bd}.track{fill:#e1e8e2}.old{fill:#657d84}.now{fill:#176e62}
    .fit{fill:#b67a22}.tick{stroke:#5f431a;stroke-width:2}
    @media(prefers-color-scheme:dark){svg{color:#f2efe5}.paper{fill:#102a2a}.small{fill:#c3d8d1}
    .rule{stroke:#597770}.track{fill:#294f4f}.old{fill:#97adb7}.now{fill:#52bfa7}
    .alert{fill:#ff9078}.fit{fill:#dfad55}.tick{stroke:#fff0ce}}
    """

    def text(x, y, value, style="", anchor="start"):
        ET.SubElement(svg, "text", x=str(x), y=str(y), **{"class": style, "text-anchor": anchor}).text = str(value)

    def box(x, y, width, height, style):
        ET.SubElement(svg, "rect", x=str(x), y=str(y), width=f"{width:.2f}", height=str(height), **{"class": style})

    def line(y):
        ET.SubElement(svg, "line", x1="28", x2="1092", y1=str(y), y2=str(y), **{"class": "rule"})

    def headings(y, entries):
        for x, en, zh in entries:
            text(x, y, en, "small", "end")
            text(x, y + 22, zh, "small", "end")

    box(0, 0, 1120, 1078, "paper")
    text(28, 43, "North Bay Ferry    /    渡口场景资源实测", "title")
    text(1092, 41, "GAMECUE AI     ·     WINDOWS x64     ·     2026-12-13", "small", "end")
    text(28, 77, "01    CPU     Game + AI   /   游戏与 AI 共用配额", "section")
    text(1092, 76, "Godot 4.8   ·   Fast   ·   60 FPS cap   ·   34 ms deadline", "small", "end")
    line(96)
    box(28, 120, 22, 7, "old")
    text(59, 129, "Before  改前", "small")
    box(192, 120, 22, 7, "now")
    text(223, 129, "After  改后", "small")
    text(1092, 129, "104 first calls per row. Only the correct counts compare builds.", "small", "end")
    text(28, 158, "每行 104 次首测。仅命中数对比新旧版本，其余列均为改后数据。实占按整个进程树的 CPU 时间计算。", "small")
    headings(199, [(75, "Cap", "配额"), (154, "Threads", "线程"), (433, "Before", "改前"),
                   (499, "After", "改后"), (598, "CPU used", "实占核"), (674, "Miss", "遗漏"),
                   (753, "Wrong", "答错"), (841, "Timeout", "超时"), (923, "Backend", "后端错"),
                   (1003, "P95 ms", "P95 毫秒"), (1092, "Max ms", "峰值毫秒")])
    text(277, 199, "Correct out of 104", "small", "middle")
    text(277, 221, "命中数  /  104", "small", "middle")
    line(236)
    for i, key in enumerate(sorted(new, key=lambda k: (-k[0], k[1]))):
        cap, threads = key
        previous, _ = old[key]
        current, duty = new[key]
        y = 265 + 34 * i + 8 * (i // 2)
        if i and i % 2 == 0:
            line(y - 26)
        text(75, y, f"{cap:g}", "bold", "end")
        text(154, y, threads, "", "end")
        for dy, color, data in ((-15, "old", previous), (-5, "now", current)):
            box(185, y + dy, 184, 7, "track")
            box(185, y + dy, 184 * data["correct"] / 104, 7, color)
        text(433, y, previous["correct"], "", "end")
        text(499, y, current["correct"], "bold", "end")
        text(598, y, f"{duty:.3f}", "", "end")
        for x, field in ((674, "missed"), (753, "wrongActive"), (841, "timeouts"), (923, "errors")):
            value = current[field]
            text(x, y, value, "alert" if field in ("timeouts", "errors") and value else "", "end")
        for x, field in ((1003, "p95Us"), (1092, "maxUs")):
            ms = current[field] / 1000
            text(x, y, f"{ms:.2f}", "alert" if ms >= limits.BUDGET else "", "end")
    line(621)
    for y, labels in ((650, ("2,080 calls per build, incl. repeats", "Skips", "Timeouts", "Backend errors", "Late active")),
                      (675, ("每版含复测 2,080 次", "跳过", "超时", "后端错误", "逾期有效回复"))):
        text(28, y, labels[0], "small")
        for x, label, k in zip((313, 477, 662, 903), labels[1:], ("budget", "timeouts", "errors", "lateActive")):
            text(x, y, f"{label}  {a[k]} → {b[k]}", "small")
    line(698)
    text(28, 735, "02    CUDA     Classifier training   /   分类器训练", "section")
    text(1092, 734, f"{gpu['gpu']}   ·   6 heads   ·   3 fits per setting   /   每档 3 次", "small", "end")
    headings(772, [(92, "Target", "目标"), (203, "Duty", "实测占空比"), (373, "Peak / limit MiB", "保留峰值 / 上限"),
                   (505, "Events ms", "事件毫秒"), (958, "Median ms", "中位毫秒"), (1092, "Max ms", "峰值毫秒")])
    text(701, 772, "Fit time    ·    0 – 2.5 s", "small", "middle")
    text(701, 794, "训练总耗时  ·  中位数与最慢值", "small", "middle")
    line(810)
    for i, r in enumerate(gpu["records"]):
        y = 842 + 41 * i
        text(92, y, f"{100 * r['targetDuty']:g}%", "bold", "end")
        text(203, y, f"{100 * r['measuredDuty']:.2f}%", "", "end")
        text(373, y, f"{r['peakReserved'] / 2**20:g} / {r['allocatorMiB']}", "", "end")
        text(505, y, f"{r['eventsMs']:.1f}", "", "end")
        box(548, y - 13, 306, 14, "track")
        box(548, y - 13, 306 * r["totalMs"] / 2500, 14, "fit")
        x = f"{548 + 306 * r['maxMs'] / 2500:.2f}"
        ET.SubElement(svg, "line", x1=x, x2=x, y1=str(y - 17), y2=str(y + 5), **{"class": "tick"})
        text(958, y, f"{r['totalMs']:.1f}", "bold", "end")
        text(1092, y, f"{r['maxMs']:.1f}", "", "end")
    line(986)
    text(28, 1018, "Duty measures work time divided by work plus pauses. All 12 fits produced identical heads and metrics hashes.", "small")
    text(28, 1046, "占空比按工作时段占比计算，未切分显卡。12 次训练的分类器和指标散列一致。显存上限仅约束 PyTorch 分配器。", "small")
    return ET.tostring(svg, encoding="unicode") + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify saved summaries and chart without rewriting")
    args = parser.parse_args()
    data = compare()
    svg = chart(*data).encode()
    path = ARCHIVE / "resources.svg"
    if args.check:
        require(path.read_bytes() == svg, "Stale resource chart.")
    else:
        path.write_bytes(svg)
    print("Verified 4,160 CPU requests and 12 CUDA fits.")
    for name, stats in zip(("baseline", "current"), data[2:4]):
        print(name, dict(stats))


if __name__ == "__main__":
    main()
