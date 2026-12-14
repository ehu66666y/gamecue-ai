"""Draw the fifth study from the verified first-pass and interruption summaries."""
import argparse
from html import escape
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results/2026-12-14-grounded"
OUT = HERE.parent / "docs/grounded.svg"
INK, MUTED, PAPER = "#143d3e", "#425d5b", "#faf8ef"
GREEN, BLUE, RUST = "#087466", "#365d8d", "#aa4127"


def render():
    def read(name):
        return json.loads((RESULTS / name).read_bytes())

    godot = read("summary.json")["runs"]["offline-grounded"]
    mono = read("unity/summary.json")["runs"]["grounded-1"]
    interrupt = read("interruptions/summary.json")
    runs = interrupt["runs"]
    total = runs["godot-grounded"]["all"]["n"]
    targets = godot["targets"]
    cancel_goal = read("interruptions/metadata.json")["targets"]["cancelAccuracy"]
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 972" width="800" height="972" '
        'role="img" aria-labelledby="title desc">',
        '<title id="title">Rain House · Grounded / 雨夜小屋第五轮</title>',
        f'<desc id="desc">First offline pass, Godot {godot["all"]["correct"]} and Mono '
        f'{mono["all"]["correct"]} correct out of {godot["all"]["n"]}. '
        f'打断后旧指令仍生效的次数，Godot 为 {runs["godot-grounded"]["all"]["oldEffect"]}，'
        f'Mono 为 {runs["mono-grounded"]["all"]["oldEffect"]}，每端各 {total} 次试验。</desc>',
        '<g font-family="Segoe UI, Microsoft YaHei, Noto Sans CJK SC, sans-serif" '
        'style="font-variant-numeric:tabular-nums">',
    ]

    def box(x, y, w, h, ink):
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{ink}"/>')

    def text(x, y, value, size=20, color=INK, weight=400, anchor="start"):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}" '
                   f'text-anchor="{anchor}">{escape(str(value))}</text>')

    box(0, 0, 800, 972, PAPER)
    box(0, 0, 800, 116, INK)
    text(32, 38, "GAMECUE AI   /   0.7", 20, "#acdcd0", 700)
    text(768, 38, "ROUND 05   ·   第五轮", 20, "#acdcd0", 700, "end")
    text(32, 88, "Grounded   /   Rain House   雨夜小屋", 37, PAPER, 700)
    text(32, 162, "Offline decisions   离线判断", 28, weight=700)
    text(768, 162, "First pass  /  首次运行", 20, MUTED, anchor="end")
    for x, label, ink in ((32, "Godot", GREEN), (172, "Unity Mono", BLUE)):
        box(x, 191, 26, 13, ink)
        text(x + 36, 205, label, 20, ink, 700)
    groups = (("all", "Overall", "全部", "accuracy"), ("action", "Actions", "行动请求", "actionAccuracy"),
              ("cancel", "Withdrawals", "撤销", "cancelAccuracy"))
    goals = " / ".join(f'{targets[key]["target"]:.0%}' for _, _, _, key in groups)
    box(426, 186, 4, 24, RUST)
    text(442, 205, "Goals 目标   " + goals, 20, RUST, 600)
    for row, (key, label, zh, goal) in enumerate(groups):
        y = 262 + row * 95
        text(32, y - 3, label, 20, weight=650)
        text(32, y + 24, zh, 19, MUTED)
        for dy, run, ink in ((-14, godot, GREEN), (17, mono, BLUE)):
            hits, n = run[key]["correct"], run[key]["n"]
            box(174, y + dy - 9, 340, 18, "#dce6df")
            box(174, y + dy - 9, round(340 * hits / n, 2), 18, ink)
            text(648, y + dy + 8, f"{hits} / {n}", 22, ink, 650, "end")
            text(768, y + dy + 8, f"{hits/n:.1%}", 22, ink, 650, "end")
        box(172 + round(340 * targets[goal]["target"], 2), y - 30, 4, 63, RUST)
    box(0, 509, 800, 73, "#e5ede5")
    for row, (name, run, ink) in enumerate((("Godot", godot, GREEN), ("Mono", mono, BLUE))):
        y = 537 + row * 31
        text(32, y, name, 19, ink, 700)
        text(142, y, "Wrong previews / 错误预览", 18)
        text(405, y, run["all"]["wrongPreview"], 22, RUST, 700, "end")
        text(438, y, "Unconfirmed actions / 未确认执行", 18)
        text(768, y, run["all"]["executed"], 22, ink, 700, "end")

    text(32, 634, "Interruptions   打断测试", 28, weight=700)
    text(768, 634, f'{interrupt["unique"]} inputs · {total} trials each / 每端 {total} 次', 20, MUTED, anchor="end")
    for x, en, zh in ((262, "Old action ran", "旧指令生效"), (496, "Cancel at preview", "预览时识别撤销"),
                      (688, "While running", "行动中识别撤销")):
        text(x, 685, en, 19, MUTED, 600, "middle")
        text(x, 713, zh, 19, MUTED, 600, "middle")
    for row, (name, code, ink) in enumerate((("Godot", "godot", GREEN), ("Mono", "mono", BLUE))):
        y = 771 + 56 * row
        box(32, y - 37, 736, 1, "#b5c9be")
        old = runs[code + "-scoped"]["all"]["oldEffect"]
        run = runs[code + "-grounded"]
        text(32, y, name, 23, ink, 700)
        text(262, y, f'{old} → {run["all"]["oldEffect"]}', 25, ink, 700, "middle")
        for x, key in ((496, "cancel"), (688, "walking")):
            part = run[key]
            text(x, y, f'{part["explicitCancel"]} / {part["n"]}', 23, ink, 650, "middle")
    text(32, 873, "Old action 旧指令   Scoped → Grounded    ·    " + f"Cancel goal 撤销目标  {cancel_goal:.0%}",
         19, MUTED)
    box(0, 900, 800, 72, INK)
    text(32, 929, "AI-written inputs  ·  No human study or Unity Editor / Player run", 19, PAPER)
    text(32, 957, "AI 编写测试请求。未做真人测试，未运行 Unity 编辑器或播放器。", 19, PAPER)
    svg.append("</g></svg>")
    return ("\n".join(svg) + "\n").encode("utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    if parser.parse_args().check:
        if OUT.read_bytes() != render():
            raise SystemExit("Grounded chart differs from the saved measurements.")
        print("Verified the Grounded comparison chart.")
    else:
        OUT.write_bytes(render())
