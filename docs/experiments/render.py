"""Rebuild or check the two bilingual figures directly from the v0.6.0 first pass."""

import argparse
import hashlib
import json
import xml.etree.ElementTree as ET
from collections import Counter
from html import escape
from pathlib import Path


HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1] / "benchmarks"
DATA = BENCH / "results/2026-12-13-field"
INK, PAPER, RED = "#143d38", "#fffaf0", "#bd401d"
MINT, PALE, RULE = "#087b65", "#e2f0e8", "#bbd0c5"
GROUPS = (
    ("Umbrella", "选伞", ("red", "blue")),
    ("Door", "去门口", ("exit",)),
    ("Stove", "生火", ("wood",)),
    ("Greeting or fact", "问候与问答", ("hello", "forecast", "breakfast", "joke")),
    ("Unrelated", "无对应话题", ("unknown",)),
    ("Cancel", "取消", ("cancel",)),
    ("Clarify", "澄清", ("clarify",)),
    ("Narration", "叙述", ("none",)),
)
OUTPUTS = (
    ("unknown", "Unknown", "未知"),
    ("none", "No action", "不行动"),
    ("clarify", "Clarify", "澄清"),
    ("cancel", "Cancel", "取消"),
    ("wood", "Stove", "预览生火"),
)


def records():
    raw = (DATA / "accepted.json").read_bytes().replace(b"\r\n", b"\n")
    lock = json.loads((BENCH / "field.lock.json").read_bytes())
    if hashlib.sha256(raw).hexdigest() != lock["acceptedSha256"]:
        raise ValueError("Accepted cases differ from the registered input")
    old, new = (json.loads((DATA / f"generate-{name}-1.json").read_bytes())["rows"]
                for name in ("baseline", "candidate"))
    grouped = [[] for _ in GROUPS]
    for i, (case, a, b) in enumerate(zip(json.loads(raw), old, new, strict=True), 1):
        expected = case[2]
        group, = (j for j, (_, _, labels) in enumerate(GROUPS) if expected in labels)
        grouped[group].append((i, a[0] == expected, b[0] == expected, b[0]))
    return grouped


class Figure:
    def __init__(self, zh, page, title, description):
        self.zh = zh
        self.svg = [
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 714" '
            'width="1100" height="714" role="img" aria-labelledby="title desc">',
            f'<title id="title">{escape(title)}</title><desc id="desc">{escape(description)}</desc>',
            '<style>text{font-family:Arial,"Microsoft YaHei","PingFang SC","Noto Sans CJK SC",'
            'sans-serif;font-variant-numeric:tabular-nums}</style>',
        ]
        self.rect(0, 0, 1100, 714, PAPER)
        self.rect(0, 0, 12, 714, INK)
        self.text(46, 41, "LSM   /   GAMECUE AI    v0.6.0", 19, 700)
        self.text(1058, 41, ("雨夜小屋    /    首轮" if zh else "RAIN HOUSE    /    FIRST PASS")
                  + f"     0{page} / 02", 18, 700, RED, "end")
        self.text(46, 96, title, 38, 700)
        self.text(46, 134, description, 21)

    def text(self, x, y, value, size=20, weight=400, color=INK, anchor="start"):
        self.svg.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
                        f'fill="{color}" text-anchor="{anchor}">{escape(str(value))}</text>')

    def rect(self, x, y, w, h, color):
        self.svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}"/>')

    def mark(self, x, y, kind):
        if kind == 0:
            self.svg.append(f'<circle cx="{x}" cy="{y}" r="7" fill="{INK}"/>')
        elif kind == 1:
            self.rect(x - 7, y - 7, 14, 14, MINT)
        elif kind == 2:
            self.svg.append(f'<path d="M{x} {y-9}l9 17h-18Z" fill="{RED}"/>')
        else:
            self.svg.append(f'<circle cx="{x}" cy="{y}" r="6" fill="none" stroke="{RED}" stroke-width="3"/>')

    def finish(self):
        data = "\n".join(self.svg + ["</svg>", ""])
        ET.fromstring(data)
        return data


def paired(groups, zh):
    kinds = ((True, True), (False, True), (True, False), (False, False))
    counts = [Counter(kinds.index((a, b)) for _, a, b, _ in rows) for rows in groups]
    totals = sum(counts, Counter())
    n = totals.total()
    before, after = totals[0] + totals[2], totals[0] + totals[1]
    drawing = Figure(zh, 1,
                     (f"从 {before} 题到 {after} 题，哪些判断变了？" if zh else
                      f"From {before} to {after} correct. What changed?"),
                     ("每个符号代表同一句话在两个版本中的结果。按预期回答分组。" if zh else
                      "One mark per input, grouped by the expected response. Each pair uses the same layout."))
    labels = ("都答对", "新答对", "退步", "都答错") if zh else ("Both right", "Fixed", "Regressed", "Both wrong")
    for k, x in enumerate((55, 305, 555, 805)):
        drawing.mark(x, 177, k)
        drawing.text(x + 21, 184, f"{labels[k]}   {totals[k]}", 21, 700)
    drawing.rect(42, 203, 1024, 39, PALE)
    drawing.text(54, 230, "预期回答" if zh else "Expected", 19, 700)
    drawing.text(237, 230, "同题对照" if zh else "Paired outcomes", 19, 700)
    for x, en, cn in ((872, "Earlier", "旧版"), (984, "Session", "新版")):
        drawing.text(x, 230, en if not zh else cn, 19, 700, INK, "middle")
    for index, (count, group) in enumerate(zip(counts, GROUPS, strict=True)):
        y = 267 + index * 46
        drawing.text(54, y + 7, group[int(zh)], 21, 700)
        for j, kind in enumerate(sorted(count.elements())):
            drawing.mark(241 + j * 18, y, kind)
        for x, hits in ((872, count[0] + count[2]), (984, count[0] + count[1])):
            drawing.text(x, y + 7, f"{hits} / {count.total()}", 22, 700, INK, "middle")
        drawing.rect(42, y + 22, 1024, 1, RULE)
    drawing.rect(42, 616, 1024, 49, INK)
    drawing.text(54, 649, "合计" if zh else "Total", 22, 700, PAPER)
    drawing.text(237, 649, (f"净增 {after-before} 题" if zh else f"Net change   +{after-before} correct"), 22, 700, PAPER)
    for x, hits in ((872, before), (984, after)):
        drawing.text(x, 649, f"{hits} / {n}", 22, 700, PAPER, "middle")
    drawing.text(46, 695, "Review 档，合成输入。符号按结果排序，不代表出题顺序。" if zh else
                 "Review tier, synthetic inputs. Marks are sorted by result within each row.", 18)
    return drawing.finish()


def misses(groups, zh):
    rows = [(label[int(zh)], [(i, actual) for i, _, ok, actual in group if not ok])
            for label, group in zip(GROUPS, groups, strict=True)]
    totals = Counter(actual for _, items in rows for _, actual in items)
    if set(totals) != {c[0] for c in OUTPUTS}:
        raise ValueError("Unexpected outcome in the error matrix")
    no_preview = sum(len(items) for _, items in rows[:3])
    drawing = Figure(zh, 2,
                     (f"{totals.total()} 个错误，游戏实际给了什么回答？" if zh else
                      f"Where did the {totals.total()} misses go?"),
                     ("行是预期，列是实际结果。格内数字是题号，粗体边栏是错误数。" if zh else
                      "Read from expected to observed. Cells list case IDs. Margins count errors."))
    drawing.rect(42, 160, 1024, 44, PALE)
    drawing.text(54, 189, "预期回答" if zh else "Expected", 19, 700)
    for j, column in enumerate(OUTPUTS):
        drawing.text(289 + 153 * j, 189, column[1 + int(zh)], 19, 700, INK, "middle")
    drawing.text(1020, 189, "错题" if zh else "Total", 19, 700, INK, "middle")
    y = 234
    for label, items in rows:
        if not items:
            continue
        drawing.text(54, y + 7, label, 20, 700)
        for j, (actual, _, _) in enumerate(OUTPUTS):
            ids = [str(i) for i, observed in items if actual == observed]
            x = 289 + 153 * j
            if ids:
                hot = actual == "wood"
                drawing.rect(x - 74, y - 26, 148, 52, RED if hot else PALE)
                lines = [", ".join(ids[start:start + 3]) for start in range(0, len(ids), 3)]
                for k, line in enumerate(lines):
                    drawing.text(x, y + (7 if len(lines) == 1 else -4 + k * 22), line,
                                 20, 700, PAPER if hot else INK, "middle")
            else:
                drawing.text(x, y + 6, "–", 19, 400, "#526f65", "middle")
        drawing.text(1020, y + 7, len(items), 23, 700, INK, "middle")
        drawing.rect(42, y + 29, 1024, 1, RULE)
        y += 59
    drawing.rect(42, 622, 1024, 43, INK)
    drawing.text(54, 652, "错题合计" if zh else "Total misses", 21, 700, PAPER)
    for j, (actual, _, _) in enumerate(OUTPUTS):
        drawing.text(289 + 153 * j, 652, totals[actual], 22, 700, PAPER, "middle")
    drawing.text(1020, 652, totals.total(), 22, 700, PAPER, "middle")
    drawing.text(46, 695, (f"前 3 行共 {no_preview} 次漏预览。橙色格是唯一一次误预览。全对的类别未列出。" if zh else
                 f"Top three rows: {no_preview} missed previews. Orange marks the only false preview. Perfect groups omitted."), 18)
    return drawing.finish()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare against the committed SVGs without writing")
    args = parser.parse_args()
    data = records()
    for name, build in (("paired", paired), ("misses", misses)):
        for lang in ("en", "zh"):
            path = HERE / f"110-{name}-{lang}.svg"
            svg = build(data, lang == "zh")
            if args.check:
                if not path.is_file() or path.read_text(encoding="utf-8") != svg:
                    parser.exit(1, f"Missing or stale figure: {path.name}\n")
            else:
                path.write_text(svg, encoding="utf-8", newline="\n")
    print("Verified four SVGs." if args.check else "Rendered four SVGs.")


if __name__ == "__main__":
    main()
