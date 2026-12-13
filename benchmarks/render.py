"""Recreate the GitHub charts and summaries from the public, allowlisted measurements."""
import argparse
import csv
from collections import Counter
from html import escape
import json
from math import ceil
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "results/2026-12-13-windows-x64"
TIERS = ["offline", "intent", "generate"]
NAMES = ["Offline  纯离线", "Intent  语义", "Generate  生成"]
INK = "#15383A"
MUTED = "#456362"
GOOD = "#147367"
MISS = "#E4AE4C"
WRONG = "#B03E30"
RULE = "#CDDBD2"
BG = "#FBFAF4"


def rows(path):
    with path.open(encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def stats(values):
    data = sorted(int(value) for value in values)
    return dict(n=len(data), min=data[0], median=median(data), p95=data[ceil(.95 * len(data)) - 1], max=data[-1])


def timings(folder):
    info = json.loads((folder / "environment.json").read_text(encoding="utf-8"))
    runs = rows(folder / "runs.csv")
    events = rows(folder / "events.csv")
    pairs = info["pairs"]
    keys = {(str(i), tier, phase) for i in range(1, pairs + 1) for tier in TIERS for phase in ["first", "repeat"]}

    def key(row):
        return row["pair"], row["variant"], row["launch"]

    if set(map(key, runs)) != keys or len(runs) != len(keys) or len(events) != len(runs) * 14:
        raise ValueError("Incomplete launch pairs")
    if any(r["passed"] != "16" or r["wrong_actions"] != "0" or r["halted"] != "8" for r in runs):
        raise ValueError("A release check failed")
    groups = Counter((key(r), r["event"]) for r in events)
    if len(groups) != len(events) or set(map(key, events)) != keys:
        raise ValueError("Missing or duplicated event")
    result = {}
    for tier in TIERS:
        subset = [r for r in runs if r["variant"] == tier]
        metrics = {"zipBytes": info["variants"][tier]["zipBytes"]}
        for phase in ("first", "repeat"):
            metrics[phase] = stats(r["ready_ms"] for r in subset if r["launch"] == phase)
        for task in ("fare.zh.auto", "fare.en.auto", "move.pier", "bag.rain"):
            hits = [r for r in events if r["event"] == task and r["variant"] == tier and r["source"] == "model"]
            if len(hits) != (0 if tier == "offline" else 2 * pairs):
                raise ValueError("Unexpected model response count for " + task)
            metrics[task] = stats(r["elapsed_ms"] for r in hits) if hits else None
        result[tier] = metrics
    return result


def accuracy(folder):
    records = rows(folder / "commands.csv")
    suites = {"regression": 16, "additional": 48}
    if folder == DATA:
        suites["holdout"] = 30
    if len(records) != 2 * sum(suites.values()):
        raise ValueError("Incorrect number of commands")
    reference = {}
    for lang, suffix in (("en", ".en"), ("zh-CN", "")):
        checks = ROOT.parent / ("godot/data/edge/checks" + suffix + ".json")
        for case in json.loads(checks.read_text(encoding="utf-8"))["cases"]:
            reference["regression", lang, case["id"]] = case["expected"]
    for group, name in [("additional", "commands"), ("holdout", "holdout")]:
        if group in suites:
            for case in json.loads((ROOT / (name + ".json")).read_text(encoding="utf-8")):
                reference[group, case["language"], case["id"]] = case["expected"]
    output = {}
    for guard in ["0", "1"]:
        selection = [r for r in records if r["guard"] == guard]
        expected = {(r["suite"], r["language"], r["case_id"]): r["expected"] for r in selection}
        if reference != expected or len(selection) != len(expected):
            raise ValueError("Report differs from the frozen command lists")
        for suite, count in suites.items():
            cases = [r for r in selection if r["suite"] == suite]
            if len(cases) != count or any(r["actual"] not in ("wait", "pier", "shore") for r in cases):
                raise ValueError("Invalid decision")
            correct = sum(r["expected"] == r["actual"] for r in cases)
            missed = sum(r["expected"] != "wait" and r["actual"] == "wait" for r in cases)
            output[suite + ("_on" if guard == "1" else "_off")] = dict(
                n=count, correct=correct, missed=missed, wrong=count - correct - missed,
                stops=sum(r["reason"] == "halted" for r in cases))
    return output


class Chart:
    def __init__(self, h, title, description):
        self.parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="{h}" viewBox="0 0 1080 {h}" role="img" aria-labelledby="title desc">',
            f'<title id="title">{escape(title)}</title><desc id="desc">{escape(description)}</desc>',
            '<style>text{font-family:"Segoe UI","Microsoft YaHei","Noto Sans CJK SC",sans-serif;font-variant-numeric:tabular-nums}</style>']
        self.rect(0, 0, 1080, h, BG)
        self.text(38, 40, "GAMECUE AI     /     NORTH BAY FERRY      +      GODOT 4.8", 15, GOOD, bold=True)
        self.text(1042, 40, "WINDOWS x64     /     CPU     /     2026.12.13", 15, MUTED, "end")
        self.text(38, 89, title, 32, INK, bold=True)
        self.rule(111)

    def rect(self, x, y, w, h, color):
        if w:
            self.parts.append(f'<rect x="{x:.2f}" y="{y}" width="{w:.2f}" height="{h}" fill="{color}"/>')

    def text(self, x, y, text, size=19, color=INK, anchor="start", bold=False):
        self.parts.append(f'<text x="{x:.2f}" y="{y}" font-size="{size}" font-weight="{600 if bold else 400}" '
                          f'text-anchor="{anchor}" fill="{color}">{escape(str(text))}</text>')

    def rule(self, y):
        self.rect(38, y, 1004, 1, RULE)

    def svg(self):
        return "\n".join(self.parts + ["</svg>", ""])


def command_chart(data):
    before, after = data["baseline"]["commands"], data["current"]["commands"]
    series = [
        ("Original  初版", before["additional_on"]),
        ("Tuned  调整后", after["additional_on"]),
        ("New cases  新口令", after["holdout_on"]),
        ("Regression  回归样例", after["regression_on"])]
    c = Chart(536, "Did the guide choose correctly?    引路人选对了吗？",
              "Each row is 100% of one labeled set. Only the first two rows use the same cases. "
              "The last set consists of known release checks.")
    columns = [("Matched  正确", GOOD, 708), ("Missed  漏走", MISS, 840), ("Wrong  误走", WRONG, 966)]
    for label, color, x in columns:
        c.rect(x - 28, 131, 13, 13, color)
        c.text(x - 8, 144, label, 15)
    c.text(38, 145, "Same 48 commands   /   同一批调校口令", 18, MUTED)
    for i, (name, item) in enumerate(series):
        y = [180, 236, 330, 422][i]
        c.text(38, y + 7, name, 20, INK, bold=True)
        c.text(643, y + 7, "n = " + str(item["n"]), 17, MUTED, "end")
        x = 265
        for key, (_, color, col) in zip(["correct", "missed", "wrong"], columns):
            width = 300 * item[key] / item["n"]
            c.rect(x, y - 13, width, 26, color)
            x += width
            c.text(col + 21, y + 8, item[key], 24, INK, "middle", True)
    c.rule(265)
    c.text(38, 296, "Unseen during tuning   /   调整后另写的测试集", 18, MUTED)
    c.rule(358)
    c.text(38, 390, "Known examples   /   参与设计的发版检查", 18, MUTED)
    c.rule(456)
    c.text(38, 489, "Each row totals 100%. Missed means the guide stayed put. Wrong means it moved incorrectly.", 18, MUTED)
    c.text(38, 518, "按行归一化。漏走表示应当移动却停步。误走表示不该走却走了，或走错方向。", 18, MUTED)
    return c.svg()


def performance_chart(data):
    builds = data["current"]["timings"]
    c = Chart(575, "What ships and how fast it loads    包体与模型就绪时间",
              "Median time from scene ready to model ready in 12 paired launches per tier. "
              "No model is loaded in the offline configuration. ZIP size in decimal MB.")
    c.text(38, 147, "Compressed ZIP   /   压缩包大小", 20, INK, bold=True)
    c.text(527, 147, "Model ready   /   模型就绪中位数", 20, INK, bold=True)
    c.rect(531, 166, 13, 13, GOOD)
    c.text(554, 179, "First  首次", 16)
    c.rect(705, 166, 13, 13, "#4F6992")
    c.text(728, 179, "Cached  已缓存", 16)
    c.text(38, 179, "MB = 1,000,000 bytes", 16, MUTED)
    top = max(b["zipBytes"] for b in builds.values())
    slow = max(b[p]["median"] for b in builds.values() for p in ("first", "repeat"))
    for index, name in enumerate(TIERS):
        y = 221 + index * 76
        metrics = builds[name]
        c.text(38, y + 6, NAMES[index], 18, INK, bold=True)
        w = 194 * metrics["zipBytes"] / top
        c.rect(196, y - 10, w, 20, GOOD)
        c.text(402, y + 6, f'{metrics["zipBytes"]/1e6:.1f} MB', 17)
        if name == "offline":
            c.text(530, y + 6, "No model   /   无模型", 18, MUTED)
        else:
            for phase, off, color in (("first", -12, GOOD), ("repeat", 12, "#4F6992")):
                value = metrics[phase]["median"]
                w = value / slow * 380
                c.rect(531, y + off - 8, w, 16, color)
                c.text(543 + w, y + off + 6, f"{value:g} ms", 17)
        if index < 2:
            c.rule(y + 37)
    c.rule(415)
    c.text(38, 452, "12 fresh profiles per build   /   每档 12 个独立用户目录，分别首次和重复启动", 20, INK, bold=True)
    c.text(38, 490, "AMD Ryzen 9 9950X3D2   ·   4 inference threads   ·   Models prepared after the scene starts.", 18, MUTED)
    c.text(38, 526, "Timing excludes OS process launch. These are desktop CPU measurements.", 18, MUTED)
    c.text(38, 555, "只计场景启动后的模型准备时间，不含系统启动进程的耗时。未测手机。", 18, MUTED)
    return c.svg()


def main(check):
    summary = {}
    for label, folder in (("baseline", DATA / "baseline"), ("current", DATA)):
        summary[label] = {"timings": timings(folder), "commands": accuracy(folder)}
    files = {"summary.json": json.dumps(summary, indent=2) + "\n", "commands.svg": command_chart(summary),
             "performance.svg": performance_chart(summary)}
    for name, content in files.items():
        target = DATA / name
        if check:
            if target.read_text("utf-8") != content:
                raise ValueError("Stale output " + name)
        else:
            target.write_text(content, encoding="utf-8", newline="\n")
    print("Verified paired launches, event counts, case IDs, outcomes and both charts.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    main(parser.parse_args().check)
