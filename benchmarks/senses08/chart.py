"""One self-contained, labelled SVG. Both themes share the same log axis."""
import math
from xml.etree import ElementTree

import cases
from capture import HOSTS

LANES = (0, 5, 8, 9, 10, 11)
TITLES = {"net": ".NET 10", "mono": "Unity Mono", "godot": "Godot 4.8"}


def render(report):
    panels = report["hosts"]
    points = [panels[h]["timings"][cases.SCENES[i]]["total_us"][q] / 1000
              for h in HOSTS for i in LANES for q in ("50", "95")]
    begin = min(-2, math.floor(math.log10(min(points))))
    end = max(2, math.ceil(math.log10(max(points))))

    def x(ms):
        return 248 + (math.log10(ms) - begin) * 596 / (end - begin)

    n = panels["net"]["timings"]["quiet"]["n"]
    reference = x(1000 / 60)
    body = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 918" width="1100" height="918" '
        'role="img" aria-labelledby="t d" xml:lang="en">',
        '<title id="t">Eight actors on one thread · 8 个角色的单线程感知耗时</title>',
        '<desc id="d">Measured milliseconds per batch on a logarithmic scale. '
        'Dots show medians, diamonds show 95th percentiles. ',
        *[f'{TITLES[h]} at 128 stations and 32 cues, P95 '
          f'{panels[h]["timings"]["saturated"]["total_us"]["95"]/1000:.3f} ms. ' for h in HOSTS],
        'Renderer, physics, language and startup are excluded.</desc>',
        """<style>
        text{font-family:'Segoe UI','Noto Sans CJK SC','Microsoft YaHei',sans-serif;fill:#152e37;
          font-size:15px;font-variant-numeric:tabular-nums}
        .bg{fill:#fbfaf5}.sub{fill:#435967}.axis{stroke:#c5d2d0;stroke-width:1}
        .guide{fill:#963623}.budget{stroke:#963623;stroke-dasharray:4 5;stroke-width:1.6}
        .link{stroke:#007265;stroke-width:3}.dot{fill:#007265}
        .end{stroke:#007265;stroke-width:2.4;fill:#fbfaf5}
        .big{font-size:27px;font-weight:700}.head{font-size:16px;font-weight:700}
        .small{font-size:14px}.num{text-anchor:end}.center{text-anchor:middle}
        @media(prefers-color-scheme:dark){
          text{fill:#f2f4ee}.bg{fill:#112531}.sub{fill:#c3d5dc}.axis{stroke:#3e5662}
          .guide{fill:#ffae92}.budget{stroke:#ffae92}.link,.end{stroke:#64e1ba}
          .dot{fill:#64e1ba}.end{fill:#112531}
        }</style>""",
        '<rect class="bg" width="1100" height="918"/>',
        '<text class="big" x="32" y="44">Eight actors on one thread   /   8 个角色的单线程感知耗时</text>',
        f'<text class="sub" x="32" y="74">{n} batches per row   ·   Elapsed ms, log scale   /   每行 {n} 批，毫秒，对数坐标</text>',
        '<circle class="dot" cx="898" cy="67" r="5"/><text x="911" y="73">P50</text>',
        '<path class="end" d="M992 61l6 6-6 6-6-6Z"/><text x="1006" y="73">P95</text>',
        '<text class="head" x="32" y="118">Runtime</text><text class="head num" x="198" y="118">Items</text>',
        '<text class="head num" x="958" y="118">P50 ms</text><text class="head num" x="1066" y="118">P95 ms</text>',
    ]
    for p in range(begin, end + 1):
        px = x(10 ** p)
        body += [f'<path class="axis" d="M{px:.1f} 131V803"/>',
                 f'<text class="small center sub" x="{px:.1f}" y="118">{10 ** p:g}</text>']
    body.append(f'<path class="budget" d="M{reference:.1f} 131V803"/>')
    for lane, host in enumerate(HOSTS):
        top = 132 + lane * 224
        body += [f'<path class="axis" d="M32 {top}H1068"/>',
                 f'<text class="head" x="32" y="{top+31}">{TITLES[host]}</text>']
        for row, i in enumerate(LANES):
            data = panels[host]["timings"][cases.SCENES[i]]["total_us"]
            a, b = data["50"] / 1000, data["95"] / 1000
            y = top + 26 + row * 34
            label = "128 + 32*" if i == 11 else cases.WIDTHS[i]
            body += [f'<text class="num" x="198" y="{y+5}">{label}</text>',
                     f'<path class="link" d="M{x(a):.1f} {y}H{x(b):.1f}"/>',
                     f'<path class="end" d="M{x(b):.1f} {y-6}l6 6-6 6-6-6Z"/>',
                     f'<circle class="dot" cx="{x(a):.1f}" cy="{y}" r="4.6"/>',
                     f'<text class="num" x="958" y="{y+5}">{a:.3f}</text>',
                     f'<text class="num head" x="1066" y="{y+5}">{b:.3f}</text>']
    body += [
        '<path class="axis" d="M32 803H1068"/>',
        '<text class="guide" x="32" y="835">Dashed line   /   虚线　16.67 ms per full frame at 60 Hz   ·   60 Hz 下的整帧时长</text>',
        '<text class="sub" x="32" y="864">* 128 visible stations + 32 anonymous cues per actor   /   每个角色可见 128 个物件，另有 32 条匿名线索</text>',
        '<text class="sub" x="32" y="892">Selection + evidence + perception. No rendering or physics.   /   仅计筛选、构造证据和感知，不含渲染或物理模拟。</text>',
        '</svg>']
    svg = ("\n".join(line.rstrip() for line in body) + "\n").encode()
    ElementTree.fromstring(svg)
    return svg
