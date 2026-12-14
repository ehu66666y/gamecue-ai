"""Draw the two latency charts from the offline providers08 recount, using only Python 3.11."""
import argparse
from html import escape
import json
from pathlib import Path
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
SUMMARY = HERE.parent / "results/2026-12-14-providers08/summary.json"
INK, BODY, GRID = "#153744", "#355768", "#ceded9"
TEAL, RUST, PAPER = "#006853", "#934421", "#fafbf8"
LEFT, SPAN, LIMIT = 226, 390, 1_500_000


def draw(report, zh):
    direct, off, on = (report["overall"][k] for k in ("direct", "uncached", "cached"))
    pair = report["httpPair"]
    total, sent = direct["n"], pair["matchedDispatches"]
    if report["schema"] != "provider-comparison-v1" or pair["different"]:
        raise ValueError("Check the comparison before describing unchanged decisions")
    if any(off[k] != on[k] for k in ("preview", "wrongPreview")):
        raise ValueError("Display the HTTP error counts separately")

    def tr(en, cn):
        return cn if zh else en

    title = tr("HTTP prefix reuse cut the wait", "复用提示前缀缩短了 HTTP 等待时间")
    desc = tr("Client time in milliseconds, including the first request and excluding startup.",
              "客户端往返耗时，单位为毫秒。含首次请求，启动时间另计。")
    faster, saved = pair["faster"], pair["wallSavedUs"]["p50"] / 1000
    effect = tr(f"Reuse was faster on {faster}/{sent} paired calls. Median saving {saved:.1f} ms. No decisions changed.",
                f"逐句配对后，{sent} 次转发中有 {faster} 次更快，节省时间的中位数为 {saved:.1f} 毫秒。所有判定均未改变。")
    d, h = (f'{row["wrongPreview"]}/{row["preview"]}' for row in (direct, off))
    errors = tr(f"Direct GGUF got {d} previews wrong. Each HTTP setting got {h} wrong. None were executed.",
                f"直连的错误预览占 {d}，两种 HTTP 配置各占 {h}。预览均未执行。")
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="960" height="460" viewBox="0 0 960 460" '
        'role="img" aria-labelledby="title desc">',
        f'<title id="title">{escape(title)}</title>',
        f'<desc id="desc">{escape(" ".join((desc, effect, errors)))}</desc>',
        '<style>text{font-family:Inter,Segoe UI,Arial,PingFang SC,Microsoft YaHei,'
        'Noto Sans CJK SC,sans-serif;font-variant-numeric:tabular-nums}</style>',
        f'<rect width="960" height="460" fill="{PAPER}"/>',
    ]

    def text(x, y, value, size=17, color=INK, bold=False, anchor="start"):
        parts.append(f'<text x="{x}" y="{y}" fill="{color}" text-anchor="{anchor}" '
                     f'font-size="{size}" font-weight="{700 if bold else 400}">{escape(str(value))}</text>')

    def rect(x, y, width, height, fill):
        parts.append(f'<rect x="{x:.2f}" y="{y}" width="{width:.2f}" height="{height}" fill="{fill}"/>')

    def maximum(x, y):
        parts.append(f'<circle cx="{x:.2f}" cy="{y}" r="4" fill="{PAPER}" stroke="{INK}" stroke-width="2"/>')

    def time_x(us):
        return LEFT + SPAN * us / LIMIT

    def section(y, label, key, n, rows):
        text(31, y, label, 16, BODY, True)
        for tick in range(0, LIMIT + 1, 500_000):
            x = time_x(tick)
            text(x, y, tick // 1000, 15, BODY, anchor="middle")
            rect(x, y + 12, 1, len(rows) * 40, GRID)
        rect(651, y - 9, 17, 7, TEAL)
        text(677, y, "P50", 16, TEAL, True)
        rect(766, y - 14, 4, 16, RUST)
        text(780, y, "P95", 16, RUST, True)
        maximum(835, y - 6)
        text(847, y, tr("P99 / max", "P99 / 最大"), 16, INK, True)
        for i, (name, row) in enumerate(rows):
            t = row[key]
            a, b, c = t["p50"], t["p95"], t["p99"]
            if t["n"] != n or not 0 < a <= b <= c == t["max"] <= LIMIT:
                raise ValueError("Revisit chart scale or percentile labels")
            y0 = y + 32 + 40 * i
            text(31, y0 + 6, name, 18)
            rect(LEFT, y0 - 1, time_x(c) - LEFT, 2, BODY)
            rect(LEFT, y0 - 5, time_x(a) - LEFT, 10, TEAL)
            rect(time_x(b) - 2, y0 - 9, 4, 18, RUST)
            maximum(time_x(c), y0)
            for x, value, color in ((709, a, TEAL), (812, b, RUST), (930, c, INK)):
                text(x, y0 + 6, f"{value / 1000:.1f}", 18, color, True, "end")

    rect(0, 0, 7, 460, TEAL)
    text(31, 42, title, 26, INK, True)
    text(930, 41, "CPU   /   GameCue AI", 16, TEAL, True, "end")
    text(31, 72, desc, 17, BODY)
    http = [(tr("HTTP · reuse off", "HTTP · 不复用"), off), (tr("HTTP · reuse on", "HTTP · 复用"), on)]
    section(108, tr(f"All {total} turns", f"全部 {total} 句"), "wallUs", total,
            [(tr("Direct GGUF", "GGUF 直连"), direct), *http])
    rect(31, 251, 899, 1, GRID)
    section(279, tr(f"{sent} forwarded turns", f"实际转发的 {sent} 句"), "forwardedWallUs", sent, http)
    rect(31, 382, 899, 1, GRID)
    text(31, 411, effect, 17, TEAL, True)
    text(31, 438, errors, 17, RUST, True)
    svg = "\n".join([*parts, "</svg>", ""]).encode("utf-8")
    ElementTree.fromstring(svg)
    return svg


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare both SVGs byte for byte without writing")
    args = parser.parse_args()
    report = json.loads(SUMMARY.read_bytes())
    for lang in ("en", "zh"):
        target = HERE / f"latency-{lang}.svg"
        svg = draw(report, lang == "zh")
        if args.check:
            if target.read_bytes() != svg:
                raise SystemExit(f"Stale chart: {target.name}")
        else:
            target.write_bytes(svg)
    print("Checked both latency charts." if args.check else "Wrote both latency charts.")


if __name__ == "__main__":
    main()
