"""Plot the number of pairs with two correct choices, including zeroes."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "evidence/acting"
ARMS = ("local", "nominated", "nominated-compact", "nominated-directed")


def svg(arms, zh):
    label = ("仅本地习惯", "原始提示", "精简提示", "精简＋语气表") if zh else (
        "Habit only", "Original", "Compact", "Compact + tone")
    title = "同一句话，什么能改变手势？" if zh else "Which change made the gesture follow the script?"
    note = "一对中两次都符合作者偏好才得分。每对只改一个条件。" if zh else (
        "A pair earns one point only when both choices match the author. One factor changes per pair.")
    names = ("剧情", "目击事件", "说话语气") if zh else ("Plot", "Observation", "Tone")
    desc = "A2 · 32 对合成情境 · 同一台 Windows 电脑" if zh else "A2   /   32 synthetic pairs   /   One Windows PC"
    body = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 956 396" width="956" height="396" role="img">',
            f'<title>{title}</title><desc>{note}</desc>', '<rect width="956" height="396" fill="#f7f6ef"/>',
            '<g font-family="Segoe UI, Noto Sans CJK SC, sans-serif" fill="#163b41">']

    def text(x, y, value, size=17, weight=400, color="#163b41"):
        body.append(f'<text x="{x}" y="{y}" fill="{color}" font-weight="{weight}" font-size="{size}">{value}</text>')

    text(32, 38, title, 25, 650)
    text(32, 68, note, 16)
    for a, tag in enumerate(label):
        text(32, 155 + a * 53, tag, 17, 650 if a == 3 else 400)
    for i, name in enumerate(("plot", "observation", "tone")):
        x = 232 + i * 235
        text(x, 110, names[i], 17, 600)
        for a, arm in enumerate(ARMS):
            record = arms[arm]["byFactor"][name]
            hit, total = record["bothCorrect"], record["pairs"]
            y = 141 + a * 53
            body.append(f'<rect x="{x}" y="{y}" width="152" height="16" fill="#dbe2de"/>')
            if hit:
                fill = "#006755" if a == 3 else "#437281"
                body.append(f'<rect x="{x}" y="{y}" width="{152 * hit / total:g}" height="16" fill="{fill}"/>')
            for slot in range(1, total):
                pos = x + 152 * slot / total
                body.append(f'<path d="M{pos:g},{y}v16" stroke="#f7f6ef" stroke-width="1.5"/>')
            text(x + 162, y + 14, f"{hit}/{total}", 16, 600)
    body.append('<path d="M32 344H924" stroke="#b3c3ba"/>')
    text(32, 373, desc, 14, 500, "#395f62")
    return ("\n".join(body + ["</g>", "</svg>", ""])).encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    arms = json.loads((ROOT / "a2/summary.json").read_bytes())["arms"]
    for zh in (False, True):
        file = ROOT / ("pairs.zh-CN.svg" if zh else "pairs.svg")
        content = svg(arms, zh)
        if args.write:
            file.write_bytes(content)
        if file.read_bytes() != content:
            raise ValueError("Rebuild " + file.name)


if __name__ == "__main__":
    main()
