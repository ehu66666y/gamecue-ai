"""Build the paired Rain House chart from checked observations. No third-party graphics stack."""
import argparse
from pathlib import Path
from adaptive import DEST, ROOT, read, require, summarize

OUT = ROOT / "docs/adaptive-results.svg"


def render():
    data = summarize(DEST)
    require(data == read(DEST / "summary.json"), "Recompute or restore the archived summary")
    base, new = [data["runs"]["generate-" + k] for k in ("legacy", "adaptive")]
    bars = [("all", "All turns  /  全部"), ("compound", "Compound  /  复合"),
            ("action", "Action  /  动作"), ("stop", "Cancel  /  撤销"),
            ("aside", "Aside  /  闲聊"), ("narrative", "Narrative  /  叙述"),
            ("clarify", "Clarify  /  追问")]
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1050 720" role="img" aria-labelledby="title">',
           '<title id="title">Rain House · paired exact matches on simulated follow-ups / 雨夜小屋模拟口语对照</title>',
           '<rect width="1050" height="720" fill="#faf8ef"/>',
           '<g font-family="Segoe UI, Microsoft YaHei, sans-serif" fill="#15383a">',
           '<text x="40" y="49" font-size="29" font-weight="700">Rain House   /   1,024 turns   ·   雨夜小屋口语复测</text>',
           '<text x="40" y="81" font-size="17">BGE + Qwen available   ·   Same prompts and layouts   /   相同场景与输入，模型按需调用</text>']
    colors = ("#838d93", "#00695f")
    for i, color in enumerate(colors):
        x = 270 + 245*i
        svg.append(f'<rect x="{x}" y="105" width="24" height="12" fill="{color}"/>')
        svg.append(f'<text x="{x+32}" y="118" font-size="18">{"0.6 session" if not i else "0.7 adaptive"}</text>')
    svg.append('<text x="1008" y="118" font-size="17" text-anchor="end">Correct / 命中</text>')
    for j, (key, name) in enumerate(bars):
        y = 140 + 59*j
        svg.append(f'<text x="40" y="{y+24}" font-size="20">{name}</text>')
        for i,r in enumerate((base, new)):
            top, count, size = y+i*21, r[key]["correct"], r[key]["n"]
            svg.append(f'<rect x="270" y="{top}" width="510" height="13" fill="#e5e7dc"/>')
            svg.append(f'<rect x="270" y="{top}" width="{510*count/size:.2f}" height="13" fill="{colors[i]}"/>')
            svg.append(f'<text x="1008" y="{top+13}" text-anchor="end" font-size="17" font-weight="{400+300*i}">'
                       f'{count}/{size} · {100*count/size:.1f}%</text>')
    svg.append('<path d="M40 555H1010" stroke="#abc0b4"/>')
    stats = [("Wrong previews / 误提议",lambda r:r["all"]["wrongPreview"]),
             ("Executed / 未确认执行",lambda r:r["all"]["executed"]),
             ("P95 / 95 分位 · ms",lambda r:format(r["all"]["wallUs"]["p95"]/1000,".3f"))]
    for i,(label, metric) in enumerate(stats):
        x = 40+i*330
        svg.append(f'<text x="{x}" y="591" font-size="18">{label}</text>')
        svg.append(f'<text x="{x}" y="629" font-weight="700" font-size="28">{metric(base)} → {metric(new)}</text>')
    svg.extend(['<text x="40" y="665" font-size="16">Synthetic · one paired run · compound overlaps other rows · wall time includes frame waits</text>',
                '<text x="40" y="692" font-size="16">合成语料 · 配对单轮 · 复合句与其他分类重叠 · 墙钟时间包含等帧，不能代表单次模型推理速度</text>',
                '</g></svg>'])
    return "\n".join(svg)+"\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    if parser.parse_args().check:
        require(OUT.read_bytes()==render().encode(),"Outdated chart")
        print("Verified paired Rain House chart")
    else:
        OUT.write_text(render(), encoding="utf8", newline="\n")
