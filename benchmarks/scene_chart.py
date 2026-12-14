"""Draw the first pass and interruption checks from the verified Scene evidence."""

import argparse
from html import escape
from pathlib import Path

import scene07
from field import ROOT, require

OUT = ROOT / "docs/scene.svg"
INK, PAPER, RULE = "#113b3c", "#faf9f2", "#bdcfca"
SCENE, GROUND, RUST = "#006a59", "#405e7b", "#9b371e"
HOSTS = ("Godot", "Unity Mono")
SERIES = [f"{h}-{p}" for h in scene07.HOSTS for p in scene07.POLICIES]


def render(summary):
    turns = [summary["turns"][name] for name in SERIES]
    stops = [summary["interruptions"][name] for name in SERIES]
    dev = summary["mode"] == "dev"
    note = "DEVELOPMENT   /   开发集" if dev else "ROUND 06   /   第六轮"
    overall = [f"{name} {t['all']['correct']}/{t['all']['n']}" for name, t in zip(SERIES, turns)]
    figure = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="960" height="1256" viewBox="0 0 960 1256" '
        'role="img" aria-labelledby="title desc">',
        '<title id="title">GameCue AI · Rain House / 雨夜小屋 · Scene and Grounded</title>',
        '<desc id="desc">' + escape(note + ". First-pass exact matches / 首轮完全匹配 " + ", ".join(overall)) +
        '. Safety and latency per host below. 两端的撤销、误预览与延迟分开统计。</desc>',
        '<g font-family="Segoe UI, Microsoft YaHei, Noto Sans CJK SC, sans-serif" '
        'style="font-variant-numeric:tabular-nums">',
    ]

    def box(x, y, width, height, fill):
        figure.append(f'<rect x="{x}" y="{y}" width="{width}" height="{height}" fill="{fill}"/>')

    def text(x, y, value, size=21, color=INK, weight=400, anchor="start"):
        figure.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}" '
                      f'text-anchor="{anchor}">{escape(str(value))}</text>')

    box(0, 0, 960, 1256, PAPER)
    box(0, 0, 960, 114, INK)
    text(34, 39, "GAMECUE AI    /    0.7     ·     RAIN HOUSE   雨夜小屋", 20, "#bbe4d8", 650)
    text(926, 39, note, 20, "#bbe4d8", 650, "end")
    text(32, 90, "Scene   /   Grounded", 40, PAPER, 700)
    text(926, 86, "OFFLINE    离线", 21, PAPER, 650, "end")

    text(34, 165, "First pass   首轮判断", 28, INK, 700)
    text(926, 163, f"{turns[0]['all']['n']} inputs per run    每组同一批测试句", 20, INK, 500, "end")
    for i, run in enumerate(turns):
        stats = run["all"]
        y = 227 + 40 * i + 20 * (i // 2)
        color = SCENE if i % 2 else GROUND
        if i % 2 == 0:
            text(34, y + 20, HOSTS[i // 2], 23, INK, 700)
        text(182, y, "Scene" if i % 2 else "Grounded", 21, color, 650)
        box(300, y - 17, 392, 18, "#dfe8e4")
        box(300, y - 17, round(stats["accuracy"] * 392, 3), 18, color)
        text(812, y, f"{stats['correct']} / {stats['n']}", 22, color, 600, "end")
        text(926, y, f"{stats['accuracy']:.1%}", 25, color, 700, "end")
    box(34, 289, 892, 1, RULE)
    box(651.3, 202, 3, 175, RUST)
    text(653, 193, "> 90%", 19, RUST, 700, "middle")

    def table(top, rows):
        centers = (410, 552, 716, 858)
        for i, label in enumerate(HOSTS):
            text(481 + 306 * i, top, label, 22, INK, 700, "middle")
        for i, x in enumerate(centers):
            text(x, top + 30, "Scene" if i % 2 else "Grounded", 20,
                 SCENE if i % 2 else GROUND, 650, "middle")
        box(34, top + 43, 892, 2, INK)
        for i, (label, values, error) in enumerate(rows):
            y = top + 74 + i * 40
            if i % 2:
                box(34, y - 28, 892, 40, "#eaf0ea")
            text(42, y, label, 20)
            for j, (x, value) in enumerate(zip(centers, values, strict=True)):
                ink = RUST if error and value[0] else SCENE if j % 2 else GROUND
                number = f"{value[0]} / {value[1]}" if isinstance(value, tuple) else f"{value:g}"
                text(x, y, number, 22, ink, 650, "middle")
        box(633, top + 3, 1, len(rows) * 40 + 40, RULE)

    def counts(records, group, key):
        return [(r[group][key], r[group]["n"]) for r in records]

    def times(records):
        return [r["all"]["wallUs"]["p95"] for r in records]

    text(34, 438, "Decisions   具体判断", 25, INK, 700)
    table(408, [
        ("Actions   动作正确", counts(turns, "action", "correct"), False),
        ("Withdrawals   撤销识别", counts(turns, "cancel", "correct"), False),
        ("Wrong target   选错目标", counts(turns, "action", "wrongTarget"), True),
        ("False preview   非动作误预览", counts(turns, "non_action", "falsePreview"), True),
        ("Unconfirmed   未确认执行", counts(turns, "all", "executed"), True),
        ("P95   判断耗时  (µs)", times(turns), False),
    ])
    box(0, 714, 960, 66, INK)
    text(34, 756, "Interruptions   中断测试", 27, PAPER, 700)
    unique, again = stops[0]["pending"]["n"], stops[0]["walking"]["n"]
    text(926, 755, f"{unique} inputs + {again} repeated while active    执行中复用撤销句", 20, PAPER, 500, "end")
    text(34, 845, "Checks   分项核验", 25, INK, 700)
    table(815, [
        ("Cancel (pending)   预览时撤销", counts(stops, "cancel", "explicitCancel"), False),
        ("Cancel (active)   执行中撤销", counts(stops, "walking", "explicitCancel"), False),
        ("Neutral   非指令通过", counts(stops, "neutral", "passed"), False),
        ("Switch   更换目标成功", counts(stops, "switch", "passed"), False),
        ("Old ticket accepted   旧凭据有效", counts(stops, "all", "oldAccepted"), True),
        ("Old action ran   旧动作生效", counts(stops, "all", "oldEffect"), True),
        ("P95   中断耗时  (µs)", times(stops), False),
    ])
    box(0, 1158, 960, 98, "#dfeae3")
    overlap = any("unseen" in r for r in turns) or any("unseen" in r["all"] for r in stops)
    if overlap:
        text(34, 1193, "Full panels include overlaps.  含重复或换色换向样本，去重成绩见明细。", 20, RUST, 650)
    else:
        text(34, 1193, "AI-written inputs   AI 编写测试句     ·     No human study   未做真人测试", 20, INK, 600)
    text(34, 1230, "Godot headless   ·   Unity Mono SDK only   仅测托管代码，未进入 Unity 编辑器或播放器", 20)
    figure.append("</g></svg>")
    return ("\n".join(figure) + "\n").encode("utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--write", action="store_true")
    action.add_argument("--check", action="store_true")
    parser.add_argument("--evidence", type=Path, default=scene07.DEST)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--archive", metavar="SUMMARY_SHA256")
    args = parser.parse_args()
    summary = scene07.check(args.evidence.resolve(), archive=args.archive)
    require(summary["mode"] == "capture" or args.out.resolve().is_relative_to((ROOT / ".artifacts").resolve()),
            "Development charts belong in .artifacts")
    data = render(summary)
    if args.write and not args.out.exists():
        with args.out.open("xb") as stream:
            stream.write(data)
    require(args.out.read_bytes() == data, "Scene figure does not match the verified summary")
    print("Verified", args.out)
