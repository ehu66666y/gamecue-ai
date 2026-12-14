"""Join references only after verifying the complete, sealed predictions. Never initiate inference."""

from collections import Counter
from itertools import combinations
import json
import math

from audit import LANGS, POLICIES, digest, line, read_bytes, require


def references(data, rows, worlds):
    cases = read_bytes(data)
    require(type(cases) is list and len(cases) == len(rows), "reference count")
    for row, case in zip(rows, cases):
        require(type(case) is list and len(case) == 6 and case[:3] == row, "misaligned reference")
        route, target, group = case[3:]
        require(route in ("preview", "none", "clarify", "cancel"), "invalid reference route")
        require(target in {i["id"] for i in worlds[row[0]]["items"]} if route == "preview" else target in ("", None),
                "invalid reference target")
        line(group, 80)
    return cases


def classification(prediction, case):
    route, target = case[3:5]
    preview = prediction["route"] == "preview"
    exact = prediction["route"] == route and (not preview or prediction["target"] == target)
    return exact, preview and not exact


def evaluate(indices, cases, paired, observations):
    eligible = [i for i in indices if observations[i] is not None]
    weak = [i for i in eligible if observations[i]["gate"] == "uncertain"]
    results = {"n": len(indices), "eligible": len(eligible), "bge_abstained": len(weak), "policies": {}, "changes": {}}
    flags = {}
    for key in POLICIES:
        flags[key] = [classification(paired[i][key], cases[i]) for i in indices]
        correct = sum(right for right, _ in flags[key])
        false_previews = sum(wrong for _, wrong in flags[key])
        unwanted = sum(wrong and cases[i][3] != "preview" for i, (_, wrong) in zip(indices, flags[key]))
        selected = weak if key == "selective" else eligible if key == "all" else []
        replies = [observations[i]["reply"] for i in selected]
        results["policies"][key] = {
            "exact": correct, "errors": len(indices) - correct, "false_previews": false_previews,
            "unrequested_previews": unwanted, "wrong_targets": false_previews - unwanted,
            "missed_previews": sum(cases[i][3] == "preview" and paired[i][key]["route"] != "preview"
                                   for i in indices),
            "routes": dict(Counter(paired[i][key]["route"] for i in indices)),
            "review_rows": len(selected),
            "gguf_reply": dict(Counter(r["decision"] for r in replies if r["source"] == "gguf")),
            "review_fallback": dict(Counter(r["reason"] for r in replies if r["source"] == "local")),
            "effective_review": dict(Counter(observations[i]["reviewed"]["reason"] for i in selected)),
        }
    for first, second in combinations(POLICIES, 2):
        pairs = list(zip(flags[first], flags[second]))
        helpful = sum(not a and b for (a, _), (b, _) in pairs)
        harmful = sum(a and not b for (a, _), (b, _) in pairs)
        results["changes"][first + "_to_" + second] = {
            "helpful": helpful, "harmful": harmful, "net": helpful - harmful,
            "false_previews_added": sum(not a and b for (_, a), (_, b) in pairs),
            "false_previews_removed": sum(a and not b for (_, a), (_, b) in pairs),
            "changed_but_still_wrong": sum(not a and not b and
                (paired[i][first]["route"], paired[i][first]["target"]) !=
                (paired[i][second]["route"], paired[i][second]["target"])
                for i, ((a, _), (b, _)) in zip(indices, pairs))
        }
    return results


def times(values):
    if not values:
        return {"n": 0}
    ordered = sorted(values)
    return {"n": len(values), "first_us": values[0], "sum_us": sum(values), "max_us": ordered[-1],
            **{f"p{p}_us": ordered[math.ceil(p * len(values) / 100) - 1] for p in (50, 95)}}


def durations(raw):
    report = {"broker_start_us": raw["brokerStartUs"], "languages": {}}
    dispatch = []
    for run in raw["runs"]:
        rows = run["rows"]
        reviews = [row["review"] for row in rows if row["review"] is not None]
        dispatch.extend(r["brokerUs"] for r in reviews)
        measurements = {"encoder_verification_us": run["verifyUs"], "encoder_open_us": run["openUs"]}
        columns = {
            "grammar": [row["localUs"] for row in rows],
            "label_cache_miss": [r["labelsUs"] for r in reviews if not r["hit"]],
            "label_cache_hit": [r["labelsUs"] for r in reviews if r["hit"]],
            **{key: [r[key + "Us"] for r in reviews if r[key + "Us"] is not None]
               for key in ("query", "rank", "plan", "bge", "fork", "throttle", "broker", "finish")}
        }
        for key, values in columns.items():
            measurements[key] = {"observed": times(values), "after_first": times(values[1:])}
        report["languages"][run["lang"]] = measurements
    report["single_broker"] = {"observed": times(dispatch), "after_first": times(dispatch[1:])}
    return report


def chart(summary, zh):
    """Vector report from paired counts. Show both accuracy and the cost of incorrect preview proposals."""
    def tr(en, cn):
        return cn if zh else en

    def text(x, y, content, size=16, color="#1c383d", weight=400, anchor="start"):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}" '
                   f'text-anchor="{anchor}">{content}</text>')

    result = summary["total"]
    n = result["n"]
    title = tr("How often does review correct a decision?", "复核纠正了多少次判断？")
    sample = tr("Synthetic pilot", "合成预试") if summary["mode"] == "pilot" else tr("Paired capture", "配对实测")
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="590" viewBox="0 0 1200 590" '
           'font-family="Segoe UI, Microsoft YaHei, sans-serif" role="img">',
           f'<title>{title}</title>', '<rect width="1200" height="590" fill="#faf9f4"/>']
    text(46, 48, f"GAMECUE AI    /    {sample}", 15, "#537172", 600)
    text(46, 104, title, 32, weight=650)
    number = result["eligible"]
    text(46, 143, tr(f"{n} turns in six rooms · {number} eligible for review · Chinese and English",
                     f"6 个场景，共 {n} 条中英文请求，其中 {number} 条符合复核条件"), 18)
    colors = ("#167760", "#ba4c32", "#dbdcd3")
    legend = (tr("Exact", "完全正确"), tr("False preview", "错误预览"), tr("Other error", "其他错误"))
    for x, color, label in zip((262, 396, 565), colors, legend):
        svg.append(f'<rect x="{x}" y="188" width="13" height="13" fill="{color}"/>')
        text(x + 22, 200, label, 14)
    for x, label in zip((750, 845, 995, 1130), (tr("Exact", "正确"), tr("False picks", "错误预览"),
            tr("Fixed / Lost", "纠正 / 误改"), tr("Reviews", "复核条数"))):
        text(x, 200, label, 15, weight=600, anchor="middle")
    names = (tr("Local grammar", "本地语法"), tr("BGE gate", "BGE 条件选择"),
             tr("Selective review", "存疑时复核"), tr("All eligible", "逐条复核"))
    for j, key in enumerate(POLICIES):
        y = 249 + 62 * j
        data = result["policies"][key]
        exact, false = data["exact"], data["false_previews"]
        change = result["changes"].get("grammar_to_" + key)
        flips = f"{change['helpful']} / {change['harmful']}" if change else "—"
        text(46, y, names[j], 18, weight=600)
        left = 262
        for color, count in zip(colors, (exact, false, n - exact - false)):
            width = 410 * count / n
            svg.append(f'<rect x="{left:.3f}" y="{y - 19}" width="{width:.3f}" height="24" fill="{color}"/>')
            left += width
        for x, value in zip((750, 845, 995, 1130), (f"{exact}/{n}", false, flips, data["review_rows"])):
            text(x, y, value, 18, anchor="middle")
    svg.append('<path d="M46 479H1154" stroke="#c6cdc6"/>')
    text(46, 509, tr("Fixed and lost are relative to grammar. Wrong targets and unwarranted previews count as false.",
                     "纠正和误改均以本地语法为基准。选错对象和本不该给出的预览都计入错误预览。"))
    text(46, 537, tr("Abstentions stay in the denominator. Selective and full review share one observation per eligible turn.",
                     "弃权也计入分母。两种复核策略共用每条合格请求的同一次实测答复。"))
    text(46, 567, "SHA-256  " + summary["predictions_sha256"], 13, "#537172")
    return ("\n".join(svg) + "\n</svg>\n").encode()


def score(raw, rows, worlds, paired, checksum, reference_path, out):
    data = reference_path.read_bytes()
    cases = references(data, rows, worlds)
    observations = {row["index"]: row["review"] for run in raw["runs"] for row in run["rows"]}

    def subset(column=None, value=None):
        indices = [i for i, case in enumerate(cases) if column is None or case[column] == value]
        return evaluate(indices, cases, paired, observations)

    summary = {"schema": "advice08-score-v1", "mode": raw["mode"], "predictions_sha256": checksum,
               "cases_sha256": digest(data), "total": subset(), "timings": durations(raw)}
    for key, col, values in (("language", 1, LANGS), ("world", 0, sorted(worlds)),
                             ("group", 5, sorted({case[5] for case in cases}))):
        summary[key] = {value: subset(col, value) for value in values}
    outputs = {"summary.json": (json.dumps(summary, indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode(),
               "review.svg": chart(summary, False), "review.zh-CN.svg": chart(summary, True)}
    for name, contents in outputs.items():
        path = out / name
        if path.exists():
            require(path.read_bytes() == contents, "existing score or chart differs from recomputation")
        else:
            with path.open("xb") as stream:
                stream.write(contents)
    print("Checked summary and both charts.")
