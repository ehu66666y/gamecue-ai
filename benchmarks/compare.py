"""Recompute specialist metrics directly from CSV and draw the offline report."""
import argparse
import csv
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
RUN = HERE / "results/2026-12-13-specialists"
sys.path.insert(0, str(ROOT / "tools/gamecue_fit"))
from data import digest, load_spec, read
from measure import MODES, stats
sys.path.insert(0, str(HERE))
from burst import report as burst_report
from limits import cases, report as limits_report

LABELS = {"baseline": "Cosine", "guarded": "+ Guard", "fast": "Fast", "auto": "Auto",
          "parallel": "Vote", "review": "Review"}


def require(value, message):
    if not value:
        raise ValueError(message)


def recompute(folder, tasks, repeats, budget):
    report = read(folder / "evaluation.json")
    require(report["split"] == "test" and report["budgetMs"] == budget, "Budget or split changed.")
    with (folder / "decisions.csv").open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for k in ("wallUs", "workerUs", "budgetMs", "repeat"):
            r[k] = int(r[k])
        require(r["wallUs"] >= r["workerUs"] >= 0 and r["budgetMs"] == budget, "Inconsistent timing.")
        require(r["task"] in tasks and r["mode"] in MODES, "Unknown task or mode.")
    result = {}
    total = 0
    for task, cfg in tasks.items():
        require(report["tasks"][task]["sha256"] == cfg["sha256"], "Changed dataset.")
        samples = {(case["id"], case["language"], case["expected"], i)
                   for case in cfg["splits"]["test"] for i in range(1, repeats + 1)}
        for mode in MODES:
            if mode == "guarded" and cfg["kind"] != "control":
                continue
            subset = [r for r in rows if r["task"] == task and r["mode"] == mode]
            actual = {(r["id"], r["language"], r["expected"], r["repeat"]) for r in subset}
            require(samples == actual and len(samples) == len(subset), f"Missing or duplicated {task}/{mode}")
            require(all(r["actual"] in cfg["keys"] for r in subset), "Unknown output.")
            result.setdefault(task, {})[mode] = stats(subset, cfg["keys"][0])
            total += len(subset)
    require(total == len(rows) and result == report["metrics"], "Metrics disagree with raw data.")
    return result


def chart(groups):
    svg = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", viewBox="0 0 980 764", role="img")
    ET.SubElement(svg, "title").text = "GameCue AI · North Bay Ferry · Decisions and response time"
    ET.SubElement(svg, "desc").text = "First pass outcomes on 72 commands and 32 questions. Each p95 uses three runs."
    ET.SubElement(svg, "style").text = """
    svg{background:#faf9f3;color:#103936;font:17px 'Segoe UI','Microsoft YaHei',sans-serif}
    text{fill:currentColor;font-variant-numeric:tabular-nums} .muted{fill:#44625f;font-size:15px}
    .bold{font-weight:650} .heading{font-size:23px;font-weight:650}
    .rule{stroke:#aebfb8} .correct{fill:#176e62} .miss{fill:#dfad55} .error{fill:#b53929}
    @media(prefers-color-scheme:dark){svg{background:#102a2a;color:#f2efe5}.muted{fill:#c3d8d1}
    .correct{fill:#52bfa7}.error{fill:#ff866c}.miss{fill:#efbf71}.rule{stroke:#597770}}
    """
    def text(x, y, value, cls="", align="start"):
        ET.SubElement(svg, "text", x=str(x), y=str(y), **{"class": cls, "text-anchor": align}).text = str(value)

    def rect(x, y, width, cls, height=16):
        ET.SubElement(svg, "rect", x=str(x), y=str(y), width=f"{width:.3f}", height=str(height), **{"class": cls})

    text(28, 41, "North Bay Ferry   /   本地决策实测", "heading")
    text(950, 39, "GameCue AI    0.4     ·     16 ms", "muted", "end")
    for x, cls, label in [(28, "correct", "Correct  命中"), (216, "miss", "Missed  漏答 / 漏走"),
                          (451, "error", "Wrong active  错答 / 误建议")]:
        rect(x, 68, 15, cls)
        text(x + 25, 82, label, "muted")
    y = 129
    for key, name in [("ferry.guide", "01    Guide   /   带路"), ("ferry.ask", "02    Answers   /   问答")]:
        text(28, y, name, "heading")
        for end, label in [(592, "Hits"), (666, "Miss"), (742, "Wrong"), (845, "Error %"), (950, "p95 ms")]:
            text(end, y, label, "muted", "end")
        ET.SubElement(svg, "line", x1="28", y1=str(y + 14), x2="950", y2=str(y + 14), **{"class": "rule"})
        for mode, m in groups[key].items():
            y += 41
            values = [m["n"] - m["wrong"], m["missed"], m["wrongActive"]]
            x = 144
            for value, cls in zip(values, ("correct", "miss", "error"), strict=True):
                width = 350 * value / m["n"]
                if width:
                    rect(x, y - 13, width, cls)
                x += width
            text(28, y, LABELS[mode], "bold" if mode == "fast" else "")
            for end, value in zip([592, 666, 742, 845, 950], [f"{values[0]}/{m['n']}", values[1], values[2],
                    f"{100*m['wrong']/m['n']:.1f}%", f"{m['p95Us']/1000:.2f}"], strict=True):
                text(end, y, value, "bold" if mode == "fast" else "", "end")
        y += 62
    text(28, 710, "BGE Small zh Q4 + en Q8   ·   Godot 4.8 headless   ·   CPU, 2 threads per encoder   ·   Windows x64", "muted")
    text(28, 738, "First run scored, three runs timed.   首轮计分，三轮计时。动作只作建议。", "muted")
    return ET.tostring(svg, encoding="unicode") + "\n"


def transfer(tasks):
    sources = read(ROOT / "tools/gamecue_fit/sources.json")
    lock = read(HERE / "transfer.lock.json")
    titles = {"zh": "BGE Small zh", "en": "BGE Small en", "nomic": "Nomic v1.5", "heldout": "Qwen3 0.6B"}
    env = None
    records = []
    for role in [*lock["development"], lock["heldout"]]:
        folder = RUN / "transfer" / role
        done = read(folder / "complete.json")
        if not env:
            env = done["environment"]
        require(env["lock"] == digest(HERE / "transfer.lock.json") and env == done["environment"],
                "Experiment or runtime changed.")
        require(done["model"] == sources[role]["sha256"], "Model substitution")
        for name in ("frame/evaluation.json", "frame/training.json", "frame/decisions.csv",
                     "relaxed/evaluation.json", "relaxed/decisions.csv"):
            require(digest(folder / name) == done["files"][name], "Transfer record changed.")
        training = read(folder / "frame/training.json")
        model, = training["models"]
        require(model["sourceSha256"] == done["model"], "Training weights changed.")
        require([v["precision"] for v in model["candidates"]] == lock["candidates"], "Wrong quantizers.")
        best = min(model["candidates"], key=lambda c: (c["penalty"], c["bytes"], c["nativeP95Us"]))
        require(best["precision"] == model["selected"], "Selection outside the policy.")
        for run in ("frame", "relaxed"):
            require(read(folder / run / "evaluation.json")["profileSha256"] == training["profile"]["sha256"],
                    "Substituted profile")
            result = recompute(folder / run, tasks, lock["repeats"], lock[run + "Ms"])
            records.append((titles[role], best, lock[run + "Ms"], result))
    return records


def transfer_chart(records):
    svg = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", viewBox="0 0 980 720", role="img")
    ET.SubElement(svg, "title").text = "One encoder at a time · 四个模型分别测试"
    ET.SubElement(svg, "desc").text = "16 and 250 ms deadlines. Correct counts include safe fallback on negative cases."
    ET.SubElement(svg, "style").text = """
    svg{background:#faf9f3;color:#103936;font:17px 'Segoe UI','Microsoft YaHei',sans-serif}
    text{fill:currentColor;font-variant-numeric:tabular-nums}
    .heading{font-size:23px;font-weight:650}.muted{fill:#44625f;font-size:15px}
    .rule{stroke:#aebfb8}.hit{fill:#176e62}.track{fill:#e1e6de}
    @media(prefers-color-scheme:dark){svg{background:#102a2a;color:#f2efe5}.muted{fill:#c3d8d1}
    .hit{fill:#52bfa7}.track{fill:#294f4f}.rule{stroke:#597770}}
    """

    def label(x, y, text, cls="", anchor="start"):
        ET.SubElement(svg, "text", x=str(x), y=str(y), **{"class": cls, "text-anchor": anchor}).text = text

    label(28, 43, "One encoder at a time   /   单模型对照", "heading")
    label(949, 41, "Fast    ·    Godot 4.8    ·    CPU × 2", "muted", "end")
    label(28, 77, "104 cases per row    ·    72 guide commands + 32 questions    ·    All precisions chosen on validation", "muted")
    for end, header in [(240, "Limit"), (440, "Guide"), (640, "Answers"), (732, "Wrong"), (840, "No time"), (950, "p95 ms")]:
        label(end, 126, header, "muted", "end")
    label(28, 126, "Model", "muted")
    for i, (title, candidate, budget, result) in enumerate(records):
        y = 168 + 57 * i
        if i % 2 == 0:
            ET.SubElement(svg, "line", x1="28", y1=str(y-25), x2="950", y2=str(y-25), **{"class": "rule"})
            label(28, y, title)
            label(28, y+29, f"{candidate['bytes']/1e6:.1f} MB  ·  {candidate['pooling'].upper()}", "muted")
        label(240, y, f"{budget} ms", "", "end")
        info = [result[k]["fast"] for k in ("ferry.guide", "ferry.ask")]
        for x, row in zip((440, 640), info, strict=True):
            hits = row["n"] - row["wrong"]
            for width, cls in [(102, "track"), (102*hits/row["n"], "hit")]:
                ET.SubElement(svg, "rect", x=str(x-165), y=str(y-13), width=f"{width:.2f}", height="15",
                              **{"class": cls})
            label(x, y, f"{hits}/{row['n']}", "", "end")
        label(732, y, str(sum(r["wrongActive"] for r in info)), "", "end")
        label(840, y, str(sum(r["skipped"] + r["timeouts"] for r in info)), "", "end")
        label(950, y, f"{max(r['p95Us'] for r in info)/1000:.2f}", "", "end")
    label(28, 614, "Wrong = incorrect active choices. No time = skipped or timed out. p95 = slower of the two task p95s.", "muted")
    label(28, 645, "命中数含正确回退。Wrong 统计误响应，No time 统计预算不足或超时。P95 取两项任务中较慢的一项。", "muted")
    label(28, 684, "Qwen3 is the held-out model.   Qwen3 为独立验收模型。快速回退不代表模型完成了推理。", "muted")
    return ET.tostring(svg, encoding="unicode") + "\n"


def cadence():
    with (RUN / "cadence.csv").open("r", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    require(len(rows) == 480, "Missing cadence rows.")
    records = read(RUN / "cadence.json")["records"]
    expected = {(fps, trial) for fps in (60, 120) for trial in ("1", "8", "16", "34", "adaptive", "repeat")}
    require(len(records) == len(expected) and {(r["fpsCap"], r["test"]) for r in records} == expected,
            "Missing or duplicate cadence group.")
    for record in records:
        batch = [r for r in rows if int(r["fpsCap"]) == record["fpsCap"] and r["test"] == record["test"]]
        require({int(r["trial"]) for r in batch} == set(range(1, 41)) and len(batch) == 40, "Missing trial.")
        require(sorted(int(r["wallUs"]) for r in batch)[37] == record["p95Us"], "Cadence p95 mismatch.")
        require(sum(r["actual"] == "pier" for r in batch) == record["correct"], "Cadence hit count mismatch.")
        require(record["n"] == len(batch) and sum(r["cached"] == "True" for r in batch) == record["cacheHits"],
                "Cache hit count mismatch.")
        require(sum(r["reason"] == "budget" for r in batch) == record["skipped"], "Unreported skipped trials.")
        require(sum(r["reason"] == "timeout" for r in batch) == record["timeouts"], "Unreported timeout.")
        late = sum(r["actual"] != "wait" and int(r["wallUs"]) > int(r["budgetMs"]) * 1000 for r in batch)
        require(late == record["lateActive"], "Late actions are missing from the summary.")


def check_bursts():
    raw = burst_report((RUN / "burst.jsonl").read_bytes())
    require(raw == read(RUN / "burst.json"), "Burst summary or raw data changed.")
    require(raw["profileSha256"] == read(RUN / "cadence.json")["profileSha256"], "Different fitted kits.")
    return sum(row["calls"] for row in raw["records"])


def followup(tasks, engine):
    live = RUN / "live"
    results = recompute(live, tasks, 1, 34)
    cpu = limits_report(live)
    require(cpu == read(live / "limits.json"), "Stale CPU follow-up.")
    require(cpu["profile"] == read(live / "evaluation.json")["profileSha256"], "Different follow-up profiles.")
    for mode in ("fast", "auto"):
        g, a = results["ferry.guide"][mode], results["ferry.ask"][mode]
        require((g["missed"], g["wrongActive"], a["missed"], a["wrongActive"]) == (5, 0, 1, 2),
                "Recheck the reported follow-up outcomes.")
    with (live / "decisions.csv").open("r", encoding="utf-8", newline="") as f:
        rows = {r["id"]: r for r in csv.DictReader(f) if r["mode"] == "auto" and r["task"] == "ferry.guide"}
    require(rows["blind-063"]["reason"] == "lowConfidence" and rows["blind-063"]["checks"] == "shore",
            "Missing same-encoder regression.")
    replay = []
    for key, case, _, request in cases():
        if key != "ferry.guide":
            continue
        r = rows[case["id"]]
        state = {"pier": "preview", "shore": "blocked", "wait": "none"}[r["actual"]]
        replay.append(dict(request=request, id=r["id"], reason=r["reason"], actual=r["actual"], state=state))
    require(sum(r["expected"] == "shore" for r in rows.values()) == 20 and
            sum(r["expected"] == r["actual"] == "shore" for r in rows.values()) == 15, "Inn recognition changed.")
    if not engine:
        return
    with tempfile.TemporaryDirectory() as folder:
        project = Path(folder)
        addon = project / "addons/gamecue_ai"
        addon.mkdir(parents=True)
        for name in ("rules.gd", "requests.gd", "control_access.gd"):
            shutil.copyfile(ROOT / "godot/addons/gamecue_ai" / name, addon / name)
        shutil.copyfile(HERE / "access.gd", project / "access.gd")
        (project / "cases.json").write_text(json.dumps(replay, ensure_ascii=False), encoding="utf-8")
        (project / "project.godot").write_text('config_version=5\n[application]\nconfig/name="Night"\n', "utf-8")
        result = subprocess.run([str(engine.resolve()), "--headless", "--path", folder, "--script", "res://access.gd"],
                                cwd=folder, env=dict(os.environ, APPDATA=folder, LOCALAPPDATA=folder), timeout=30,
                                capture_output=True, encoding="utf-8", errors="replace")
        lines = [line[14:] for line in result.stdout.splitlines() if line.startswith("GAMECUE_NIGHT ")]
        require(not result.returncode and "ERROR:" not in result.stdout + result.stderr and len(lines) == 1 and
                json.loads(lines[0]) == {"preview": 20, "blocked": 15, "none": 37}, (result.stdout + result.stderr)[-1000:])
        print("Godot night replay passed. 20 previews, 15 blocked targets, 37 no suggestions.")


def main(check, engine=None):
    _, tasks = load_spec(ROOT / "examples/fit/ferry.json")
    groups = recompute(RUN, tasks, 3, 16)
    require(read(RUN / "training.json")["profile"]["sha256"] == read(RUN / "evaluation.json")["profileSha256"],
            "Wrong profile")
    with (RUN / "regression.csv").open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    require([(r["id"], r["expected"]) for r in rows] ==
            [(r["id"], r["expected"]) for r in read(HERE / "holdout.json")], "Regression labels changed")
    misses = sum(r["actual"] == "wait" and r["expected"] != "wait" for r in rows)
    require(misses == 3 and sum(r["actual"] == r["expected"] for r in rows) == 27,
            "Prior 30-request regression results disagree with the report.")
    cadence()
    followup(tasks, engine)
    calls = check_bursts()
    for name, svg in [("specialists", chart(groups)), ("transfer", transfer_chart(transfer(tasks)))]:
        path = RUN / (name + ".svg")
        if check:
            require(path.read_text("utf-8") == svg, "Stale chart")
        else:
            path.write_text(svg, encoding="utf-8", newline="\n")
    print(f"Verified 1,776 panel, 4,736 transfer, 480 frame and {calls} burst samples plus 30 regression IDs, 592 follow-up and 2,080 cap calls.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--engine", type=Path, help="Also replay recorded decisions against a closed inn in Godot.")
    args = parser.parse_args()
    main(args.check, args.engine)
