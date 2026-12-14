"""Draw both versions of the tool-scope figure from the checked-in counts."""
import argparse
from html import escape
import json
from math import ceil
from pathlib import Path

HERE = Path(__file__).resolve().parent


def figure(data, zh):
    def tr(en, local):
        return local if zh else en
    ink, quiet, teal, brown = "#192d39", "#46616a", "#087568", "#ad4428"
    title = tr("Which six objects should the reader see?", "同样留下六件物品，结果为什么差这么多？")
    description = tr("Exact answers and Godot Ask time at P95. The host knows the active tool before the prompt.",
                     "左图为 256 句中答对的数量，右图为 Godot 首答 P95。宿主在读句前已知当前工具。")
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="438" viewBox="0 0 1080 438" role="img" aria-labelledby="t d" font-family="Segoe UI,Arial,Microsoft YaHei,sans-serif">',
             f'<title id="t">{title}</title><desc id="d">{description}</desc>',
             '<rect width="1080" height="438" fill="#fcfbf7"/>']

    def text(x,y,value,size=17,color=ink,weight=400,end=False):
        anchor = "end" if end else "start"
        lines.append(f'<text x="{x}" y="{y}" fill="{color}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}">{escape(str(value))}</text>')

    def bar(x,y,width,color):
        lines.append(f'<rect x="{x}" y="{y}" width="{width:.2f}" height="15" fill="{color}"/>')

    labels = [("base",tr("Original six","原始六件"),quiet),
              ("dense",tr("All 128","完整 128 件"),quiet),
              ("cap",tr("First six","只取前六件"),brown),
              ("scope",tr("Six for this tool","按当前工具保留六件"),teal)]
    limit = ceil(max(data[key]["askMs"]["95"] for key,_,_ in labels))
    text(32,34,"GAMECUE AI    /    GODOT 4.8    /    J",15,teal,700)
    text(1046,34,tr("256 previously disclosed prompts","已公开的 256 句"),15,quiet,400,True)
    text(30,81,title,31,ink,700)
    text(32,119,tr("Visible items","输入物品"),16,quiet,600)
    text(280,119,tr("Exact answer  /  256","全对句数  /  256"),16,quiet,600)
    text(689,119,tr("Ask P95  /  ms","读句 P95  /  毫秒"),16,quiet,600)
    for i,(key,label,color) in enumerate(labels):
        entry = data[key]
        y = 161+50*i
        text(32,y,label,19,color,600)
        for x,count,maximum,value in [(280,entry["exact"],256,entry["exact"]),
                                       (689,entry["askMs"]["95"],limit,format(entry["askMs"]["95"],".3f"))]:
            bar(x,y-14,268,"#e1e8e4")
            bar(x,y-14,268*count/maximum,color)
            text(x+350,y,value,19,color,600,True)
    lines.append('<path d="M32 342H1044" stroke="#cbd7d3"/>')
    text(32,375,tr("Expanded views use 4,096 public nouns. Only the active tool can use the original six objects.",
                   "扩展组各有 4,096 个公开名词。新增的 122 件物品属于另一种工具。"),17,ink)
    text(32,405,tr("One run per condition. Timing excludes preparation, host filtering, rendering and external inference.",
                   "每种条件各测一次，计时不含准备、宿主筛选、渲染和外部推理。"),16,quiet)
    return ("\n".join(lines+["</svg>"])+"\n").encode("utf8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    args = parser.parse_args()
    data = json.loads((HERE/"summary.json").read_bytes())["godot"]
    for zh in (False,True):
        target = HERE/("tools.zh-CN.svg" if zh else "tools.svg")
        body = figure(data,zh)
        if args.check:
            if target.read_bytes()!=body:
                raise ValueError(target)
        else:
            target.write_bytes(body)
    print("SCOPE_FIGURES_OK")


if __name__=="__main__":
    main()
