"""Recompute the second 0.7 figure and isolate the optional head's effect on final labels."""
import argparse
import json
import os
from pathlib import Path
import shutil
import tempfile

from refinement import DEST, ROOT, ENGINE, adaptive, dataset, digest, read, require, summarize

RECORD = DEST/"without-head.json"
IMAGE = ROOT/"docs/refinement.svg"


def capture(engine, out):
    """Repeat only the offline adapter, without the optional profile, in a disposable copy."""
    engine = engine.resolve(strict=True)
    meta = read(DEST/"metadata.json")
    require(digest(engine)==meta["engine"] and not out.exists(), "Different engine or existing record")
    batch, _ = dataset("capture")
    with tempfile.TemporaryDirectory() as folder:
        project = Path(folder)/"room"
        shutil.copytree(ROOT/"godot", project,
                        ignore=shutil.ignore_patterns(".godot", "native", "gamecue", "turn_model.json"))
        for file, key in meta["files"].items():
            if file.startswith("godot/") and file!="godot/data/turn_model.json":
                require(digest(project/file[6:])==key, file)
        require(not (project/"data/turn_model.json").exists(), "Unexpected speech-act profile")
        probes = Path(folder)/"probes.json"
        probes.write_text(json.dumps(batch, ensure_ascii=False), encoding="utf8")
        env = dict(os.environ, APPDATA=folder, LOCALAPPDATA=folder, HOME=folder, GAMECUE_FIELD_INPUT=str(probes))
        adaptive.launch(engine,project,env,["--editor","--quit"])
        log = adaptive.launch(engine,project,env,["--max-fps","60","--script","res://tests/refinement.gd"])
        raw = json.loads(log.split("GAMECUE_ADAPTIVE ",1)[1].splitlines()[0])
        require(raw["tier"]=="offline" and len(raw["rows"])==len(batch), "Incomplete comparison")
        raw["pairedWith"] = digest(DEST/"offline-refined.json")
        raw["probesSha256"] = meta["probesSha256"]
        with out.open("x", encoding="utf8", newline="\n") as f:
            json.dump(raw, f, ensure_ascii=False, separators=(",",":"))
            f.write("\n")


def compare():
    original = summarize(DEST)
    require(original == read(DEST/"summary.json"), "Primary results changed")
    require(digest(RECORD)=="551b33dd4fba1563cbf930749f34d427933b7d2cd28a68f9cc90066c7a35a0b1", "Comparison record changed")
    record = read(RECORD)
    require(record["tier"]=="offline" and record["pairedWith"]==digest(DEST/"offline-refined.json")
            and record["probesSha256"]==read(DEST/"metadata.json")["probesSha256"], "Different record")
    cases, groups = dataset("capture")[1]()
    rows = read(DEST/"offline-refined.json")["rows"]
    no_head = adaptive.report(cases,groups,record["rows"])
    require(not no_head["all"]["executed"], "Unconfirmed action")
    deltas = [(c[2], old[0], new[0]) for c,old,new in zip(cases,record["rows"],rows) if old[0]!=new[0]]
    print("Labels changed when enabling profile", len(deltas), "gained", sum(y==b for y,a,b in deltas),
          "lost", sum(y==a for y,a,b in deltas), "without profile", no_head["all"]["correct"])
    return original, len(deltas)


def render():
    data, changed = compare()
    pair = [data["runs"]["generate-"+x] for x in ("adaptive","refined")]
    parts = [("all","All / 全部"),("action","Actions / 动作"),("stop","Cancel / 撤销"),
             ("compound","Compound / 复合"),("aside","Aside / 闲聊"),("narrative","Narrative / 叙述"),
             ("clarify","Clarify / 追问")]
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 664" role="img" aria-labelledby="caption">',
           '<title id="caption">0.7 · Paired results on 320 new synthetic inputs / 320 句模拟口语</title>',
           '<rect width="1080" height="664" fill="#faf8ef"/>',
           '<g font-family="Segoe UI,Microsoft YaHei,sans-serif" fill="#173839">',
           '<text x="38" y="48" font-size="29" font-weight="700">0.7   /   Rain House   ·   320 new turns   /   雨夜小屋复测</text>',
           '<text x="38" y="84" font-size="17">BGE + Qwen available  ·  Synthetic, paired  /  同一批模拟口语，比较两次 0.7 开发构建</text>',
           '<g font-size="17"><text x="300" y="128">0%</text><text x="522" y="128" text-anchor="middle">50%</text><text x="744" y="128" text-anchor="end">100%</text></g>',
           '<text x="794" y="128" font-size="17">First / 初版</text>',
           '<text x="940" y="128" font-size="17" fill="#00695f" font-weight="700">Now / 改进</text>']
    for i, (key, label) in enumerate(parts):
        y = 160+49*i
        svg.append(f'<text x="38" y="{y+6}" font-size="19">{label}</text>')
        for j, color in enumerate(("#798a8a","#00695f")):
            r = pair[j][key]
            point = 300+444*r["correct"]/r["n"]
            svg.append(f'<rect x="300" y="{y-10+j*12}" width="444" height="9" fill="#e3e5db"/>')
            svg.append(f'<rect x="300" y="{y-10+j*12}" width="{point-300:.1f}" height="9" fill="{color}"/>')
            svg.append(f'<text x="{794+j*146}" y="{y+6}" font-size="20" font-weight="{400+j*300}">'
                       f'{r["correct"]}/{r["n"]}</text>')
    svg.append('<path d="M38 493H1042" stroke="#abbdaf"/>')
    metrics = [("Wrong previews / 误提议",lambda r:r["wrongPreview"]),
               ("Executed / 未确认执行",lambda r:r["executed"]),
               ("Wall P95 / 全程 · ms",lambda r:f'{r["wallUs"]["p95"]/1000:.3f}')]
    for i,(label,fn) in enumerate(metrics):
        x = 38+i*349
        svg.extend([f'<text x="{x}" y="527" font-size="18">{label}</text>',
                    f'<text x="{x}" y="563" font-size="27" font-weight="700">{fn(pair[0]["all"])} → {fn(pair[1]["all"])}</text>'])
    svg.extend([f'<text x="38" y="605" font-size="16">Offline labels changed by the optional profile   /   开关语气分类器后，离线结果改变 {changed} / 320</text>',
                '<text x="38" y="635" font-size="16">Compound overlaps other rows. No action reviews ran.   /   复合句与其他分类重叠。本批未触发动作模型复核。</text>',
                '</g></svg>'])
    return ("\n".join(svg)+"\n").encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check",action="store_true")
    action.add_argument("--capture",type=Path)
    action.add_argument("--chart",action="store_true")
    parser.add_argument("--engine",type=Path,default=ENGINE)
    args = parser.parse_args()
    if args.capture:
        capture(args.engine,args.capture)
    elif args.chart:
        IMAGE.write_bytes(render())
    else:
        require(IMAGE.read_bytes()==render(), "Figure or comparison changed")
