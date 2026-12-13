"""Rebuild the localized GitHub overview figures from published 0.3–0.5 records."""
import argparse
from pathlib import Path
import json
from html import escape

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "benchmarks/results"
OUT = ROOT / "docs/figures"


def read(name):
    return json.loads((DATA / ("2026-12-13-" + name + ".json")).read_text("utf-8"))


def figure(title, subtitle, labels, rows, total, unit, footnote):
    width = 1000
    height = 202 + len(rows)*62
    colors = ("#11675e", "#bc4728", "#d5b072")
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img">',
           f'<title>{escape(title)}</title><desc>{escape(subtitle)}</desc>',
           '<rect width="100%" height="100%" fill="#faf7ef"/>',
           '<g font-family="Segoe UI, PingFang SC, Microsoft YaHei, sans-serif" fill="#143739">']

    def text(x,y,s,px,weight=400,align="start"):
        svg.append(f'<text x="{x}" y="{y}" font-size="{px}" text-anchor="{align}" font-weight="{weight}">{escape(str(s))}</text>')

    text(30,43,title,30,650)
    text(30,77,subtitle,20)
    for i,label in enumerate(labels):
        if not label:
            continue
        x = 30 + 311*i
        svg.append(f'<rect x="{x}" y="100" width="16" height="16" fill="{colors[i]}"/>')
        text(x+25,116,label,19,600)
    for i,(label,values,display) in enumerate(rows):
        y = 144+i*62
        text(30,y+22,label,21,600)
        x = 237
        svg.append(f'<rect x="{x}" y="{y}" width="530" height="30" fill="#e6e4dc"/>')
        assert all(v>=0 for v in values) and sum(values)<=total
        for j,v in enumerate(values):
            span = 530*v/total
            if v:
                svg.append(f'<rect x="{x:.2f}" y="{y}" width="{span:.2f}" height="30" fill="{colors[j]}"/>')
            x += span
        text(965,y+22,display+unit,22,650,"end")
    text(30,height-22,footnote,18)
    return "\n".join([*svg,"</g>","</svg>",""])


def graphs(zh):
    def t(a,b):
        return a if zh else b

    cases = []
    for name, label in zip(("initial","records","followup"),t(["初次测试","调整后复测","另一组新题"],["Initial","Same set, revised","Fresh set"])):
        rows = [r for r in read("cabin/"+name)["probes"] if r[0]=="retrieval"]
        assert len(rows)==32
        good = sum(r[2]==r[3] for r in rows)
        wrong = sum(r[2]!=r[3] and r[3] in ["red","blue","exit","wood"] for r in rows)
        cases.append((label,[good,wrong,32-good-wrong],f"{good} / 32"))
    yield "room",figure(t("小梅听懂了几次？","How often did Mei understand?"),
        t("雨夜小屋  ·  每组 32 句  ·  启用本地检索","Rain House  /  32 prompts per set  /  local retrieval enabled"),
        t(["符合预期","错误的具体提议","其他不匹配"],["Matched","Wrong preview","Other mismatch"]),
        cases,32,"",t("新题出现两次错误提议和两次遗漏，仍需手动确认。","The fresh set had two unwanted previews and two misses. Movement required confirmation."))
    results = []
    for key,label in zip(("zh","en","nomic","heldout"),("BGE Small ZH","BGE Small EN","Nomic v1.5","Qwen3 0.6B")):
        pairs=[]
        for speed in ("frame","relaxed"):
            data=read(f"specialists/transfer/{key}/{speed}/evaluation")["metrics"]
            pairs.append(sum(v["fast"]["n"]-v["fast"]["wrong"] for v in data.values()))
        results.append((label,[pairs[0],0,pairs[1]-pairs[0]],f"{pairs[0]}  →  {pairs[1]}"))
    yield "transfer",figure(t("给模型更长时间，结果怎样？","What changed with a longer deadline?"),
        t("北湾渡口  ·  72 条带路指令 + 32 条问答  ·  Fast 模式","North Bay Ferry  /  72 directions + 32 questions  /  Fast mode"),
        t(["16 毫秒命中数","", "放宽至 250 毫秒的净增量"],["Matches at 16 ms","","Net gain at 250 ms"]),
        results,104,"",t("统计包含正确回退。Qwen3 在 16 毫秒内没有完成推理。","Correct fallbacks count. Qwen3 completed no inference at 16 ms."))
    startup = read("windows-x64/summary")["current"]["timings"]
    rows = []
    for model,label in (("intent",t("语义匹配","Matching")),("generate",t("文字生成","Generation"))):
        for phase,name in (("first",t("准备","load")),("fare.zh.auto" if zh else "fare.en.auto",t("问船费","fare"))):
            val = startup[model][phase]["median"]
            rows.append((label+" · "+name,[val],f"{val:g}"))
    yield "latency",figure(t("模型准备和回答分别要多久？","Loading and answering are different costs"),
        t("Windows CPU  ·  0.3 历史数据  ·  各项中位数","Windows CPU  /  archived 0.3 run  /  median elapsed time"),
        [t("耗时（毫秒）","Time in milliseconds")], rows,1500," ms",
        t("每档 12 次首次准备，24 次中文船费问答。横轴从 0 到 1,500 毫秒。","12 first loads and 24 English fare questions per tier. Scale runs from 0 to 1,500 ms."))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--check",action="store_true")
    args=p.parse_args()
    if not args.check:
        OUT.mkdir(parents=True,exist_ok=True)
    for language in ("en","zh"):
        for name,data in graphs(language=="zh"):
            path=OUT / f"{name}-{language}.svg"
            if args.check:
                if path.read_text("utf-8")!=data:
                    raise SystemExit(f"Stale figure {path}")
            else:
                path.write_bytes(data.encode("utf-8"))
    print("Verified six localized figures." if args.check else "Wrote six localized figures.")
