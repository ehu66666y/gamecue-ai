"""Rebuild the bilingual audit sheet and first-exposure charts from raw paired runs."""
import argparse
import csv
from html import escape
import io
from field import BASE, ROOT, inputs, read, summarize


def sheet(cases):
    f = io.StringIO()
    out = csv.writer(f, lineterminator="\n")
    out.writerow(["case", "language", "layout", "utterance", "expected", "adapter", "tier", "trial", "observed",
                  "correct", "us", "source", "reader", "offerPreserved", "started", "moved", "effect"])
    for tier in ("generate", "intent", "offline"):
        for trial in (1,2,3):
            for adapter in ("candidate","baseline"):
                rows = read(BASE/f"{tier}-{adapter}-{trial}.json")["rows"]
                for i, ((language, text, expected, layout), row) in enumerate(zip(cases, rows, strict=True), 1):
                    # Keep the exact string in JSON. Guard spreadsheet import for this export.
                    if text.lstrip().startswith(("=", "+", "-", "@")):
                        text = "'" + text
                    out.writerow([i, language, layout, text, expected, adapter, tier, trial,
                                  row[0], int(expected == row[0]), *row[1:]])
    return f.getvalue()


def chart(data, language):
    def t(en, zh):
        return {"en":en, "zh":zh, "both":en+"  /  "+zh}[language]

    s = ['<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="558" viewBox="0 0 1040 558" role="img">',
         '<title>'+t("Rain House · 110 new follow-ups","雨夜小屋 · 110 条全新追问")+'</title>',
         '<rect width="1040" height="558" fill="#faf7ef"/>',
         '<g font-family="Segoe UI, Microsoft YaHei, PingFang SC, sans-serif" fill="#163936">']
    def label(x, y, v, size=21, bold=400, align="start"):
        s.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{bold}" text-anchor="{align}">{escape(str(v))}</text>')

    label(32,45,t("110 new follow-ups","110 条全新追问"),30,700)
    label(32,79,t("First pass · same input order · 78 ZH + 32 EN","首次作答 · 同序对照 · 中文 78 句、英文 32 句"),19)
    label(32,130,t("Mode","模式"),19,600)
    label(253,130,t("Exact match","严格命中"),19,600)
    label(1004,130,"P95 (ms)",19,600,"end")
    for i,(tier,title) in enumerate([("generate",t("Review","模型复核")),("intent",t("Retrieval","向量检索")),
                                     ("offline",t("No weights","无权重"))]):
        y = 169+102*i
        label(32,y+20,title,20,600)
        for j,adapter in enumerate(["baseline","candidate"]):
            result = data[tier+"-"+adapter]
            n = result["first"]["correct"]
            ink = ["#85958d","#11675e"][j]
            top = y-19+38*j
            s.append(f'<rect x="253" y="{top}" width="448" height="25" fill="#e3e5de"/>')
            s.append(f'<rect x="253" y="{top}" width="{448*n/110:.2f}" height="25" fill="{ink}"/>')
            label(832, top+20, f"{n} / 110",22,650,"end")
            label(1004,top+20,f'{result["firstUs"]["p95"]/1000:.3f}',22,650,"end")
    for i, txt in enumerate([t("Earlier adapter","原版逻辑"), t("0.6 session","新版逻辑")]):
        x = 32 + i*400
        s.append(f'<rect x="{x}" y="465" width="18" height="18" fill="{["#85958d","#11675e"][i]}"/>')
        label(x+30,481,txt,20,600)
    label(32,530,t("One wrong preview · no movement · no decoder calls","一次误提议 · 无位移 · 没有调用解码复核"),18)
    return "\n".join(s+["</g>", "</svg>", ""])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--check", action="store_true")
    check = p.parse_args().check
    data = summarize(BASE)
    outputs = {BASE/"trials.csv":sheet(inputs(BASE/"accepted.json")), BASE/"field.svg":chart(data,"both")}
    for lang in ("en","zh"):
        outputs[ROOT/f"docs/figures/field-{lang}.svg"] = chart(data,lang)
    for path, content in outputs.items():
        if check:
            if path.read_bytes() != content.encode("utf-8"):
                raise SystemExit(f"Stale output {path.name}")
        else:
            path.write_text(content, encoding="utf-8", newline="\n")
    print("Field comparison · 1,980 decisions, 110 unique inputs, three charts")
