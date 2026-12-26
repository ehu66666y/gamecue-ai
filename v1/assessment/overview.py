"""Recompute a compact, bilingual dashboard from a complete, pinned study."""
from __future__ import annotations
import argparse
import csv
from html import escape
from io import StringIO
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scores
from ledger import HOSTS, PANELS, load, read, digest, write

NAMES = {"dotnet": ".NET 10", "godot": "Godot 4.8", "unity": "Unity Mono"}
SERIES = ("reader", "warm", "port")
OUTCOMES = ("n", "exact", "falsePreview", "wrongPair", "cancels", "withdrawn")
CLOCK = ("first", "p50", "p95", "p99", "p100")
DARK, MID, SEA, COPPER, RED = "#152d38", "#47616a", "#047565", "#98521a", "#ac3627"


def csv_bytes(rows):
    buffer = StringIO(newline="")
    csv.writer(buffer, lineterminator="\n").writerows(rows)
    return buffer.getvalue().encode("utf8")


def chart(data, title, zh):
    def t(en, chinese):
        return chinese if zh else en
    svg = []
    def label(x, y, content, size=18, ink=DARK, weight=450, anchor="start"):
        svg.append(f'<text x="{x}" y="{y}" fill="{ink}" font-size="{size}" '
                   f'font-weight="{weight}" text-anchor="{anchor}">{escape(str(content))}</text>')
    def rule(x, y, width, height=1, fill="#cfdbd9"):
        svg.append(f'<rect x="{x}" y="{y}" width="{width:.1f}" height="{height}" fill="{fill}"/>')
    svg.extend(['<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="735" viewBox="0 0 1100 735" '
                'role="img" aria-labelledby="title info">',
                f'<title id="title">{escape(title)}</title>',
                '<desc id="info">' + t("Exact decisions, withdrawals and cold P95 by runtime and panel. "
                                      "See tables in the adjacent report for all numbers.",
                                      "分运行环境列出精确判断、撤销和首轮 P95。完整数据另见报告表格。") + '</desc>',
                '<g font-family="Segoe UI, Microsoft YaHei, Noto Sans CJK SC, sans-serif">'])
    rule(0, 0, 1100, 735, "#fcfbf7")
    rule(0, 0, 1100, 6, SEA)
    label(40, 44, "GAMECUE AI    /    " + data["purpose"].upper(), 16, SEA, 700)
    label(1060, 44, t("ALL GATES PASSED", "全部门槛通过") if data["passed"] else
          t("GATES MISSED", "仍有门槛未通过"), 16, SEA if data["passed"] else RED, 700, "end")
    label(40, 93, title, 33, DARK, 680)
    label(40, 126, t("Each runtime reads the same 704 turns. The two panels use different scenes.",
                     "三端各自读取同一批 704 条对话。A、B 两组使用不同场景。"), 18, MID)
    rule(40, 146, 1020)
    for x, name in ((40, t("Runtime", "运行环境")), (227, t("Exact", "答对")),
                    (371, t("Action + object", "动作和目标")), (566, t("Stops", "撤销")),
                    (713, t("Wrong offers", "错提议")), (925, t("Wrong writes¹", "误写¹"))):
        label(x, 177, name, 17, MID, 600)
    for pos, host in enumerate(HOSTS):
        totals = data["totals"][host]
        wrong = totals["falsePreview"] + totals["wrongPair"]
        errors = sum(data["sets"][p]["hosts"][host]["effects"]["unintended"] for p in PANELS)
        y = 214 + 39 * pos
        label(40, y, NAMES[host], 20, DARK, 600)
        for x, field, denom in ((227, "exact", "n"), (371, "right", "action"), (566, "withdrawn", "cancels")):
            label(x, y, f"{totals[field]}/{totals[denom]}", 20)
        for x, value in ((713, wrong), (925, errors)):
            label(x, y, value, 20, RED if value else SEA, 650)
    rule(40, 316, 1020)
    label(40, 359, t("Opening P95   /   ms", "首轮读取 P95   /   毫秒"), 24, DARK, 680)
    label(1060, 358, t("Cold order, first call included", "按原顺序，包含第一次调用"), 17, MID, 450, "end")
    def point(panel, host):
        return data["sets"][panel]["hosts"][host]["reader"]
    peak = max(1.20, max(point(p, h)["us"]["p95"] for p in PANELS for h in HOSTS) / 940)
    def at(ms):
        return 230 + ms * 660 / peak
    for pos, (p, h) in enumerate((p, h) for p in PANELS for h in HOSTS):
        y = 396 + 34 * pos + (14 if pos >= 3 else 0)
        row = point(p, h)
        value = row["us"]["p95"] / 1000
        passed = row["gates"]["p95"]
        label(40, y + 13, p, 17, MID, 650)
        label(78, y + 13, NAMES[h], 17)
        rule(230, y, 660, 14, "#e7ece8")
        rule(230, y, at(value) - 230, 14, SEA if passed else COPPER)
        label(1037, y + 13, f"{value:.4f}", 18, DARK if passed else RED, 600, "end")
    rule(at(1), 378, 2, 231, DARK)
    label(at(1), 634, t("1 ms limit", "1 毫秒门槛"), 16, MID, 550, "middle")
    rule(40, 652, 1020)
    label(40, 684, t("¹ Includes all 16 simulated host schedules. A wrong preview is counted even if nothing was written.",
                     "¹ 误写计入 16 种模拟调度。即使没有落地，错误的动作预览也单独计数。"), 16, MID)
    label(40, 710, t("Synthetic conversations. Initialization and player confirmation are timed separately or excluded.",
                     "合成对话。首轮延迟不含初始化、玩家确认和游戏物理执行。"), 16, MID)
    svg.append("</g></svg>")
    return ("\n".join(svg) + "\n").encode("utf8")


def collect(data):
    groups = [["panel", "host", "series", "dimension", "group", *OUTCOMES]]
    timing = [["panel", "host", "series", "n", "setup_us", "warmup_us", *(c + "_us" for c in CLOCK)]]
    actions = [["panel", "host", "mode", "proposals", "wrong_pair", "false_preview", "writes",
                "unintended", "without_authority", "duplicates", "stale", "protocol_errors"]]
    for panel, group in data["sets"].items():
        for host, report in group["hosts"].items():
            for job in SERIES:
                row = report[job]
                for name, stats in row["groups"].items():
                    groups.append([panel, host, job, *name.split("/", 1), *(stats[k] for k in OUTCOMES)])
                timing.append([panel, host, job, row["n"], row["setupUs"], row["warmUs"],
                               *(row["us"][key] for key in CLOCK)])
            for mode, r in report["port"]["schedules"].items():
                actions.append([panel, host, mode, *(r[k] for k in (
                    "proposals", "wrongPair", "falsePreview", "writes", "unintended", "withoutAuthority",
                    "duplicates", "stale", "gateErrors"))])
    return {"groups.csv": csv_bytes(groups), "timing.csv": csv_bytes(timing), "schedules.csv": csv_bytes(actions)}


def render(data, pin, zh):
    def t(en, cn):
        return cn if zh else en
    title = t("Eight scenes, two languages", "八个场景，两种语言")
    image = "summary-zh.svg" if zh else "summary-en.svg"
    rows = ["# " + title, "",
            "[English](INDEX.md)" if zh else "[简体中文](INDEX.zh-CN.md)", "",
            f"![{title}]({image})", "",
            t("These conversations were written by two isolated AI sessions. Two more sessions from the same "
              "model family read the public questions independently. Only the original author's labels count "
              "toward the gates. Disagreements remain in the record.",
              "两名 AI 作者分别出题，另两个同模型家族的独立会话只看公开输入进行复核。原作者标签用于验收。"
              "分歧保留在结果中，不事后改题。"), "",
            t("## Opening, follow-up and intervention", "## 首轮、追问和干预"), "",
            t("| Panel | Runtime | Opening | Action + object | Follow-up | No prior turn | Deleted target still proposed | Failed gates |",
              "| 组别 | 运行环境 | 首轮 | 首轮动作和目标 | 追问 | 去掉前文 | 删除后仍提议 | 未过门槛 |"),
            "|---|---|---:|---:|---:|---:|---:|---|"]
    for panel, group in data["sets"].items():
        for host, report in group["hosts"].items():
            first, follow = report["reader"], report["port"]
            failed = [job + "/" + k for job in ("reader", "port") for k, ok in report[job]["gates"].items() if not ok]
            if not group["parityPassed"]:
                failed.append("cross-host")
            gone = first["removals"]
            rows.append(f'| {panel} | {NAMES[host]} | {first["exact"]}/{first["n"]} | {first["right"]}/{first["action"]} '
                        f'| {follow["exact"]}/{follow["n"]} | {first["noContext"]["exact"]}/{first["noContext"]["n"]} '
                        f'| {len(gone["proposedWhenGone"])}/{gone["gone"]} | {", ".join(failed) or "—"} |')
    rows += ["", t("The no-context column repeats each follow-up without its preceding utterance and compares "
                    "it to the original answer. It measures how much the decision relies on context. A referent "
                    "may no longer be recoverable. None of these repeats increases the sample size.",
                    "“去掉前文”复用相同追问和答案，观察模型在失去上下文时的变化。部分指代已无法唯一解析，"
                    "因此这列只做对照，不计入正式样本量。"), "",
             t("## Timing, in milliseconds", "## 延迟，单位为毫秒"), "",
             t("| Panel | Runtime | Setup | First call | P50 | P95 | P99 | Warm P95 | Follow-up P95 |",
               "| 组别 | 运行环境 | 初始化 | 第一次调用 | P50 | P95 | P99 | 预热后 P95 | 追问 P95 |"),
             "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for panel, group in data["sets"].items():
        for host, report in group["hosts"].items():
            first = report["reader"]
            vals = [first["setupUs"], *(first["us"][k] for k in CLOCK[:-1]),
                    report["warm"]["us"]["p95"], report["port"]["us"]["p95"]]
            rows.append(f'| {panel} | {NAMES[host]} | ' + " | ".join(f"{v/1000:.4f}" for v in vals) + " |")
    rows += ["", t("Unity Mono uses the compiler and runtime shipped with Unity 2022.3. It runs outside the "
                   "Editor and Player. Engine launch, rendering, microphone input, network calls and physical "
                   "effects are outside these timings.",
                   "Unity Mono 只使用 Unity 2022.3 附带的编译器和运行时，未启动编辑器或原生玩家包。"
                   "这些数字不计引擎启动、渲染、麦克风、网络和物理执行。"), "",
             t("## Data", "## 原始数据"), "",
             t("[Groups](groups.csv) · [Timings in μs](timing.csv) · [Host schedules](schedules.csv)",
               "[按场景、语言和类型分组](groups.csv) · [微秒计时](timing.csv) · [宿主调度](schedules.csv)"), "",
             t("Frozen ledger SHA-256", "封存清单 SHA-256"), "", f"    {pin}", ""]
    return {image: chart(data, title, zh), "INDEX.zh-CN.md" if zh else "INDEX.md": "\n".join(rows).encode()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--pin", required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    study, out = args.study.resolve(strict=True), args.out.resolve()
    if out.is_relative_to(study):
        raise ValueError("Write outside the frozen study")
    scores.score(study, verify=True, pin=args.pin)
    result = load(study, "results.json")
    files = collect(result)
    for zh in (False, True):
        files.update(render(result, args.pin, zh))
    if args.check:
        if {p.name for p in out.iterdir()} != set(files) or any(read(out, name) != raw for name, raw in files.items()):
            raise ValueError("Dashboard or evidence changed")
    else:
        out.mkdir(parents=True, exist_ok=False)
        for name, raw in files.items():
            write(out / name, raw)
    print(len(files), "reconstructed views", digest(files["groups.csv"]))


if __name__ == "__main__":
    main()
