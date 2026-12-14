"""Render the short, single-language 0.7 charts from the paired C screen."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from xml.etree import ElementTree
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
EXPECTED = "bd183bd9026897069351452009e5d21c5c57cdf91fe6639d23e3c882ed1a974a"
ROWS = (
    ("exact", "All requests", "全部口令正确率"),
    ("actionPrecision", "Correct when proposed", "动作建议精确率"),
    ("activeRecall", "Requested actions found", "动作请求召回率"),
    ("cancelRecall", "Withdrawals recognized", "撤销请求召回率"),
)


def render(metrics, zh):
    words = [
        ("Four new settings", "四个陌生场景"),
        ("256 prompts in English and Chinese", "256 条中英文口令"),
        ("Correct / total", "命中数 / 总数"),
        ("Rate", "比例"),
        ("95% Wilson interval", "95% Wilson 区间"),
        ("Both runtimes agreed on these totals. Synthetic inputs. No action was executed in this test.",
         "两端统计结果一致。题目由 AI 编写。本组只检查建议，不执行游戏动作。"),
    ]
    title, sub, count, pct, interval, note = (s[zh] for s in words)
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1130 358" width="1130" height="358" role="img" aria-labelledby="t d">',
        f'<title id="t">{title} · {sub}</title>',
        '<desc id="d">' + '. '.join(f"{r[1+zh]} {metrics[r[0]]['pct']}%" for r in ROWS) + '. ' + note + '</desc>',
        '<rect width="1130" height="358" fill="#f5f6ef"/>',
        '<g font-family="Segoe UI,Microsoft YaHei,Noto Sans CJK SC,sans-serif" style="font-variant-numeric:tabular-nums">',
    ]

    def text(x, y, label, size=19, bold=400, color="#143f42", align="start"):
        lines.append(f'<text x="{x}" y="{y}" fill="{color}" text-anchor="{align}" '
                     f'font-weight="{bold}" font-size="{size}">{escape(label)}</text>')

    def line(x, end, y, color):
        lines.append(f'<path d="M{x} {y}H{end}" stroke="{color}"/>')

    text(30, 44, title, 28, 650)
    text(1100, 42, sub, 20, 450, "#476360", "end")
    line(30, 1100, 64, "#9ab8b2")
    for x, label in ((300, "0%"), (475, "50%"), (650, "100%")):
        text(x, 92, label, 15, 550, "#476360", "middle")
    for x, label in ((794, count), (900, pct), (1100, interval)):
        text(x, 92, label, 16, 550, "#476360", "end")
    for i, row in enumerate(ROWS):
        value = metrics[row[0]]
        lo, hi = value["wilson95"]
        y = 126 + 48*i
        color = "#126654" if i == 0 else "#307581"
        text(30, y+7, row[1+zh], 19, 600 if i == 0 else 450)
        for length, fill in ((350, "#d4e1d8"), (3.5 * value["pct"], color)):
            lines.append(f'<rect x="300" y="{y-8}" width="{length:.2f}" height="16" fill="{fill}"/>')
        text(794, y+7, f"{value['hits']} / {value['n']}", 19, 450, "#143f42", "end")
        text(900, y+7, f"{value['pct']:.2f}%", 20, 650, color, "end")
        text(1100, y+7, f"{lo:.2f}–{hi:.2f}%", 18, 450, "#476360", "end")
    line(30, 1100, 301, "#9ab8b2")
    text(30, 335, note, 18, 400, "#476360")
    data = ("\n".join(lines + ["</g>", "</svg>"]) + "\n").encode()
    ElementTree.fromstring(data)
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true")
    action.add_argument("--write", action="store_true")
    args = parser.parse_args()
    raw = (HERE / "results/2026-12-14-transfer-c/summary.json").read_bytes()
    if sha256(raw).hexdigest() != EXPECTED:
        raise ValueError("Summary differs from the first C measurement")
    hosts = json.loads(raw)["candidate"]["hosts"]
    metrics = hosts["godot"]["all"]
    if any(metrics[key] != hosts["unity"]["all"][key] for key, *_ in ROWS):
        raise ValueError("Report separate results for each runtime")
    for i, code in enumerate(("en", "zh")):
        svg = render(metrics, i)
        path = HERE.parent / f"docs/summary-07-{code}.svg"
        if args.write:
            path.write_bytes(svg)
        if path.read_bytes() != svg:
            raise ValueError("Chart drifted: " + path.name)
        print(path.name, "verified")


if __name__ == "__main__":
    main()
