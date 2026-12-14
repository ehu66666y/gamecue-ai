"""Bilingual, reproducible chart for the paired Scene revision."""

import argparse
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET

from field import ROOT, require
import revision07
import scene_chart as chart

OUT = ROOT / "docs/revision.svg"
SERIES = [f"{host}-{version}" for host in revision07.scene.HOSTS for version in revision07.POLICIES]
SVG = "{http://www.w3.org/2000/svg}"
ET.register_namespace("", SVG[1:-1])


def render(summary):
    # The original plot provides the identical 0–100% scale, outcome tables and
    # units. Bind the series by name and insert the paired comparison below it.
    with patch.object(chart, "SERIES", SERIES):
        root = ET.fromstring(chart.render(summary))
    group = root.find(SVG + "g")
    extra, timeout_row = 178, 40
    height = str(1256 + extra + timeout_row)
    root.set("height", height)
    root.set("viewBox", "0 0 960 " + height)
    group[0].set("height", height)
    labels = {"Scene   /   Grounded": "Scene    355956c → Revision    旧版与新版",
              "Grounded": "Base 旧版", "Scene": "New 新版", "ROUND 06   /   第六轮": "ROUND 07   /   第七轮"}
    root.find(SVG + "title").text = "GameCue AI · Rain House / 雨夜小屋 · Scene (355956c → Revision)"
    desc = root.find(SVG + "desc")
    desc.text = desc.text.replace("ROUND 06   /   第六轮", labels["ROUND 06   /   第六轮"])
    desc.text += " Target per host / 各端目标 ≥ 304/320. Paired gains and losses / 改对和改错按同一句比较。"
    for node in group:
        y = int(node.get("y"))
        if y >= 400:
            node.set("y", str(y + extra + (timeout_row if y >= 682 else 0)))
        if y == 411 and node.get("x") == "633":
            node.set("height", str(int(node.get("height")) + timeout_row))
        if y in (682, 1129) and node.get("text-anchor") == "middle" and float(node.text) > 1000:
            node.set("fill", chart.RUST)
        if node.text in labels:
            if node.text == "Scene   /   Grounded":
                node.set("font-size", "34")
            node.text = labels[node.text]
        if node.tag == SVG + "rect" and node.get("x") == "651.3":
            node.set("x", "670.9")  # x = 300 + 392 × 95% − half the width of the line
        if node.text == "> 90%":
            node.set("x", "672.4")
            node.text = "≥ 95%"
        if node.text and node.text.startswith("Full panels"):
            node.text = "AI inputs  合成题   ·   No player study  未测真人   ·   Includes overlaps  含重复，去重见明细"
    require(sum(n.text == "Base 旧版" for n in group) == 6 and any(n.text == "≥ 95%" for n in group)
            and any(n.get("x") == "670.9" for n in group), "Unexpected historical chart layout")

    def text(x, y, label, size=21, color=chart.INK, anchor="middle", weight="650"):
        ET.SubElement(group, SVG + "text", {"x": str(x), "y": str(y), "fill": color, "font-size": str(size),
                                          "font-weight": weight, "text-anchor": anchor}).text = str(label)

    text(42, 682 + extra, "Timeout   判断超时", 20, anchor="start", weight="400")
    for j, (x, name) in enumerate(zip((410, 552, 716, 858), SERIES, strict=True)):
        stats = summary["turns"][name]["all"]
        color = chart.RUST if stats["timeout"] else chart.SCENE if j % 2 else chart.GROUND
        text(x, 682 + extra, f"{stats['timeout']} / {stats['n']}", 22, color)
    ET.SubElement(group, SVG + "rect", x="0", y="394", width="960", height="164", fill="#e5eee9")
    ET.SubElement(group, SVG + "rect", x="485", y="406", width="1", height="138", fill=chart.RULE)
    text(34, 427, "New vs. base   新旧两版逐句对比", 22, anchor="start")
    text(716, 427, "More correct turns needed   新版达标还差几句", 19)
    text(258, 462, "Gained 改对", 19)
    text(401, 462, "Lost 改错", 19)
    targets = [(566, "90", 288), (709, "95", 304), (852, "99", 317)]
    for x, key, count in targets:
        text(x, 462, f"{key}% ({count})", 19)
    for i, host in enumerate(revision07.scene.HOSTS):
        pair = summary["paired"][host]["all"]
        total = summary["turns"][host + "-scene"]["all"]
        y = 501 + i * 38
        text(34, y, chart.HOSTS[i], anchor="start")
        text(258, y, pair["gained"], 23, chart.SCENE)
        text(401, y, pair["lost"], 23, chart.RUST if pair["lost"] else chart.INK)
        for x, key, _ in targets:
            gap = total["shortfall"][key]
            text(x, y, gap, 23, chart.RUST if gap and key == "95" else chart.INK)
    ET.indent(root)
    return ET.tostring(root, encoding="utf-8") + b"\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--write", action="store_true")
    action.add_argument("--check", action="store_true")
    parser.add_argument("--evidence", type=Path, default=revision07.DEST)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--archive", metavar="SUMMARY_SHA256")
    args = parser.parse_args()
    summary = revision07.check(args.evidence.resolve(), archive=args.archive)
    require(summary["mode"] == "capture" or args.out.resolve().is_relative_to((ROOT / ".artifacts").resolve()),
            "Development charts belong in .artifacts")
    data = render(summary)
    if args.write and not args.out.exists():
        with args.out.open("xb") as stream:
            stream.write(data)
    require(args.out.read_bytes() == data, "Revision figure does not match the verified summary")
    print("Verified", args.out)
