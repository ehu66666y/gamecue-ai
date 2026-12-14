"""Rebuild comparison.svg from this comparison's verified rows. Python 3.11 only."""
import argparse
import sys
from xml.sax.saxutils import escape

sys.dont_write_bytecode = True
import run

OUTPUT = run.HERE / "comparison.svg"


def verified_cases():
    files = {name: (run.RESULT / name).read_bytes() for name in ("metadata.json", "dotnet.tsv", "godot.tsv")}
    report = run.assess(files)
    run.require(run.encode(report) == (run.RESULT / "summary.json").read_bytes(), "Recheck summary")
    cases = {c["arm"]: c for c in report["cases"] if c["actors"] == 256}
    rows = [cases[key] for key in run.ARMS]
    run.require(len({c["logical"]["requests"] for c in rows}) == 1, "Different demand")
    run.require(rows[1]["logical"]["cancelled"] == rows[2]["logical"]["cancelled"], "Different cancellations")
    run.require(all(not c["logical"]["pending"] and not c["logical"]["full"] for c in rows), "Revise coverage")
    return rows, report


def render():
    rows, report = verified_cases()
    total = rows[0]["logical"]["requests"]
    cancelled = rows[1]["logical"]["cancelled"]
    target, ticks = report["target"], report["ticks_per_arm"]
    ink, muted, grid = "#162e36", "#455e65", "#d4dcda"
    p95, p99, fresh, missed = "#6b99ad", "#23475d", "#127469", "#ac392b"
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1360" height="568" viewBox="0 0 1360 568" '
           'role="img" aria-labelledby="title description" font-family="Segoe UI, Arial, sans-serif">',
           '<title id="title">Six ticks to refresh 256 actors</title>',
           '<desc id="description">Godot tick time, service before the deadline, wait and sample age. '
           'The adaptive policy spends more looks per tick to avoid expired work.</desc>']

    def text(x, y, label, size=16, color=ink, weight=400, anchor="start"):
        svg.append(f'<text x="{x:.2f}" y="{y}" text-anchor="{anchor}" font-size="{size}" '
                   f'font-weight="{weight}" fill="{color}">{escape(str(label))}</text>')

    def box(x, y, width, height, color):
        svg.append(f'<rect x="{x:.2f}" y="{y}" width="{width:.2f}" height="{height}" fill="{color}"/>')

    box(0, 0, 1360, 568, "#fcfbf7")
    text(42, 36, f"GAMECUE     /     GODOT 4.8 HEADLESS     /     {ticks} TICKS PER POLICY", 15, fresh, 700)
    text(40, 81, "Six ticks to refresh 256 actors", 38, ink, 700)
    text(42, 112, f"Each policy received {total:,} requests. Coverage excludes {cancelled} cancellations "
         "in each queued policy. Immediate updates finished before the stops.", 17, muted)
    box(42, 135, 1276, 1, ink)
    text(42, 171, "Tick time (ms)", 22, ink, 700)
    for i, (label, color) in enumerate((("P95", p95), ("P99", p99))):
        x = 462 + 110 * i
        box(x, 158, 26, 12, color)
        text(x + 35, 171, label, 17, ink, 700)
    box(749, 151, 1, 305, grid)
    text(779, 171, "Completed before deadline", 22, ink, 700)
    for x, label in [(1176, "P95 wait"), (1278, "P95 age")]:
        text(x, 171, label, 17, ink, 700, "middle")
        text(x, 203, "ticks", 15, muted, 400, "middle")
    for value in range(0, 26, 5):
        x = 232 + value * 17
        box(x, 213, 1, 243, grid)
        text(x, 203, value, 15, muted, 400, "middle")
    limit = 232 + 17 * (1000 / 60)
    svg.append(f'<line x1="{limit:.2f}" y1="213" x2="{limit:.2f}" y2="456" '
               'stroke="#8b5a24" stroke-width="2" stroke-dasharray="5 5"/>')
    for x, label, anchor in [(779, "0%", "start"), (937, "50%", "middle"), (1095, "100%", "end")]:
        text(x, 203, label, 15, muted, 400, anchor)
    for i, (label, case) in enumerate(zip(("Immediate", "Fixed ceiling", "Adaptive"), rows)):
        y = 244 + i * 90
        if i:
            box(42, y - 44, 1276, 1, grid)
        q = case["logical"]
        peak = case["looks_per_tick"]["max"]
        text(42, y - 2, label, 20, ink, 700)
        text(42, y + 22, f"Target {target} · peak {peak}" if i == 2 else f"Peak {peak} looks", 16, muted)
        for offset, key, color in [(-17, "p95", p95), (7, "p99", p99)]:
            ms = case["timing"]["godot"]["tick_us"][key] / 1000
            run.require(0 <= ms <= 25, "Extend the time axis")
            box(232, y + offset, 17 * ms, 13, color)
            text(241 + 17 * ms, y + offset + 12, f"{ms:.3f}", 16, ink, 600)
        denominator = q["requests"] - q["cancelled"]
        fraction = q["on_time"] / denominator
        text(779, y - 5, f"{q['on_time']:,} / {denominator:,}", 18, ink, 600)
        text(1095, y - 5, "100%" if fraction == 1 else f"{fraction:.1%}", 18, ink, 700, "end")
        box(779, y + 4, 316 * fraction, 24, fresh)
        if q["expired"]:
            box(779 + 316 * fraction, y + 4, 316 * (1 - fraction), 24, missed)
            text(779 + 158 * (1 + fraction), y + 21, f"{q['expired']:,} expired", 15, "#ffffff", 700, "middle")
        text(1176, y + 12, q["delay_ticks_served"]["p95"], 25, ink, 700, "middle")
        text(1278, y + 12, case["last_sample_age_ticks"]["p95"], 25, ink, 700, "middle")
    box(42, 478, 1276, 1, ink)
    text(42, 510, f"Adaptive exceeded {target} looks on {rows[2]['ticks_over_target']} of {ticks} ticks.", 18, ink, 700)
    text(42, 537, "The dashed line marks the full 60 Hz frame interval (16.667 ms).", 16, muted)
    text(779, 510, "Wait covers completed requests. Age covers known samples.", 16, ink, 600)
    unknown = " / ".join(f"{c['unknown_actor_ticks']:,}" for c in rows)
    text(779, 537, f"Age excludes {unknown} actor-ticks respectively.", 16, muted)
    svg.append("</svg>")
    return ("\n".join(svg) + "\n").encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare the chart without writing")
    data = render()
    if parser.parse_args().check:
        run.require(OUTPUT.read_bytes() == data, "Chart differs from measured results")
    else:
        OUTPUT.write_bytes(data)
    print("BURST_CHART_OK", run.sha(data))
