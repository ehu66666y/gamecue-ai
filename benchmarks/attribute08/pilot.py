"""Synthetic end-to-end tests only. No option accepts an external panel, label file or archive."""

import argparse
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
STAGING = HERE.parents[1] / ".artifacts/attribute08"
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE), str(HERE.parent / "spatial08")]

from compare import ARMS, CONTROLS, METHODS, scoped, trials
from panel import check, digest, encode, layout_pin, load, read_panel


def layout():
    blue, amber = ["blue", "cobalt"], ["amber", "golden"]
    square, round_shape = ["square", "quadrate"], ["round", "circle"]
    raised, flat = ["raised", "embossed"], ["flat", "smooth"]
    blue_cn, amber_cn = ["蓝色", "蓝"], ["琥珀色", "金色"]
    square_cn, round_cn = ["方形", "正方形"], ["圆形", "圆"]
    raised_cn, flat_cn = ["凸纹", "浮雕"], ["平面", "光滑"]
    cells = [
        (0, 1, [blue, square, raised], [blue_cn, square_cn, raised_cn]),
        (0, 0, [blue, round_shape, flat], [blue_cn, round_cn, flat_cn]),
        (1, 1, [amber, square, flat], [amber_cn, square_cn, flat_cn]),
    ]
    worlds, places = [], []
    for n in range(6):
        world = "hidden-world-" + str(n)
        items, public = [], []
        for i, (x, y, en, zh) in enumerate(cells):
            target = "hidden-item-" + str(i)
            items.append(dict(id=target, en=" ".join(g[0] for g in en), zh="".join(g[0] for g in zh)))
            public.append(dict(id=target, x=x + 7 * n, y=y - n, en=en, zh=zh))
        worlds.append(dict(id=world, items=items, kind="bring" if n % 2 else "inspect",
                           noun=dict(zh="样本", en="sample")))
        places.append(dict(id=world, items=public))
    places[-1]["items"][2]["zh"] = []
    places[-2]["items"][2]["x"] = 40000
    return worlds, places


def projected(worlds):
    prompts = [
        ("the blue square sample, please!", "蓝色方形样本，麻烦了！", 0),
        ("the flat amber square", "平面琥珀色方形样本", 2),
        ("a sample for the display, preferably the round blue one.", "展柜里摆着的样本，蓝色圆形的那个。", 1),
        ("the blue square, cancel that", "蓝色方形样本，取消", None),
        ("the one immediately above the blue square", "蓝色方形正上方的那个", 1),
        ("the amber sample", "琥珀色样本", None),
        ("the sample in the next room", "隔壁房间的样本", None),
        ("the square", "方形样本", None),
    ]
    masked, routes, key = [], [], []
    logs = {lang: [] for lang in ("zh", "en")}
    for world in worlds:
        ids = [item["id"] for item in world["items"]]
        for lang in logs:
            prefix = ("bring " if world["kind"] == "bring" else "inspect ") if lang == "en" else \
                ("拿来" if world["kind"] == "bring" else "检查")
            for case in range(16):
                n = len(masked)
                active = 1 <= case <= 8
                if active:
                    en, zh, wanted = prompts[case - 1]
                    text = prefix + (en if lang == "en" else zh)
                    truth = ("preview", ids[wanted]) if wanted is not None else ("clarify", None)
                    host = dict(route="clarify", target=None, reason="ambiguous")
                else:
                    text = "hidden-host-only-" + str(case)
                    truth = ("preview", ids[case % 3]) if case in (0, 12, 15) else \
                        ("cancel" if case in (9, 14) else "none" if case in (10, 13) else "clarify", None)
                    host = dict(route=truth[0], target=truth[1], reason="direct")
                masked.append([world["id"], lang, text])
                key.append([*masked[-1], *truth, "hidden-group-" + str(case % 4)])
                scope = [0, 1] if case == 6 else [0, 1, 2]
                routes.append(dict(index=n, grammar=host, scope=scope if active else []))
                review = None
                if active:
                    # These are deliberately invented contrasting votes. No model is involved.
                    voted = {1: 0, 2: 0, 4: 1}.get(case)
                    reviewed = {3: 0, 5: 1, 8: 2}.get(case)
                    scores = [8100 if voted == j else 6200 for j in scope]
                    order = sorted(scope, key=lambda j: -scores[j])
                    bge = dict(route="preview", target=ids[voted], reason="consensus") if voted is not None else None
                    resolved = dict(route="preview", target=ids[reviewed], reason="reviewed") if reviewed is not None \
                        else dict(route="clarify", target=None, reason="abstain")
                    review = dict(scores=scores, order=order, gate="consensus" if bge else "uncertain",
                                  bge=bge, reviewed=resolved)
                logs[lang].append(dict(index=n, grammar=host, scope=scope, review=review))
    return masked, routes, key, [dict(lang=lang, rows=records) for lang, records in logs.items()]


def evaluate(folder, binary):
    panel = folder / "public"
    panel.mkdir()
    place, receipt, archive = (folder / s for s in ("layout.json", "receipt.json", "archive.json"))
    worlds, places = layout()
    (panel / "worlds.json").write_bytes(encode(worlds))
    place.write_bytes(encode(places))
    receipt.write_bytes(encode(layout_pin(encode(worlds), encode(places))))
    masked, routes, key, logs = projected(worlds)
    (panel / "masked.json").write_bytes(encode(masked))
    (panel / "routes.json").write_bytes(encode(routes))
    hashes = {k: digest((panel / k).read_bytes()) for k in ("worlds.json", "masked.json")}
    anonymous = dict(schema="advice08-v1", mode="capture", method="synthetic", inputs=hashes, runs=logs,
                     settings=dict(floor=7200, margin=500, threads=2, quorum=1, families=["bge"]))
    archive.write_bytes(encode(anonymous))
    (panel / "projection.json").write_bytes(encode(dict(
        anonymous={**hashes, "predictions.json": digest(archive.read_bytes())}, adviceMethod=anonymous["method"])))
    public = scoped(read_panel(panel, place, receipt, archive))
    mapping, payload = trials(public)
    for (idx, _, _), task in zip(mapping, payload):
        check("hidden-" not in str(task), "A private identifier or ineligible query reached the worker")
        if idx % 16 == 6:
            check(len(task["items"]) == 2 and all("amber" not in cell["label"] and "琥珀" not in cell["label"]
                                                  for cell in task["items"]), "Excluded item reached the worker")

    common = ["--panel", panel, "--layout", place, "--receipt", receipt, "--advice", archive]
    if binary:
        common.extend(["--godot", binary.resolve()])

    def run(*args, good=True):
        process = subprocess.run([sys.executable, "-B", HERE / "study.py", *common, *args], cwd=folder,
                                 stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 timeout=180, check=False)
        message = process.stdout.decode("utf-8", errors="replace").replace("\r", "")
        check((process.returncode == 0) == good, "Unexpected pilot status. " + message[-320:])
        check("hidden-" not in message, "Terminal content leak")
        return message

    policy, out, cases = (folder / name for name in ("policy.json", "capture", "answers.json"))
    run("--freeze", policy, "--passes", "2")
    run("--capture", out, "--policy", policy, "--passes", "3", good=False)
    run("--capture", out, "--labels", cases, good=False)
    print(run("--capture", out, "--policy", policy).strip())
    raw_path, seal_path = out / "raw.json", out / "seal.json"
    raw, seal = raw_path.read_bytes(), seal_path.read_bytes()
    checksum = digest(raw)
    data = load(raw)
    summary = data["summary"]
    check(summary["n"] == 192 and summary["eligible"] == 96, "Wrong projection coverage")
    check(all(summary["metamorphic"][key] > 0 for key in CONTROLS), "Untested transformation")
    check(summary["metamorphic"]["reverse"] == summary["metamorphic"]["wire"] == 192, "Control coverage")
    check(all(summary["coverage"][arm]["reasons"]["invalid_layout"] > 0 for arm in ARMS), "Invalid layout dropped")
    check(all(summary["snapshotChecks"].values()), "No active snapshot checks")
    check(all(summary["pairs"][name] > 0 for name in ("agree", "conflict", "neither", "attribute_only", "bge_only")),
          "Pilot must exercise every combination of votes")
    picks = data["policies"]
    check(picks["scene"][1] == 0 and picks["scene"][3] == 1 and picks["scene"][4] == -1,
          "Punctuation, filler or cancellation behavior changed")
    for i in range(192):
        if not routes[i]["scope"]:
            check(all(s[i] == -1 for s in picks.values()), "Changed ineligible host outcome")
        elif picks["scene"][i] >= 0 and picks["bge"][i] >= 0 and picks["scene"][i] != picks["bge"][i]:
            check(picks["hybrid"][i] == picks["agreement"][i] == picks["hybrid_selective"][i] == -1,
                  "Conflict veto bypass")
    run("--check", out, "--policy", policy, "--expected-sha", checksum)
    run("--check", out, "--expected-sha", "0" * 64, good=False)
    check(not cases.exists() and not (out / "report.json").exists(), "Key opened before capture")
    # Even a new local checksum must fail if a control or the archived policy is inconsistent.
    for mutate in ("ballot", "snapshot", "compound"):
        changed = load(raw)
        if mutate == "ballot":
            changed["workers"]["dotnet"][0]["slot"] = 999
        elif mutate == "snapshot":
            changed["workers"]["godot"][0]["checks"][0] = False
        else:
            changed["policies"]["hybrid"][0] = 0
        raw_path.write_bytes(encode(changed))
        seal_path.write_bytes(encode({**load(seal), "rawSha256": digest(raw_path.read_bytes())}))
        run("--check", out, good=False)
    raw_path.write_bytes(raw)
    seal_path.write_bytes(seal)
    changed = load(encode(places))
    changed[0]["items"][1]["x"] += 50
    place.write_bytes(encode(changed))
    run("--check", out, good=False)
    place.write_bytes(encode(places))
    cases.write_bytes(encode(key[::-1]))
    run("--score", out, "--labels", cases, good=False)
    cases.write_bytes(encode(key))
    run("--score", out, "--policy", policy, "--labels", cases, "--expected-sha", checksum)
    run("--check", out, "--labels", cases)
    report = load((out / "report.json").read_bytes())
    check(set(report["all"]) == set(METHODS) and len(report["flips"]) == 45, "Incomplete comparisons")
    baseline = report["all"]["grammar"]
    check((baseline["n"], baseline["exact"], baseline["wanted"], baseline["correct"], baseline["missed"],
           baseline["declined"]) == (192, 144, 84, 36, 48, 96), "Denominator drift")
    for method in METHODS:
        for field in ("exact", "false_previews", "declined", "mistarget", "missed"):
            check(sum(g[method][field] for g in report["group"].values()) == report["all"][method][field],
                  "Group totals do not reconcile")
    for artifact in (out / "policy.json", raw_path, seal_path, out / "report.json"):
        content = artifact.read_text(encoding="utf-8")
        check(all(s not in content for s in ("hidden-", "cobalt", "amber", "蓝色", "琥珀")), "Content disclosure")
    print("Synthetic checks passed. Both SDKs, 192 turns, 45 paired contrasts and all snapshot controls.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", type=Path)
    args = parser.parse_args()
    STAGING.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=STAGING) as temp:
        evaluate(Path(temp), args.godot)
