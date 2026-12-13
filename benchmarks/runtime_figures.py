"""Draw separate EN and ZH runtime figures from the two published Rain House timing logs."""
import argparse
from html import escape
from turns import BASE, ROOT, latency, read, require

OUT = ROOT / "docs/figures"
PAPER, INK, MUTED, GRID = "#faf7ef", "#143739", "#405e5d", "#d4dbd2"
TEAL, CLAY = "#11675e", "#ae4326"


def measurements():
    recorded = read(BASE / "summary.json")
    binary = read(BASE / "binary.json")["rows"]
    require(len(binary) == 80, "Expected four blocks of twenty calls")
    for i, row in enumerate(binary):
        require(row["reuse"] is (20 <= i < 60) and 0 <= row["cached"] < row["tokens"], "Cache order")
        require((row["cached"] > 0) == (20 < i < 60), "Expected one initial cache miss")
        require(type(row["us"]) is int and 0 < row["us"] <= 200000, "Classifier axis range")
    for use, key in ((False, "off"), (True, "on")):
        stats = latency([r["us"] for r in binary if r["reuse"] == use])
        require(stats == recorded["binary"][key], "Binary timing summary changed")
    budgets = read(BASE / "budgets.json")
    runs = []
    for count in (1, 2, 4):
        for group, label in (("limits", "cpu"), ("warmed", "warm")):
            run = budgets[group][str(count)]
            job, data = run["job"], run["data"]
            require(job["cores"] == count == job["affinityMask"].bit_count()
                    and job["jobAffinityMask"] == job["affinityMask"]
                    and job["cpuRate"] == 10000 * count // job["logicalCpus"], "CPU cap changed")
            rows = data["rows"]
            require(len(rows) == 32 and all(type(r["us"]) is int and r["us"] > 0 for r in rows), "Timing rows")
            callbacks = [r["us"] for r in rows if r["worker"]]
            search = {"model", "rejected", "timeout"}
            direct = latency([r["us"] for r in rows if not r["worker"] and r["provider"] not in search])
            retrieval = latency([r["us"] for r in rows if r["provider"] in search])
            require(len(callbacks) == 2 and max(callbacks) <= 350000 and direct["n"] == 20
                    and retrieval["n"] == 10, "Unexpected callback scale or sample counts")
            expected = recorded[label + str(count)]
            require(expected["reviewsUs"] == callbacks and expected["fast"] == direct
                    and expected["retrieval"] == retrieval and expected.get("warmUs", 0) == data["warmUs"],
                    "CPU timing summary changed")
            runs.append((count, data["warmUs"], callbacks, direct["p95Us"], retrieval["p95Us"]))
    return binary, runs


class Figure:
    def __init__(self, title, desc, height):
        self.svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="{height}" '
                    f'viewBox="0 0 1120 {height}" role="img" aria-labelledby="title desc">',
                    f'<title id="title">{escape(title)}</title><desc id="desc">{escape(desc)}</desc>',
                    f'<rect width="100%" height="100%" fill="{PAPER}"/>',
                    '<g font-family="Segoe UI, PingFang SC, Microsoft YaHei, sans-serif" '
                    'style="font-variant-numeric: tabular-nums">']
        self.text(34, 48, title, 32, 650)
        self.text(34, 83, desc, 20, color=MUTED)

    def text(self, x, y, value, size=19, weight=400, align="start", color=INK):
        self.svg.append(f'<text x="{x:g}" y="{y:g}" font-size="{size}" font-weight="{weight}" '
                        f'text-anchor="{align}" fill="{color}">{escape(str(value))}</text>')

    def line(self, x1, y1, x2, y2, color=GRID, width=1, dashed=False):
        dash = ' stroke-dasharray="5 4"' if dashed else ""
        self.svg.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
                        f'stroke="{color}" stroke-width="{width}"{dash}/>')

    def dot(self, x, y, color, radius=5):
        self.svg.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius}" fill="{color}"/>')

    def finish(self):
        return "\n".join([*self.svg, "</g>", "</svg>", ""])


def cache_chart(rows, t):
    f = Figure(t("二分类复用前缀，省下了多少时间？", "How much time did prefix reuse save?"),
               t("Qwen2.5-0.5B-Instruct Q4_K_M   /   4 个 CPU 线程   /   同一组 20 句，按关、开、开、关回放",
                 "Qwen2.5-0.5B-Instruct Q4_K_M   /   4 CPU threads   /   20 phrases each block, off–on–on–off"), 652)
    f.text(34, 135, t("每组 40 次", "40 per setting"), 19, 600)
    f.text(964, 135, t("中位数", "Median"), 19, 650, "end", TEAL)
    f.text(1086, 135, "P95", 19, 650, "end", CLAY)
    for tick in (0, 50, 100, 150, 200):
        x = 209 + tick * 3.05
        f.text(x, 135, str(tick) + (" ms" if tick == 200 else ""), 17, 400, "middle", MUTED)
        f.line(x, 149, x, 268)
    for use, y in ((False, 180), (True, 240)):
        stats = latency([r["us"] for r in rows if r["reuse"] == use])
        median, p95 = stats["medianUs"] / 1000, stats["p95Us"] / 1000
        f.text(34, y + 7, t("复用前缀", "Cache on") if use else t("关闭缓存", "Cache off"), 21, 600)
        end = 209 + 3.05 * p95
        f.line(209, y, end, y, "#c8dcd4", 23)
        f.line(209, y, 209 + 3.05 * median, y, TEAL, 23)
        f.line(end, y - 15, end, y + 15, CLAY, 4)
        f.text(964, y + 7, f"{median:.2f}", 23, 650, "end", TEAL)
        f.text(1086, y + 7, f"{p95:.2f}", 23, 650, "end", CLAY)
    f.line(34, 290, 1086, 290)
    f.text(34, 330, t("按调用顺序查看 80 次耗时", "All 80 calls in order"), 24, 650)
    hits = sum(r["cached"] > 0 for r in rows)
    f.text(1086, 330, t(f"命中 {hits} / 40 次，包含首次未命中", f"{hits} / 40 hits, including the initial miss in the sample"),
           18, 600, "end", TEAL)
    for tick in (0, 50, 100, 150, 200):
        y = 546 - 0.82 * tick
        f.text(108, y + 6, f"{tick} ms" if tick == 200 else tick, 17, 400, "end", MUTED)
        f.line(122, y, 1082, y)
    for i, row in enumerate(rows):
        x, y = 128 + i * 12, 546 - 0.82 * (row["us"] / 1000)
        if i % 20 == 0:
            if i:
                f.line(x - 6, 373, x - 6, 550, MUTED, 1, True)
            state = t("开启", "On") if row["reuse"] else t("关闭", "Off")
            f.text(x + 114, 581, f"{state}   ·   {i+1}–{i+20}", 18, 600, "middle")
        f.dot(x, y, CLAY if i == 20 else TEAL if row["reuse"] else MUTED, 6 if i == 20 else 4)
        if i == 20:
            f.line(x, y + 8, x + 19, y + 32, CLAY, 1.5)
            f.text(x + 25, y + 39, t("首次填充", "First fill") + f"  {row['us']/1000:.2f} ms", 18, 600, color=CLAY)
    f.text(34, 627, t("单位为毫秒。含分词、分类和 Godot 调用，排除模型加载。没有单独测量纯模型推理。",
                      "Milliseconds include tokenization, scoring and Godot calls. Loading is excluded. Model-only time was not measured."),
           17, color=MUTED)
    return f.finish()


def budget_chart(runs, t):
    f = Figure(t("预填充后，游戏要等多久才收到结果？", "How soon did the game receive a decision?"),
               t("Windows   /   每档 2 次独立启动，每次 32 句   /   60 FPS 上限   /   分类时限 300 毫秒",
                 "Windows   /   2 launches per CPU budget, 32 cases each   /   60 FPS cap   /   300 ms classifier deadline"), 788)
    f.text(34, 136, t("线程", "Threads"), 18, 600)
    f.text(140, 136, t("预填充", "Prefill"), 18, 600)
    for tick in range(0, 351, 50):
        x = 246 + 1.64 * tick
        f.text(x, 136, f"{tick} ms" if tick == 350 else tick, 17, 600, "middle", CLAY if tick == 300 else MUTED)
        f.line(x, 150, x, 416, CLAY if tick == 300 else GRID, 1.5 if tick == 300 else 1, tick == 300)
    for x, title in ((961, t("回调 1", "Call 1")), (1086, t("回调 2", "Call 2"))):
        f.text(x, 136, title, 18, 600, "end")
    for i, (threads, warm, pair, _, _) in enumerate(runs):
        y = 178 + (i // 2) * 92 + (i % 2) * 37
        color = TEAL if warm else CLAY
        if not warm:
            f.text(67, y + 26, threads, 25, 650, "middle")
        elif threads != 4:
            f.line(34, y + 28, 1086, y + 28)
        f.text(140, y + 7, t("有", "Yes") if warm else t("无", "No"), 19, 600, color=color)
        for j, us in enumerate(pair):
            end = 246 + 1.64 * us / 1000
            cy = y - 6 if not j else y + 6
            f.line(246, cy, end, cy, color, 7)
            f.text(961 + 125 * j, y + 7, f"{us/1000:.2f}", 21, 650, "end", color)
    f.text(34, 451, t("每行两条线按回调先后排列。未预填充时，第二次请求仍可能复用第一次的前缀。",
                      "Each pair shows both callbacks in order. A run without prefill can still reuse its first successful prefix."),
           18, color=MUTED)
    f.line(34, 477, 1086, 477)
    f.text(34, 519, t("预填充与其他路径单独计时（毫秒）", "Separate timings in the prefilled run (ms)"), 24, 650)
    f.text(34, 561, t("线程", "Threads"), 18, 600)
    cols = [(415, t("空闲预填充 × 1", "Idle prefill × 1")), (728, t("直达 P95 · 20 次", "Direct P95 · 20 calls")),
            (1086, t("检索 P95 · 10 次", "Retrieval P95 · 10 calls"))]
    for x, label in cols:
        f.text(x, 561, label, 19, 600, "end")
    for i, (count, warm, _, direct, search) in enumerate(runs[1::2]):
        y = 602 + i * 42
        f.line(34, y - 27, 1086, y - 27)
        f.text(67, y, count, 21, 600, "middle")
        for (x, _), us in zip(cols, (warm, direct, search), strict=True):
            f.text(x, y, f"{us/1000:.3f}", 21, 600, "end")
    f.text(34, 731, t("回调耗时含游戏等帧时间，可能晚于分类时限。每次仅两个回调，图中列出原值。",
                      "Callbacks include frame waits and can exceed the deadline. Both observations per run are shown individually."),
           17, color=MUTED)
    f.text(34, 760, t("直达路径只走游戏逻辑。预填充在模型加载后单独测量。没有单独测量纯模型推理。",
                      "Direct calls use game logic only. Prefill was timed after model loading. Model-only time was not measured."),
           17, color=MUTED)
    return f.finish()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare all four SVGs without writing")
    args = parser.parse_args()
    binary, runs = measurements()
    if not args.check:
        OUT.mkdir(parents=True, exist_ok=True)
    for lang in ("zh", "en"):
        def t(zh, en):
            return zh if lang == "zh" else en

        for name, svg in (("cache", cache_chart(binary, t)), ("budget", budget_chart(runs, t))):
            path = OUT / f"{name}-{lang}.svg"
            if args.check:
                require(path.read_bytes() == svg.encode("utf8"), f"Stale timing chart: {path}")
            else:
                path.write_bytes(svg.encode("utf8"))
    print("Verified four localized charts from 80 classifier calls and six 32-case CPU replays.")


if __name__ == "__main__":
    main()
