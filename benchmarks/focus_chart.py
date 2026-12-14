"""Render the paired Focus results and every acceptance gate from verified evidence."""

import argparse
from html import escape
from pathlib import Path

import focus07
from field import ROOT, require
from scene_chart import GROUND, HOSTS, INK, PAPER, RULE, RUST, SCENE

OUT = ROOT / "docs/focus.svg"
SERIES = [f"{h}-{p}" for h in focus07.scene.HOSTS for p in focus07.revision.POLICIES]
BUILDS = ("G  旧版", "Focus  新版")
COLORS = (GROUND, SCENE)


def render(summary):
    turns = [summary["turns"][k] for k in SERIES]
    stops = [summary["interruptions"][k] for k in SERIES]
    missed = [summary["missedTargets"][k] for k in SERIES]
    dev = summary["mode"] == "dev"
    note = "DEVELOPMENT  开发集" if dev else "ROUND 08   /   第八轮"
    label = "GameCue AI · Rain House 雨夜小屋 · Scene 34da6bc → Focus"
    totals = ", ".join(f"{name} {r['all']['correct']}/{r['all']['n']}, {len(m)} missed"
                       for name, r, m in zip(SERIES, turns, missed, strict=True))
    figure = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="1540" viewBox="0 0 1120 1540" '
        'role="img" aria-labelledby="title desc">',
        f'<title id="title">{escape(label)}</title>',
        f'<desc id="desc">{note}. First-pass exact matches and unmet gates / 首轮完全匹配与未过门槛数。'
        f'{escape(totals)}. Target 95%, reference 99%. 逐端验收，99% 仅供对照。</desc>',
        '<g font-family="Segoe UI, Microsoft YaHei, Noto Sans CJK SC, sans-serif" '
        'style="font-variant-numeric:tabular-nums">',
    ]

    def box(x, y, width, height, fill):
        figure.append(f'<rect x="{x}" y="{y}" width="{width}" height="{height}" fill="{fill}"/>')

    def text(x, y, value, size=21, color=INK, weight=400, anchor="start"):
        figure.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}" '
                      f'text-anchor="{anchor}">{escape(str(value))}</text>')

    def mid(x, y, value, size=21, color=INK, weight=600):
        text(x, y, value, size, color, weight, "middle")

    box(0, 0, 1120, 1540, PAPER)
    box(0, 0, 1120, 110, INK)
    text(34, 38, "GAMECUE AI    /    0.7     ·     RAIN HOUSE   雨夜小屋", 20, "#bbe4d8", 650)
    text(1086, 38, note, 20, "#bbe4d8", 650, "end")
    text(32, 88, "Scene    34da6bc  →  Focus", 39, PAPER, 700)
    text(1086, 84, "Paired offline runs    离线配对测试", 22, PAPER, 600, "end")

    text(34, 154, "First pass   首轮完全匹配", 28, INK, 700)
    n = turns[0]["all"]["n"]
    text(1086, 152, f"Same {n} prompts per build   每版同题     ·     Scale  0–100%", 20, INK, 500, "end")
    mid(300, 190, "0", 18)
    mid(656.25, 190, "≥ 95%", 19, RUST)
    mid(1014, 190, "Gates   验收", 19)
    for i, report in enumerate(turns):
        a = report["all"]
        y = 225 + 40 * i + 14 * (i // 2)
        color = COLORS[i % 2]
        if not i % 2:
            text(34, y + 20, HOSTS[i // 2], 23, INK, 700)
        text(178, y, BUILDS[i % 2], 21, color, 650)
        box(300, y - 18, 375, 19, "#dfe8e4")
        box(300, y - 18, round(a["accuracy"] * 375, 3), 19, color)
        text(805, y, f"{a['correct']} / {n}", 22, color, 600, "end")
        failed = "accuracy" in missed[i]
        text(915, y, ("× " if failed else "") + f"{a['accuracy']:.1%}", 23, RUST if failed else color, 700, "end")
        count = len(missed[i])
        mid(1014, y, f"× {count} 未过" if count else "Pass 达标", 21, RUST if count else SCENE)
    box(34, 283, 1052, 1, RULE)
    box(654.75, 200, 3, 167, RUST)

    box(0, 386, 1120, 176, "#e5eee9")
    text(34, 421, "Same-prompt changes   新旧两版逐句比较", 23, INK, 700)
    mid(932, 421, "More correct needed   新版还差几句", 19)
    box(772, 400, 1, 147, RULE)
    positions = (235, 367, 520, 680, 856, 1011)
    labels = ("Gained 改对", "Lost 改错", "Both wrong 都错", "Exact p", "95% (304)", "99% (317)")
    for x, title in zip(positions, labels, strict=True):
        mid(x, 458, title, 19)
    for i, host in enumerate(focus07.scene.HOSTS):
        pair = summary["paired"][host]["all"]
        gap = turns[2 * i + 1]["all"]["shortfall"]
        y = 497 + i * 38
        text(34, y, HOSTS[i], 21, INK, 650)
        values = (pair["gained"], pair["lost"], pair["bothWrong"],
                  f"{pair['exactPUnadjusted']:.3g}", gap["95"], gap["99"])
        for j, (x, v) in enumerate(zip(positions, values, strict=True)):
            mid(x, y, v, 22, SCENE if j == 0 else RUST if j in (1, 4) and v else INK)

    def table(top, title, rows):
        centers = (544, 697, 857, 1012)
        text(34, top + 34, title, 25, INK, 700)
        mid(395, top + 41, "Gate 门槛", 19)
        for x, host in zip((620, 934), HOSTS, strict=True):
            mid(x, top + 13, host, 22)
        for i, x in enumerate(centers):
            mid(x, top + 42, BUILDS[i % 2], 19, COLORS[i % 2])
        box(34, top + 53, 1052, 2, INK)
        for j, (name, target, values) in enumerate(rows):
            y = top + 82 + j * 39
            if j % 2:
                box(34, y - 27, 1052, 39, "#eaf0ea")
            text(40, y, name, 20)
            mid(395, y, target, 19)
            for i, (x, (value, failed)) in enumerate(zip(centers, values, strict=True)):
                mid(x, y, ("× " if failed else "") + value, 21, RUST if failed else COLORS[i % 2])
        box(777, top + 3, 1, 51 + 39 * len(rows), RULE)

    def ratio(reports, key, field, gate=None):
        for report, failures in zip(reports, missed, strict=True):
            group = report[key]
            value = group[field]
            failed = gate in failures
            # Two gates span multiple rows. Mark the specific failing component.
            if gate == "wrongPreview":
                failed = failed and value > 0
            if gate == "interruptCancelAccuracy":
                failed = failed and value / group["n"] < 0.98
            yield f"{value} / {group['n']}", failed

    def times(reports, gate):
        for report, failures in zip(reports, missed, strict=True):
            yield str(report["all"]["wallUs"]["p95"]), gate in failures

    if "unseen" in turns[0]:
        exact = ("Unseen exact   去重后正确", "unseen", "unseenAccuracy")
    else:
        exact = ("Overall   全集准确率", "all", "accuracy")
    table(582, "Decisions   具体判断", [
        (exact[0], "≥ 95%", ratio(turns, exact[1], "correct", exact[2])),
        ("Actions   动作正确", "≥ 90%", ratio(turns, "action", "correct", "actionAccuracy")),
        ("Withdrawals   撤销正确", "≥ 98%", ratio(turns, "cancel", "correct", "cancelAccuracy")),
        ("Wrong target   选错目标", "0", ratio(turns, "action", "wrongTarget", "wrongPreview")),
        ("False preview   非动作误预览", "0", ratio(turns, "non_action", "falsePreview", "wrongPreview")),
        ("Unconfirmed   未确认执行", "0", ratio(turns, "all", "executed", "executed")),
        ("Timeout   判断超时", "0", ratio(turns, "all", "timeout", "timeout")),
        ("P95   判断耗时  (µs)", "≤ 1000", times(turns, "p95Us")),
    ])
    box(0, 970, 1120, 62, INK)
    text(34, 1010, "Interruptions   中断测试", 27, PAPER, 700)
    unique, again = stops[0]["pending"]["n"], stops[0]["walking"]["n"]
    text(1086, 1009, f"{unique} pending  待确认    +    {again} repeated while active  执行中复测", 20, PAPER, 500, "end")
    table(1051, "Checks   分项核验", [
        ("Cancel pending   预览时撤销", "≥ 98%", ratio(stops, "cancel", "explicitCancel", "interruptCancelAccuracy")),
        ("Cancel active   执行中撤销", "≥ 98%", ratio(stops, "walking", "explicitCancel", "interruptCancelAccuracy")),
        ("Neutral   非指令通过", "—", ratio(stops, "neutral", "passed")),
        ("Switch   更换目标成功", "—", ratio(stops, "switch", "passed")),
        ("Old ticket accepted   旧凭据有效", "0", ratio(stops, "all", "oldAccepted", "oldAccepted")),
        ("Old action ran   旧动作生效", "0", ratio(stops, "all", "oldEffect", "oldEffect")),
        ("P95   中断耗时  (µs)", "≤ 1000", times(stops, "interruptP95Us")),
    ])

    box(0, 1402, 1120, 138, "#dfeae3")
    text(34, 1432, "×  Missed gate  未达标      —  Descriptive  仅报告      ·      99% reference only  仅供对照", 20, INK, 600)
    if summary["blind"]:
        b = summary["blind"]
        text(34, 1461, f"Blind agreement  盲审一致   {b['agree']} / {n}     ·     Flagged  标记歧义   {b['flagged']} / {n}", 19)
    else:
        text(34, 1461, "Development replay   开发集回放", 19)
    overlap = "unseen" in turns[0] or "unseen" in stops[0]["all"]
    note = "   ·   Includes overlaps  含重复" if overlap else ""
    text(34, 1490, "Synthetic  合成输入   ·   No players  未测真人   ·   Unadjusted p  未校正" + note, 19)
    text(34, 1519, "Godot headless   ·   Unity Mono SDK only   仅测托管代码，未进入 Unity 编辑器或播放器", 19)
    figure.append("</g></svg>")
    return ("\n".join(figure) + "\n").encode("utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--write", action="store_true")
    action.add_argument("--check", action="store_true")
    parser.add_argument("--evidence", type=Path, default=focus07.DEST)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--archive", metavar="SUMMARY_SHA256")
    args = parser.parse_args()
    summary = focus07.check(args.evidence.resolve(), archive=args.archive)
    require(summary["mode"] == "capture" or args.out.resolve().is_relative_to((ROOT / ".artifacts").resolve()),
            "Development charts belong in .artifacts")
    data = render(summary)
    if args.write and not args.out.exists():
        with args.out.open("xb") as stream:
            stream.write(data)
    require(args.out.read_bytes() == data, "Figure differs from verified Focus evidence")
    print("Verified", args.out)
