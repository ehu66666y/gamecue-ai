"""Draw the two small scorecards from the recorded transfer runs, offline."""

import argparse
from html import escape
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent
TRIALS = ((9, "evidence", ""), (10, "transfer/3ab", "3"), (11, "transfer/3cd", "3"), (12, "transfer/3ef", "3"),
          (13, "transfer/3gh", "3"),
          (14, "transfer/3ij", "3"),
          (15, "transfer/3kl", "3"),
          (16, "transfer/3mn", "3"),
          (17, "transfer/3op", "3"))
HOSTS = (("dotnet", ".NET 10"), ("godot", "Godot 4.8"), ("unity", "Unity Mono"))
INK, DIM = "#112f38", "#385867"
TEAL, AMBER, GREY = "#007263", "#b94d21", "#648295"
PAPER = "#f9f8f3"


def chart(zh, version, folder, prefix):
    source = ROOT / folder
    prior = version - 1

    def tr(en, cn):
        return cn if zh else en

    def line(x1, y1, x2, y2, stroke="#cedbd7", width=1, dash=False):
        extra = ' stroke-dasharray="4 5"' if dash else ''
        svg.append(f'<path d="M{x1} {y1} L{x2} {y2}" stroke="{stroke}" stroke-width="{width}"{extra}/>')

    def label(x, y, value, size=18, color=INK, weight=400, anchor="start"):
        svg.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" '
                   f'font-weight="{weight}" fill="{color}">{escape(str(value))}</text>')

    def bar(x, y, width, height, color):
        svg.append(f'<rect x="{x}" y="{y}" width="{width:.2f}" height="{height}" fill="{color}"/>')

    metric = json.loads((source / "results.json").read_bytes())["sets"]
    paired = json.loads((source / "paired.json").read_bytes())["sets"]
    groups = sorted(metric)
    title = tr("Eight unseen scenes", "八个新场景")
    info = tr("Opening and follow-up scores, then P95 by host. First observations only.",
              "依次显示首句、跟进和各运行环境的 P95。只计首次采集。")
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="618" viewBox="0 0 1040 618" role="img">',
           f'<title>{title}</title><desc>{info}</desc>',
           f'<rect width="1040" height="618" fill="{PAPER}"/>',
           '<g font-family="system-ui,Segoe UI,Microsoft YaHei,sans-serif">']
    label(36, 46, title, 30, weight=700)
    label(1002, 45, f"GAMECUE AI   /   PREVIEW {version}", 16, DIM, 600, "end")
    label(36, 80, tr("Exact route, action and object. Each decision counts once, across all hosts.",
                     "路由、动作和物体必须同时正确。三个环境重复执行，每条只计一次。"), 18, DIM)
    line(36, 102, 1002, 102)

    for x, stage, total, heading in [(36, "reader", 256, tr("Opening", "首句")),
                                      (533, "port", 96, tr("Follow-up", "跟进"))]:
        label(x, 137, heading, 22, weight=700)
        for i, g in enumerate(groups):
            base = metric[g]["hosts"]["dotnet"]
            before = base["base"] if stage == "reader" else paired[g]["dotnet"]["base"]["control"]
            now = base[stage]
            for j,(color, hit, tag) in enumerate(((GREY, before["exact"], str(prior)),(TEAL, now["exact"], str(version)))):
                y = 163 + i * 73 + j * 26
                if j == 0:
                    label(x, y + 24, prefix + g, 20, weight=700)
                label(x + 43, y + 6, "P" + tag, 15, DIM)
                bar(x + 82, y - 7, 262, 13, "#e0e8e4")
                bar(x + 82, y - 7, 262 * hit / total, 13, color)
                label(x + 360, y + 6, f"{hit}/{total}", 17, color, 650)
    label(36, 308, tr(f"P{prior} and P{version} used the same inputs. Bars start at zero.", f"P{prior} 和 P{version} 使用同一批输入。条形从零开始。"), 16, DIM)
    line(36, 327, 1002, 327)

    label(36, 366, tr("Opening P95 in milliseconds", "首句 P95，单位为毫秒"), 23, weight=700)
    label(1002, 364, tr(f"P{version}   /   One process per set and host", f"P{version}   /   每组在各环境单独启动"), 16, DIM, anchor="end")
    values = [metric[g]["hosts"][h]["reader"]["us"]["p95"] / 1000 for g in groups for h,_ in HOSTS]
    scale = 0.25 * max(5, int(max(values)*4) + 1)
    for j, g in enumerate(groups):
        x = 36 + j*497
        label(x, 404, prefix + g, 19, weight=700)
        for i,(h,name) in enumerate(HOSTS):
            y = 434 + i * 37
            v = metric[g]["hosts"][h]["reader"]["us"]["p95"] / 1000
            passed = metric[g]["hosts"][h]["reader"]["gates"]["p95"]
            color = TEAL if passed else AMBER
            label(x, y + 5, name, 17, DIM)
            bar(x + 120, y - 9, 242, 14, "#e0e8e4")
            bar(x + 120, y - 9, 242 * v / scale, 14, color)
            label(x + 375, y + 5, f"{v:.4f}", 17, color, 650)
        limit = x + 120 + round(242/scale)
        line(limit, 414, limit, 521, INK, 1.6, True)
        label(limit, 404, "1 ms", 15, anchor="middle")
    line(36, 540, 1002, 540)
    label(36, 570, tr("Includes the first query. Excludes initialization, rendering and story inference.",
                      "含第一次读句。初始化、渲染和剧情模型推理单独计时。"), 17, DIM)
    label(36, 596, tr("Synthetic English and Chinese. The 1 ms line tests latency only. See the safety checks below.",
                      "中英合成对话。1 毫秒虚线只代表延迟要求，误建议与执行权限另计。"), 17, DIM)
    svg.extend(["</g>", "</svg>"])
    return ("\n".join(svg) + "\n").encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for version, folder, prefix in TRIALS:
        for lang in ("en", "zh"):
            current = version == TRIALS[-1][0]
            target = (ROOT / f"transfer-{lang}.svg" if current else
                      ROOT / "history" / f"preview{version}-{lang}.svg")
            content = chart(lang == "zh", version, folder, prefix)
            if args.check:
                if content != target.read_bytes():
                    raise SystemExit("Regenerate " + target.name)
            else:
                target.write_bytes(content)
