"""Dependency-free, deterministic bilingual figure for transfer_eval.py."""

from xml.sax.saxutils import escape


INK = "#192d30"
MUTED = "#4e6466"
PAPER = "#fbfaf5"
LINE = "#ccd3ce"
GODOT = "#006e70"
UNITY = "#a34523"
LABELS = {
    "zh": "Chinese  ·  中文", "en": "English  ·  英文",
    "named": "Named action  ·  明示动作与目标",
    "offered": "Offered action  ·  承接提议",
    "spatial": "Spatial reference  ·  空间指代",
    "repair": "Correction  ·  改口",
    "cancel": "Cancellation  ·  取消",
    "report": "Report  ·  陈述",
    "ambiguous": "Ambiguous  ·  需澄清",
    "aside": "Aside  ·  旁白",
}


def fraction(stat):
    return f'{stat["hits"]} / {stat["n"]}'


def render(summary):
    hosts = [summary["hosts"][key] for key in ("godot", "unity")]
    worlds = summary["worldOrder"]
    sections = [
        ("world", "World  /  游戏场景", worlds),
        ("language", "Language  /  语言", ("zh", "en")),
        ("group", "Request type  /  请求类别", ("named", "offered", "spatial", "repair",
                                               "cancel", "report", "ambiguous", "aside")),
    ]
    parts = []
    add = parts.append

    def text(x, y, value, size=19, color=INK, weight=400, anchor="start", css=""):
        add(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}"'
            f' text-anchor="{anchor}" class="{css}">{escape(str(value))}</text>')

    def line(x1, y1, x2, y2, stroke=LINE, width=1):
        add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="{width}"/>')

    def symbol(host, x, y):
        if host == 0:
            add(f'<circle cx="{x}" cy="{y}" r="5.5" fill="{GODOT}"/>')
        else:
            add(f'<path d="M{x} {y}m0 -7 7 7 -7 7 -7 -7z" fill="{UNITY}"/>')

    def scale(pct):
        return round(460 + pct * 5.4, 3)

    def plot(host, y, stat):
        color = (GODOT, UNITY)[host]
        lo, hi = map(scale, stat["wilson95"])
        line(lo, y, hi, y, color, 3)
        for x in (lo, hi):
            line(x, y - 4, x, y + 4, color, 2)
        symbol(host, scale(stat["pct"]), y)

    mode = ("HELD-OUT  /  留出测试" if summary["mode"] == "capture"
            else "PRIVATE TOY DATA  /  调试用模拟数据")
    total = hosts[0]["all"]["exact"]["n"]
    text(56, 48, "GAMECUE AI  /  0.7  /  TRANSFER", 17, GODOT, 700, css="kicker")
    text(1336, 48, mode, 17, UNITY, 700, "end")
    line(56, 68, 1336, 68, INK, 2)
    text(54, 131, "Cross-game commands", 54, weight=700, css="title")
    text(1336, 129, "跨游戏指令识别", 41, weight=700, anchor="end")
    text(56, 170, f"{len(worlds)} synthetic worlds   /   {total} paired turns   /   One pass", 20, MUTED)
    text(1336, 170, f"{len(worlds)} 个合成场景   /   {total} 条配对请求   /   各回放一次",
         19, MUTED, anchor="end")
    line(56, 194, 1336, 194)

    header = (
        (56, "Runtime", "运行环境"), (396, "Exact", "精确命中"), (595, "Action recall", "动作召回"),
        (749, "Cancel", "取消命中"), (941, "False action", "非动作误触发"),
        (1142, "Wrong target", "选错对象"), (1336, "Ask p95", "微秒  µs"),
    )
    for x, en, zh in header:
        anchor = "start" if x == 56 else "end"
        text(x, 225, en, 19, INK, 700, anchor)
        text(x, 249, zh, 16, MUTED, 400, anchor)
    for i, record in enumerate(hosts):
        m = record["all"]
        y = 289 + i * 42
        symbol(i, 64, y - 7)
        text(85, y, ("Godot 4.8", "Unity 2022.3 Mono")[i], 21, (GODOT, UNITY)[i], 700)
        cells = [fraction(m[key]) for key in ("exact", "activeRecall", "cancelRecall", "falseAction")]
        cells += [f'{m["wrongTarget"]} / {m["activeRecall"]["n"]}', f'{m["askUs"]["p95"]:,.1f}']
        for (x, _, _), cell in zip(header[1:], cells):
            text(x, y, cell, 21, INK, 600, "end")
    line(56, 354, 1336, 354)
    paired = summary["paired"]
    text(56, 385, "Same decision  /  双端决策一致", 18, MUTED)
    text(350, 385, fraction(paired["agreement"]), 20, INK, 700)
    text(1336, 385, f'Godot only  /  仅 Godot 命中  {len(paired["godotOnly"])}'
                    f'    ·    Unity only  /  仅 Unity 命中  {len(paired["unityOnly"])}',
         18, MUTED, anchor="end")

    text(56, 444, "Exact decisions  /  精确命中率", 27, weight=700)
    text(1336, 444, "Whiskers  /  95% Wilson 区间", 18, MUTED, anchor="end")
    y = 493
    for section, title, keys in sections:
        present = [key for key in keys if key in hosts[0][section]]
        if not present:
            continue
        line(56, y - 26, 1336, y - 26, MUTED)
        text(56, y, title, 18, INK, 700)
        text(407, y, "n", 18, MUTED, 600, "end")
        for pct in range(0, 101, 25):
            x = scale(pct)
            text(x, y, str(pct) + "%", 16, MUTED, 400, "middle")
            line(x, y + 10, x, y + 8 + 42 * len(present), LINE)
        for h, x in enumerate((1171, 1336)):
            symbol(h, x - 85, y - 6)
            text(x, y, ("Godot", "Unity")[h], 18, (GODOT, UNITY)[h], 700, "end")
        for key in present:
            y += 42
            stats = [host[section][key]["exact"] for host in hosts]
            if section == "world":
                text(56, y, key, 16, css="code")
            else:
                text(56, y, LABELS[key], 18)
            text(407, y, stats[0]["n"], 18, MUTED, anchor="end")
            for h, x in enumerate((1171, 1336)):
                stat = stats[h]
                plot(h, y - 13 + 13 * h, stat)
                text(x, y, f'{stat["hits"]}   ·   {stat["pct"]:.1f}%', 18, INK, 600, "end")
        y += 59
    line(56, y - 24, 1336, y - 24, INK, 2)
    text(56, y + 7, "Rows show hits and percent. Intervals describe this grouped sample only.", 18, MUTED)
    text(56, y + 35, "每列显示命中数和占比。区间仅描述本组样本。两端只生成预览，不调用确认或结算。", 18, MUTED)
    text(1336, y + 7, "Ask only. No confirmation or settlement.", 18, MUTED, anchor="end")
    height = y + 72
    preamble = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1392 {height}" width="1392" height="{height}"'
        ' role="img" aria-labelledby="title desc">',
        f'<title id="title">GameCue 0.7 · Cross-game commands · 跨游戏指令识别 · {mode}</title>',
        f'<desc id="desc">{total} paired requests. Godot {fraction(hosts[0]["all"]["exact"])} exact. '
        f'Unity Mono {fraction(hosts[1]["all"]["exact"])} exact. 每条请求按动作、对象和路由严格计分。</desc>',
        '<style>text{font-family:Arial,"Microsoft YaHei","PingFang SC","Noto Sans CJK SC",sans-serif;'
        'font-variant-numeric:tabular-nums}.title{font-family:Georgia,"Times New Roman",serif}'
        '.code{font-family:Consolas,"Liberation Mono",monospace}.kicker{letter-spacing:2px}</style>',
        f'<rect width="1392" height="{height}" fill="{PAPER}"/>',
    ]
    return "\n".join([*preamble, *parts, "</svg>", ""])
