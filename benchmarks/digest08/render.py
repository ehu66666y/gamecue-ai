"""Render bilingual scorecards from checksummed observations, without a plotting dependency."""
import argparse
from html import escape
import json
from pathlib import Path
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
RESULTS = BASE / "results"
INK, BODY, FAINT = "#153744", "#355768", "#e3ebe8"
TEAL, OLD, RUST, WINE = "#006853", "#658594", "#934421", "#8e3231"


def load(name, report="summary"):
    return json.loads((RESULTS / f"2026-12-14-{name}08" / f"{report}.json").read_text("utf8"))


class Chart:
    def __init__(self, title, desc, tag, height):
        self.lines = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="960" height="{height}" '
            f'viewBox="0 0 960 {height}" role="img" aria-labelledby="title desc">',
            f'<title id="title">{escape(title)}</title>', f'<desc id="desc">{escape(desc)}</desc>',
            '<style>text{font-family:Inter,Segoe UI,Arial,PingFang SC,Microsoft YaHei,'
            'Noto Sans CJK SC,sans-serif;font-variant-numeric:tabular-nums}</style>',
            f'<rect width="960" height="{height}" fill="#fafbf8"/>',
        ]
        self.rect(0, 0, 7, height, TEAL)
        self.text(31, 43, title, 26, bold=True)
        self.text(930, 42, tag, 16, TEAL, True, "end")
        self.text(31, 74, desc, 17, BODY)

    def rect(self, x, y, w, h, color):
        if w > 0:
            self.lines.append(f'<rect x="{x}" y="{y}" width="{w:.2f}" height="{h}" fill="{color}"/>')

    def text(self, x, y, s, size=18, color=INK, bold=False, anchor="start"):
        self.lines.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{700 if bold else 400}" '
                          f'fill="{color}" text-anchor="{anchor}">{escape(str(s))}</text>')

    def bar(self, x, y, w, k, n, color=TEAL, thickness=11):
        if not (0 <= k <= n and n > 0):
            raise ValueError("Invalid range")
        self.rect(x, y, w, thickness, FAINT)
        self.rect(x, y, w * k / n, thickness, color)

    def contents(self):
        result = "\n".join([*self.lines, "</svg>", ""])
        ElementTree.fromstring(result)
        return result.encode("utf8")


def commands(zh):
    conditions = load("launch")["conditions"]
    prior, now = (conditions[key]["hosts"]["godot"]["all"] for key in ("prior", "novel"))
    for key in ("prior", "novel"):
        if conditions[key]["engineAgreement"]["differentDecisionRows"]:
            raise ValueError("Display engine results separately when they disagree")
    chart = Chart(
        "先看选对了多少，再看漏掉了多少" if zh else "How often did the companion get it right?",
        "同一批 256 条中英文新指令，Godot 与 Unity Mono 判定一致。只测首次建议。"
        if zh else "The same 256 new prompts in English and Chinese. Godot and Unity Mono agreed. First response only.",
        "G   /   GameCue AI", 379)
    for x, label in [(31, "判定" if zh else "Measure"), (255, "0 – 100%"), (678, "0.7"), (804, "0.8"),
                     (930, "0.8 比例" if zh else "0.8 rate")]:
        chart.text(x, 111, label, 16, BODY, True, "start" if x < 500 else "end")
    keys = [("exact", "总体判定正确", "Exact result"),
            ("actionPrecision", "已给建议中选对", "Correct if proposed"),
            ("activeRecall", "应给建议中选对", "Requested and found"),
            ("cancelRecall", "识别撤销", "Cancellations heard")]
    for index, (key, cn, en) in enumerate(keys):
        y = 144 + 48 * index
        a, b = prior[key], now[key]
        chart.text(31, y, cn if zh else en, 19)
        chart.bar(255, y - 16, 308, a["hits"], a["n"], OLD, 7)
        chart.bar(255, y - 5, 308, b["hits"], b["n"], TEAL)
        for x, item in [(678, a), (804, b)]:
            chart.text(x, y, f'{item["hits"]}/{item["n"]}', 19, BODY if item is a else TEAL, True, "end")
        chart.text(930, y, f'{100*b["hits"]/b["n"]:.1f}%', 20, INK, True, "end")
    old, new = prior["falseAction"], now["falseAction"]
    if new["n"] != old["n"]:
        raise ValueError("The two runs require the same negative prompts")
    n, f, g, m = new["n"], old["hits"], new["hits"], now["missedAction"]
    chart.rect(31, 314, 899, 1, "#c4d6cf")
    chart.text(31, 352, (f"{n} 条无需动作的请求，误预览从 {f} 次降至 {g} 次。0.8 另漏掉 {m} 个动作请求。"
                          if zh else f"Unwanted previews fell from {f} to {g} across {n} prompts. "
                          f"0.8 missed {m} requested actions."), 18, RUST, True)
    return chart


def context(zh):
    results = load("context", "attribute/report")["all"]
    advice = load("context", "advice/summary")["total"]
    for name in ("grammar", "bge", "selective"):
        if advice["policies"][name]["exact"] != results[name]["exact"]:
            raise ValueError(f"Incompatible observations for {name}")
    n, wanted = results["hybrid"]["n"], results["hybrid"]["wanted"]
    chart = Chart("多一个模型，能多找对几个目标？" if zh else "What helped on unfamiliar objects?",
                  (f"六个新环境，共 {n} 条合成请求，{wanted} 条需要动作。同一批观测比较不同组合。"
                   if zh else f"Six new environments. {wanted} of {n} synthetic requests needed an action. Same observations across policies."),
                  "T   /   GameCue AI", 498)
    for x, label in [(31, "信息来源" if zh else "Evidence"), (301, "总体判定正确" if zh else "Exact results"),
                     (706, "选对" if zh else "Found"), (814, "漏掉" if zh else "Missed"), (930, "误提议" if zh else "Wrong")]:
        chart.text(x, 109, label, 16, BODY, True, "start" if x < 500 else "end")

    policies = [
        ("grammar", "名称和规则", "Names and rules"),
        ("bge", "加 BGE", "Add BGE"),
        ("selective", "BGE 拿不准时复核", "Review after BGE declines"),
        ("all", "全部可复核项交给 Qwen", "Qwen on all eligible turns"),
        ("aliases", "名称加属性词", "Names + attributes"),
        ("scene", "名称、属性词和位置", "Add positions"),
        ("hybrid", "BGE 拿不准时查场景", "Scene after BGE declines"),
        ("hybrid_selective", "剩余疑问再复核", "Review remaining doubts"),
    ]
    for i, (key, cn, en) in enumerate(policies):
        if key == "all":
            data = advice["policies"]["all"]
            missed, wrong = data["missed_previews"], data["false_previews"]
            exact, found = data["exact"], wanted - missed - data["wrong_targets"]
            proposed = data["routes"]["preview"]
        else:
            data = results[key]
            if data["wanted"] != wanted or data["n"] != n or data["mistarget"]:
                raise ValueError("Report changed denominators or misdirected previews separately")
            exact, found, missed, wrong = (data[k] for k in ("exact", "correct", "missed", "wrong"))
            proposed = data["proposed"]
        if found + missed != wanted or found + wrong != proposed:
            raise ValueError("Inconsistent proposal counts")
        y = 144 + i * 39
        emphasis = key == "hybrid"
        chart.text(31, y, cn if zh else en, 18, TEAL if emphasis else INK, emphasis)
        chart.bar(301, y - 12, 209, exact, n, TEAL if emphasis else OLD, 12)
        chart.text(606, y, f"{exact}/{n}", 18, INK, emphasis, "end")
        for x, val, color in [(706, found, TEAL), (814, missed, BODY), (930, wrong, WINE if wrong else BODY)]:
            chart.text(x, y, val, 19, color, True, "end")
    chart.rect(31, 436, 899, 1, "#c4d6cf")
    chart.text(31, 470, "误提议单独计数。混合方案由已记录的决策复算，未测端到端延迟。"
               if zh else "Wrong proposals count separately. Combined decisions were replayed without end-to-end timing.", 18, RUST)
    return chart


def batches(zh):
    frames = json.loads((BASE / "frames08/results/report.json").read_text("utf8"))
    n = frames["inputs"]["samples"]
    chart = Chart("八个角色一起请求时的帧预算" if zh else "When eight actors ask together",
                  (f"Godot 4.8 开发构建，每名角色可见 128 个对象。每种条件 {n} 批，整批 P95 毫秒。"
                   if zh else f"Godot 4.8 development builds. 128 visible items per actor. P95 in milliseconds over {n} batches per arm."),
                  "128 × 8   /   GameCue AI", 452)
    columns = [(718, "before", "原版", "Before"), (822, "after", "更新", "Update"),
               (930, "prepared", "登记", "Prepared")]
    chart.text(31, 116, "处理范围" if zh else "Work per batch", 16, BODY, True)
    for x, key, cn, en in columns:
        chart.text(x, 116, cn if zh else en, 16, BODY, True, "end")
    start, width = 234, 383
    limit = 160
    ref = start + width * (1000 / 60) / limit
    chart.text(ref, 116, "16.67 ms", 16, RUST, True, "middle")
    chart.text(start + width, 116, f"{limit} ms", 16, BODY, True, "end")
    rows = [("direct", "静态行", "Static rows"), ("dynamic", "动态行", "Dynamic rows"),
            ("sense", "静态行加感知", "Static + sensing"),
            ("sense_dynamic", "动态行加感知", "Dynamic + sensing")]
    for i, (path, cn, en) in enumerate(rows):
        y = 159 + 60 * i
        chart.text(31, y, cn if zh else en, 18, INK, i > 1)
        for j, (x, key, *_labels) in enumerate(columns):
            value = frames["us"][path + "/8"][key]["wall"][1] / 1000
            color = [OLD, "#466781", TEAL][j]
            chart.bar(start, y - 25 + 14*j, width, value, limit, color, 10)
            chart.text(x, y, f"{value:.2f}", 18, INK if value < 1000/60 else RUST, j == 2, "end")
    chart.rect(ref, 126, 2, 235, RUST)
    chart.rect(31, 375, 899, 1, "#c4d6cf")
    chart.text(31, 405, "竖线是 60 帧下整帧的时长。含筛选、请求、确认、回执与重试，不含渲染和物理。"
               if zh else "Line = one entire frame at 60 Hz. Includes selection, requests, confirmation, settlement and retry.", 17, BODY)
    chart.text(31, 430, "登记复用静态描述。每轮重建数据时，登记开销很难摊薄。"
               if zh else "Rendering and physics excluded. Preparing static rows pays off less when every row changes.", 17, BODY)
    return chart


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare against the archived SVGs")
    args = parser.parse_args()
    for render in (commands, context, batches):
        for lang in ("en", "zh"):
            target = HERE / f"{render.__name__}-{lang}.svg"
            data = render(lang == "zh").contents()
            if args.check:
                if target.read_bytes() != data:
                    raise SystemExit(f"Stale chart: {target.name}")
            else:
                target.write_bytes(data)
    print("Checked six English and Chinese scorecards." if args.check else "Wrote six scorecards.")


if __name__ == "__main__":
    main()
