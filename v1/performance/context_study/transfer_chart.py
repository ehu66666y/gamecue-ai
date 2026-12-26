"""Render locked A3 paired results. Do not pool encoder groups."""
import argparse
import json
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[2] / "evidence/acting"
PAPER = "#f8f7ef"
INK = "#103b42"


def svg(data, zh):
    title = "哪种信息让角色改变手势？" if zh else "When does the gesture change with the scene?"
    note = ("同一对台词只改一个条件。两次选择都符合作者预期才得一分。"
            if zh else "One change per pair. Both gestures must match the author’s choices to score.")
    labels = ("原提示", "改提示", "加处境") if zh else ("Original", "New prompt", "Add cues")
    groups = ("双编码器", "三编码器", "独立编码器") if zh else ("Two encoders", "Three encoders", "Held-out encoder")
    heads = (("编译组", "输入", "剧情", "目击事件", "语气", "整对符合", "多抬")
             if zh else ("Table build", "Input", "Plot", "Observation", "Tone", "Pairs", "Extra lifts"))
    body = ['<svg xmlns="http://www.w3.org/2000/svg" width="1030" height="606" '
            'viewBox="0 0 1030 606" role="img" aria-labelledby="title desc">',
            f'<title id="title">{title}</title><desc id="desc">{note}</desc>',
            f'<rect width="1030" height="606" fill="{PAPER}"/>',
            '<g font-family="Segoe UI, Noto Sans CJK SC, sans-serif" font-variant-numeric="tabular-nums">']

    def text(x, y, value, size=16, weight=400, color=INK):
        body.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
                    f'font-weight="{weight}">{value}</text>')

    def rule(y):
        body.append(f'<path d="M30 {y}H1000" stroke="#bbc9c4"/>')

    text(30, 41, title, 26, 650)
    text(30, 72, note)
    text(928, 41, "A3 / 32", 18, 650, "#50716d")
    for x, header in zip((30, 214, 348, 490, 632, 820, 910), heads, strict=True):
        text(x, 116, header, 15, 600, "#465d5d")
    for block, group in enumerate(("two", "three", "transfer")):
        y = 132 + 137 * block
        rule(y)
        text(30, y + 35, groups[block], 17, 600)
        for order, arm in enumerate(("voice", "prompt", "context")):
            row = data[group + "-" + arm]
            cy = y + 35 + 39 * order
            ink = "#006550" if order == 2 else "#496476"
            weight = 650 if order == 2 else 400
            text(214, cy, labels[order], 16, weight, ink)
            for col, key in enumerate(("plot", "observation", "tone")):
                stats = row["byFactor"][key]
                count, n = stats["bothCorrect"], stats["pairs"]
                x = (348, 490, 632)[col]
                step = 10 if n == 8 else 7
                for cell in range(n):
                    fill = ink if cell < count else "#d9e1df"
                    body.append(f'<rect x="{x + step * cell}" y="{cy - 13}" '
                                f'width="{step - 1}" height="13" fill="{fill}"/>')
                text(x + step * n + 6, cy, f"{count}/{n}", 15, weight, ink)
            text(820, cy, f'{row["bothCorrect"]}/32', 16, weight, ink)
            text(910, cy, row["extraLift"], 16, weight, "#95401b" if row["extraLift"] else INK)
    rule(545)
    text(30, 578, "每组重复使用同样的 32 对合成情境，后台模型固定为 Qwen2.5 0.5B。"
         if zh else "All groups reuse the same 32 synthetic pairs with Qwen2.5 0.5B as the background model.",
         15, 400, "#465d5d")
    result = "\n".join(body + ["</g>", "</svg>", ""]).encode()
    ElementTree.fromstring(result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    data = json.loads((ROOT / "a3/summary.json").read_bytes())
    for zh in (False, True):
        target = ROOT / ("transfer.zh-CN.svg" if zh else "transfer.svg")
        expected = svg(data["reports"], zh)
        if args.write:
            target.write_bytes(expected)
        if target.read_bytes() != expected:
            raise ValueError("Rebuild " + target.name)


if __name__ == "__main__":
    main()
