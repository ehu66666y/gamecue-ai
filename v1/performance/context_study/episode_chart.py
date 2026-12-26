"""Compare current-context and relative-change tables on a shared set of episodes."""
import argparse
import json
from pathlib import Path
from xml.etree import ElementTree
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[2] / "evidence/acting"
INK, PAPER, SUB = "#103b42", "#f8f7ef", "#465e62"
CURRENT, HISTORY, WARN = "#486b82", "#117062", "#984b26"


def svg(data, zh):
    def words(en, cn):
        return cn if zh else en

    report, changes = data["reports"], data["changes"]
    title = words("Does the last observation help?", "六秒前的情境能帮角色选对手势吗？")
    note = words("Same 64 episodes in every row. Score only the second moment.",
                 "各行使用同一组 64 段剧情。只评价第二个时刻的实际表演。")
    rows = ['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="570" '
            'viewBox="0 0 1000 570" role="img" aria-labelledby="title desc">',
            f'<title id="title">{escape(title)}</title><desc id="desc">{escape(note)}</desc>',
            f'<rect width="1000" height="570" fill="{PAPER}"/>',
            '<g font-family="Segoe UI, Noto Sans CJK SC, sans-serif" font-variant-numeric="tabular-nums">']

    def text(x, y, value, size=16, color=INK, weight=400, anchor="start"):
        rows.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
                    f'font-weight="{weight}" text-anchor="{anchor}">{escape(str(value))}</text>')

    text(34, 48, title, 29, INK, 700)
    text(34, 82, note, 18, SUB)
    text(34, 128, words("Table build", "编表方式"), 16, SUB)
    for x, label in ((266, words("Preference changed", "偏好发生变化")),
                     (532, words("Preference held", "偏好保持不变")),
                     (806, words("Total", "合计")), (910, words("Extra lifts", "多抬次数"))):
        text(x, 128, label, 16, SUB)
    groups = [("two", "BGE EN + Nomic"), ("three", "+ BGE ZH"), ("transfer", "Qwen3 Embedding")]
    for n, (key, label) in enumerate(groups):
        top = 145 + n * 114
        rows.append(f'<path d="M34 {top} H966" stroke="#c6d2ce"/>')
        text(34, top + 33, label, 17, INK, 650)
        delta = changes[key]
        score = (f"改善 {delta['gained']} · 退步 {delta['lost']}" if zh else
                 f"{delta['gained']} gained · {delta['lost']} lost")
        text(34, top + 64, score, 15, SUB)
        for pos, (arm, color) in enumerate((("absolute", CURRENT), ("change", HISTORY))):
            r = report[key + "-" + arm]
            y = top + 35 + 39 * pos
            for x, group in ((266, "different"), (532, "same")):
                block = r["byPreference"][group]
                if block["n"] != 32:
                    raise ValueError("Unexpected group size")
                for i in range(32):
                    shade = color if i < block["correct"] else "#d3dcd8"
                    rows.append(f'<rect x="{x + 6*i}" y="{y-15}" width="5" height="16" fill="{shade}"/>')
                text(x + 205, y, block["correct"], 17, color, 650)
            text(806, y, f'{r["correct"]}/64', 18, color, 650)
            text(946, y, r["extraLift"], 18, WARN, 650, "middle")
    for x, color, label in ((34, CURRENT, words("Current context", "只看当下")),
                            (260, HISTORY, words("Context + change", "当下和变化量"))):
        rows.append(f'<rect x="{x}" y="492" width="16" height="16" fill="{color}"/>')
        text(x + 27, 506, label, 17, color, 650)
    text(530, 506, words("One stripe per episode, 32 per group", "每格代表一段，每组 32 段"), 16, SUB)
    text(34, 548, words("A4   /   Qwen2.5 0.5B   ·   Godot   ·   Windows CPU   ·   Synthetic ratings",
                        "A4   /   Qwen2.5 0.5B   ·   Godot   ·   Windows CPU   ·   AI 合成偏好"), 15, SUB)
    rows.extend(["</g>", "</svg>", ""])
    image = "\n".join(rows).encode()
    ElementTree.fromstring(image)
    return image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    data = json.loads((ROOT / "a4/summary.json").read_bytes())
    for zh in (False, True):
        target = ROOT / ("episodes.zh-CN.svg" if zh else "episodes.svg")
        content = svg(data, zh)
        if args.write:
            target.write_bytes(content)
        if target.read_bytes() != content:
            raise ValueError("Rebuild " + target.name)


if __name__ == "__main__":
    main()
