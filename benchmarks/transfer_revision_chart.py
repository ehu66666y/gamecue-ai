"""Bilingual paired gains and regressions for the second transfer panel."""

from xml.sax.saxutils import escape

if __package__:
    from .transfer_chart import GODOT, INK, LABELS, LINE, MUTED, PAPER, UNITY, fraction
else:
    from transfer_chart import GODOT, INK, LABELS, LINE, MUTED, PAPER, UNITY, fraction


GAIN, LOSS = GODOT, UNITY


def render(summary):
    parts = []
    add = parts.append

    def text(x, y, value, size=18, color=INK, weight=400, anchor="start", css=""):
        add(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}"'
            f' text-anchor="{anchor}" class="{css}">{escape(str(value))}</text>')

    def line(x1, y1, x2, y2, stroke=LINE, width=1):
        add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="{width}"/>')

    def pair(x, y, old, new, changes):
        text(x + 61, y, f'{old} → {new}', 18, INK, 600, "middle")
        middle = x + 259
        line(middle - 76, y - 6, middle + 76, y - 6, LINE, 2)
        for name, sign, color in (("lost", -1, LOSS), ("gained", 1, GAIN)):
            count = changes[name]
            marker = ("−" if sign < 0 else "+") if count else ""
            text(middle + sign * 113, y, marker + str(count), 18, color if count else MUTED, 600, "middle")
            if count:
                end = round(middle + sign * 76 * count / changes["n"], 3)
                line(middle, y - 6, end, y - 6, color, 9)
        line(middle, y - 15, middle, y + 3, INK)

    hosts = ("godot", "unity")
    arms = ("baseline", "candidate")
    mode = ("HELD-OUT B  /  留出测试 B" if summary["mode"] == "capture"
            else "PRIVATE MOCKS  /  调试用模拟数据")
    worlds = summary["worldOrder"]
    total = summary["changes"]["godot"]["all"]["n"]
    text(56, 48, "GAMECUE AI  /  0.7  /  TRANSFER B", 17, GAIN, 700, css="kicker")
    text(1336, 48, mode, 17, LOSS, 700, "end")
    line(56, 68, 1336, 68, INK, 2)
    text(54, 131, "Two readers, one panel", 54, weight=700, css="title")
    text(1336, 129, "新旧版本同题对照", 41, weight=700, anchor="end")
    text(56, 170, f"{len(worlds)} new synthetic worlds  /  {total} paired requests  /  A original  →  B revision",
         19, MUTED)
    text(1336, 170, f"{len(worlds)} 个新合成场景  /  同一批 {total} 条请求  /  A 旧版  →  B 修订版",
         18, MUTED, anchor="end")
    line(56, 194, 1336, 194)

    header = (
        (56, "Runtime", "运行环境"), (396, "Exact", "精确命中"), (595, "Action recall", "动作召回"),
        (749, "Cancel", "取消命中"), (941, "False action", "非动作误触发"),
        (1142, "Wrong action", "动作请求误判"), (1336, "Ask p95", "微秒  µs"),
    )
    for x, en, zh in header:
        anchor = "start" if x == 56 else "end"
        text(x, 225, en, 19, INK, 700, anchor)
        text(x, 249, zh, 16, MUTED, 400, anchor)
    for i, host in enumerate(hosts):
        for j, arm in enumerate(arms):
            m = summary[arm]["hosts"][host]["all"]
            y = 288 + 83 * i + 35 * j
            color, weight = (MUTED, 400) if j == 0 else (INK, 700)
            text(56, y, ("Godot 4.8", "Unity 2022.3 Mono")[i], 20, color, weight)
            text(267, y, ("A", "B")[j], 20, color, weight, "end")
            cells = [fraction(m[k]) for k in ("exact", "activeRecall", "cancelRecall",
                                               "falseAction", "wrongAction")]
            cells.append(f'{m["askUs"]["p95"]:,.1f}')
            for (x, _, _), cell in zip(header[1:], cells):
                text(x, y, cell, 20, color, weight, "end")
        line(56, y + 18, 1336, y + 18)

    text(56, 475, "Paired changes  /  逐题变化", 27, weight=700)
    text(1336, 475, "Exact hits  A → B  /  命中数由旧版到修订版", 18, MUTED, anchor="end")
    positions = (453, 909)
    for x, host in zip(positions, ("Godot 4.8", "Unity 2022.3 Mono")):
        line(x, 494, x + 427, 494, INK, 1.5)
        text(x + 61, 522, "A → B", 17, MUTED, 600, "middle")
        text(x + 146, 522, "退步", 16, LOSS, 700, "middle")
        text(x + 259, 522, host, 16, INK, 700, "middle")
        text(x + 372, 522, "新增", 16, GAIN, 700, "middle")
    text(405, 522, "n", 18, MUTED, 600, "end")
    text(56, 522, "Case counts  /  请求数", 18, MUTED)

    def comparison(section, key, label, y):
        if section == "world":
            text(56, y, label, 16, css="code")
        else:
            text(56, y, label, 18, weight=700 if section == "all" else 400)
        for i, (x, host) in enumerate(zip(positions, hosts)):
            def select(table):
                return table[section][key] if key else table[section]

            change = select(summary["changes"][host])
            if i == 0:
                text(405, y, change["n"], 18, MUTED, anchor="end")
            old, new = (select(summary[arm]["hosts"][host])["exact"]["hits"] for arm in arms)
            pair(x, y, old, new, change)

    y = 562
    comparison("all", None, "All turns  ·  全部", y)
    sections = [
        ("world", "World  /  游戏场景", worlds),
        ("language", "Language  /  语言", ("zh", "en")),
        ("group", "Request type  /  请求类别", ("named", "offered", "spatial", "repair",
                                               "cancel", "report", "ambiguous", "aside")),
    ]
    for section, label, keys in sections:
        present = [key for key in keys if key in summary["changes"]["godot"][section]]
        if not present:
            continue
        y += 49
        line(56, y - 24, 1336, y - 24, MUTED)
        text(56, y, label, 18, weight=700)
        for x in positions:
            text(x + 146, y, "Lost", 16, LOSS, 600, "middle")
            text(x + 372, y, "Gained", 16, GAIN, 600, "middle")
        for key in present:
            y += 38
            comparison(section, key, key if section == "world" else LABELS[key], y)

    line(56, y + 23, 1336, y + 23, INK, 2)
    text(56, y + 56, "Lost = correct only on A. Gained = correct only on B. Each half-bar spans 0–100% of that row.",
         18, MUTED)
    text(56, y + 85, "退步为旧版答对、修订版答错。新增为旧版答错、修订版答对。两侧条长分别按该行总数折算。",
         18, MUTED)
    text(1336, y + 56, "Preview only. No game effects tested.", 17, MUTED, anchor="end")
    text(1336, y + 85, "仅测预览，未执行游戏动作。", 17, MUTED, anchor="end")
    height = y + 119
    desc = " ".join(f'{host} gained {summary["changes"][host]["all"]["gained"]} '
                    f'and lost {summary["changes"][host]["all"]["lost"]}.' for host in hosts)
    head = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1392 {height}" width="1392" height="{height}"'
        ' role="img" aria-labelledby="title desc">',
        f'<title id="title">GameCue 0.7 · Two readers, one panel · 新旧版本同题对照 · {mode}</title>',
        f'<desc id="desc">{total} paired requests. {desc} 两版都使用第二组题。</desc>',
        '<style>text{font-family:Arial,"Microsoft YaHei","PingFang SC","Noto Sans CJK SC",sans-serif;'
        'font-variant-numeric:tabular-nums}.title{font-family:Georgia,"Times New Roman",serif}'
        '.code{font-family:Consolas,"Liberation Mono",monospace}.kicker{letter-spacing:2px}</style>',
        f'<rect width="1392" height="{height}" fill="{PAPER}"/>',
    ]
    return "\n".join([*head, *parts, "</svg>", ""])
