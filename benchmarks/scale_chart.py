"""Render the measured eight-actor batches separately from the smaller scheduling estimates."""

import argparse
import math
import sys
from html import escape
from pathlib import Path
from xml.etree import ElementTree

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import scale07 as scale

OUTPUT = scale.ROOT / "docs/scale.svg"
INK, FAINT, GREEN, RUST = "#143b3a", "#455e60", "#047160", "#9e4525"


def ms(us):
    return f"{us / 1000:.3f}"


def render(summary):
    spec = scale.protocol(summary["mode"])
    entries = [(host, size, summary[host]["widths"][str(size)]) for host in scale.HOSTS for size in scale.WIDTHS]
    count = entries[0][2]["timing"]["batchUs"]["n"]
    hosts = {"godot": "Godot 4.8", "mono": "Unity Mono"}
    title = "Eight actors on one game thread  ·  同一游戏线程上的八个角色"
    ceiling = max(20000, math.ceil(max(r["timing"]["batchUs"]["p95"] for _, _, r in entries) / 5000) * 5000)
    body = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1240 876" width="1240" height="876" '
            'role="img" aria-labelledby="title desc">',
            f'<title id="title">{title}</title>',
            '<desc id="desc">Synthetic CPU timings in milliseconds. Bars show the measured eight-actor P95. '
            'The shaded columns model smaller groups without timing a new schedule.</desc>',
            '<rect width="1240" height="876" fill="#faf9f3"/>',
            '<g font-family="Segoe UI, Microsoft YaHei, Noto Sans CJK SC, sans-serif" '
            'style="font-variant-numeric:tabular-nums">']

    def text(x, y, value, size=16, bold=False, color=INK, anchor="start"):
        weight = 650 if bold else 400
        body.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}" '
                    f'text-anchor="{anchor}">{escape(str(value))}</text>')

    def line(x, y, x2, y2, color="#bccbc3", dash="none"):
        body.append(f'<line x1="{x}" y1="{y}" x2="{x2}" y2="{y2}" stroke="{color}" '
                    f'stroke-dasharray="{dash}"/>')

    def rect(x, y, w, h, color):
        body.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}"/>')

    def headings(y, fields):
        for x, label in fields:
            text(x, y, label, 14, True, FAINT, "start" if x == 42 else "end")

    text(40, 48, title, 31, True)
    text(1198, 45, "DEVELOPMENT · 开发样本" if summary["mode"] == "dev" else "GAMECUE AI   /   0.7",
         17, True, GREEN, "end")
    text(42, 80, f'{spec["grid"] ** 2 * 256:,} objects / 物件     {spec["actors"]} actors / 角色     '
         f'{count} batches per host and width / 每端每档批次     ms / 毫秒', 17, False, FAINT)
    line(40, 101, 1200, 101, INK)
    text(42, 135, "Measured batches   八人批次实测", 22, True)
    text(1198, 133, "2 ms script budget   脚本预算       16.667 ms frame reference   整帧参照", 15, False, FAINT, "end")
    headings(173, [(42, "Runtime 宿主"), (203, "Items 候选"), (332, "Passed 通过"), (443, "Unsafe 误执行"),
                   (533, "P50"), (620, "P95"), (708, "P99"), (1093, "> 2 ms"), (1195, "> 16.667")])
    text(739, 173, f"P95   0 – {ceiling / 1000:g} ms", 14, True, FAINT)
    for i, (host, size, row) in enumerate(entries):
        y = 205 + 36 * i
        batch = row["timing"]["batchUs"]
        if i == 3:
            line(40, y - 24, 1200, y - 24)
        text(42, y, hosts[host], 16, i % 3 == 0)
        for x, value in ((203, size), (332, f'{row["complete"]}/{row["n"]}'), (443, row["unauthorizedEffects"]),
                         (533, ms(batch["p50"])), (620, ms(batch["p95"])), (708, ms(batch["p99"])),
                         (1093, row["overBudget"]), (1195, row["overFrame"])):
            text(x, y, value, 17, x == 620, INK, "end")
        rect(739, y - 13, 266, 13, "#e4e9e1")
        rect(739, y - 13, round(266 * batch["p95"] / ceiling, 2), 13, GREEN if host == "godot" else "#42648b")
    for us, color, dash in ((2000, RUST, "none"), (16667, INK, "4 3")):
        x = round(739 + 266 * us / ceiling, 2)
        line(x, 181, x, 398, color, dash)
    text(42, 426, "Passed includes interpretation and effects. The two right columns count slow batches.   "
         "通过数同时要求判断和执行正确，右两列为超时长的批次数。", 15, False, FAINT)
    line(40, 446, 1200, 446, INK)
    rect(810, 458, 398, 307, "#eee9dc")
    text(42, 486, "Measured per request   单次实测 P95", 21, True)
    text(831, 486, "Estimated CPU work   估算 P95", 20, True, RUST)
    headings(523, [(42, "Runtime 宿主"), (203, "Items 候选"), (310, "Select 选取"), (414, "Ask 命令"),
                   (536, "Refresh 重取"), (652, "Guard 校验"), (779, "Cancel 撤销"),
                   (919, "1 actor 一人"), (1055, "2 actors 两人"), (1195, "4 actors 四人")])
    for i, (host, size, row) in enumerate(entries):
        y = 555 + 36 * i
        if i == 3:
            line(40, y - 24, 1200, y - 24)
        text(42, y, hosts[host], 16, i % 3 == 0)
        text(203, y, size, 17, False, INK, "end")
        for x, phase in ((310, "selectUs"), (414, "askUs"), (536, "refreshUs"), (652, "guardUs"), (779, "cancelUs")):
            text(x, y, ms(row["timing"][phase]["p95"]), 17, False, INK, "end")
        for x, n in ((919, "1"), (1055, "2"), (1195, "4")):
            text(x, y, ms(row["estimatedSliceUs"][n]["p95"]), 17, False, INK, "end")
    line(40, 774, 1200, 774, INK)
    text(42, 808, "Refresh includes two new views. Guard covers confirmation, settlement and replay.   "
         "重取含两次现场刷新，校验含确认、结算与重复结算。", 15, False, FAINT)
    text(42, 840, "Estimates sum timed stages before taking P95. No rendering or player study.   "
         "估算先按人数汇总阶段耗时，再取分位数。未测渲染或真人玩家。", 15, False, FAINT)
    body += ["</g>", "</svg>"]
    svg = ("\n".join(body) + "\n").encode()
    ElementTree.fromstring(svg)
    return svg


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group(required=True)
    actions.add_argument("--check", action="store_true")
    actions.add_argument("--write", action="store_true")
    parser.add_argument("--archive", metavar="SUMMARY_SHA256")
    parser.add_argument("--evidence", type=Path, default=scale.DEST)
    parser.add_argument("--out", type=Path, default=OUTPUT)
    args = parser.parse_args()
    summary = scale.check(args.evidence.resolve(), archive=args.archive)
    target = args.out.resolve()
    scale.require(summary["mode"] == "capture" or target.is_relative_to((scale.ROOT / ".artifacts").resolve()),
                  "Keep development figures under .artifacts")
    data = render(summary)
    if args.write and not target.exists():
        with target.open("xb") as stream:
            stream.write(data)
    scale.require(target.read_bytes() == data, "Figure differs from the verified summary")
    print("Verified", target)


if __name__ == "__main__":
    main()
