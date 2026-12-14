"""Recount the broker-to-CPU experiment without starting an engine, loading a model or importing the launcher."""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE.parent / "results/2026-12-14-providers08"
LOCK = "83110cdf902f72cdcc949b76060411e1bde2661979e7925700ea6dfb0117f5dc"
CAPTURE = "089b539c0493f7789fa14d94554901d8b276d3dfa962fd6348d3c8f646ea8b32"
STARTUP = "437981a272c19616773b6c94d1751a10cde88f63933209a028e6a9dd3d7c7533"
ARMS = ("direct", "uncached", "cached")
ORDERS = tuple(permutations(ARMS))
OPTIONS = {"c1", "c2", "c3"}
FAMILY = {"literal": 6, "paraphrase": 5, "repair": 5, "ambiguous": 6, "withdraw": 4, "reported": 3, "aside": 3}


def require(condition, what):
    if not condition:
        raise ValueError(what)


def verified(path, fingerprint):
    data = path.read_bytes()
    require(sha256(data).hexdigest() == fingerprint, "Changed input " + path.name)
    return data


def entries(name):
    rows = [json.loads(record) for record in (HERE / name).read_bytes().splitlines()]
    require([r["id"] for r in rows] == list(range(1, 65)), "Turns out of order")
    return rows


def latency(values):
    if not values:
        return {"n": 0}
    ordered = sorted(values)
    n = len(ordered)
    return {"n": n, "first": values[0], "max": ordered[-1],
            **{f"p{p}": ordered[(p*n - 1) // 100] for p in (50, 95, 99)}}


def validate(rows):
    require(len(rows) == 192, "Expected exactly one observation per turn and configuration")
    groups = {arm: [] for arm in ARMS}
    for i, row in enumerate(rows):
        n, place = divmod(i, 3)
        arm = ORDERS[n % 6][place]
        require(row["id"] == n + 1 and row["arm"] == arm, "Unexpected call order")
        require(type(row["us"]) is int and row["us"] > 0, "Missing full response duration")
        reply = row["result"]
        active = reply["decision"] == "preview"
        require(reply["decision"] in ("preview", "abstain", "clarify"), "Unknown result")
        require((active and reply.get("choiceId") in OPTIONS) or (not active and "choiceId" not in reply),
                "Unexpected temporary choice")
        if reply["reason"] == "ok":
            require(reply["source"] == ("gguf" if arm == "direct" else "lan"), "Wrong path")
        else:
            require(reply["source"] == "local" and reply["decision"] == "abstain", "Not a safe fallback")
        http = row["http"]
        if http is not None:
            require(arm != "direct" and re.fullmatch("[a-f0-9]{64}", http["input"]), "Unrecognized dispatch")
            require(0 < http["us"] <= row["us"], "Invalid provider timing")
            if http["status"] == 200:
                require(all(type(http[k]) is int and http[k] >= 0
                            for k in ("cache", "prompt_evaluated", "prompt", "completion")), "Token counts")
                require(http["cache"] + http["prompt_evaluated"] == http["prompt"], "Missing token accounting")
        else:
            require(reply["source"] != "lan", "No provider evidence")
        groups[arm].append(row)
    return groups


def outcome(row):
    result = row["result"]
    return result.get("choiceId", result["decision"])


def match(answer, row):
    return row["result"]["reason"] == "ok" and answer["choice"] == outcome(row)


def score(observations, answers):
    stats = Counter({k: 0 for k in ("matched", "includingFallback", "wanted", "target", "miss", "mistarget",
                                     "unrequested", "preview", "wrongPreview", "received")})
    mismatches, bad = [], []
    for row, answer in zip(observations, answers, strict=True):
        value, expected = outcome(row), answer["choice"]
        wanted = expected in OPTIONS
        chose = value in OPTIONS
        stats["received"] += row["result"]["reason"] == "ok"
        stats["matched"] += match(answer, row)
        stats["includingFallback"] += (value == expected)
        stats["wanted"] += wanted
        stats["preview"] += chose
        stats["target"] += wanted and value == expected
        stats["miss"] += wanted and not chose
        stats["mistarget"] += wanted and chose and value != expected
        stats["unrequested"] += not wanted and chose
        if not match(answer, row):
            mismatches.append(row["id"])
        if chose and value != expected:
            stats["wrongPreview"] += 1
            bad.append(row["id"])
    calls = [r for r in observations if r["http"] is not None]
    require(stats["target"] + stats["miss"] + stats["mistarget"] == stats["wanted"], "Target accounting")
    return {"n": len(answers), **stats, "reasons": dict(Counter(r["result"]["reason"] for r in observations)),
            "mismatchedIds": mismatches, "wrongPreviewIds": bad,
            "wallUs": latency([r["us"] for r in observations]),
            "forwardedWallUs": latency([r["us"] for r in calls]),
            "upstreamUs": latency([r["http"]["us"] for r in calls]),
            "prompt": {k: sum(r["http"][k] or 0 for r in calls)
                       for k in ("prompt", "cache", "completion", "prompt_evaluated")} if calls else None}


def paired(groups, answers):
    helpful, harmful, changed, deltas, marked = [], [], [], [], []
    for a, b, label in zip(groups["uncached"], groups["cached"], answers, strict=True):
        if a["result"] != b["result"]:
            changed.append(a["id"])
        if match(label, a) and not match(label, b):
            harmful.append(a["id"])
        elif match(label, b) and not match(label, a):
            helpful.append(a["id"])
        x, y = a["http"], b["http"]
        require((x is None) == (y is None), "Mismatched dispatches")
        if x is not None:
            require(x["input"] == y["input"], "HTTP inputs changed")
            deltas.append(a["us"] - b["us"])
            if y["cache"]:
                marked.append(b["id"])
    return {"different": changed, "helpful": helpful, "harmful": harmful, "cachedIds": marked,
            "matchedDispatches": len(deltas), "faster": sum(d > 0 for d in deltas),
            "wallSavedUs": latency(deltas)}


def recount():
    plan = json.loads(verified(HERE / "plan.json", LOCK))
    for key, digest in plan["inputs"].items():
        path = ROOT / key
        archived = HERE / "pinned" / (path.name + ".txt")
        verified(archived if archived.exists() else path, digest)
    startup = json.loads(verified(OUT / "startup.json", STARTUP))
    known = json.loads((ROOT / "native/sources.json").read_bytes())
    require(startup["model"] == known["qwen2.5-0.5b-instruct-q4_k_m.gguf"]["sha256"] and
            startup["vendor"] == known["llama-cpu.zip"]["sha256"], "Unexpected local model or CPU build")
    prompts, answers, judge = (entries(name + ".jsonl") for name in ("prompts", "answers", "judge"))
    require(len({p["text"] for p in prompts}) == 64, "Repeated text")
    require(sorted(Counter(p["world"] for p in prompts).values()) == [16] * 4, "Unbalanced worlds")
    for lang in ("en", "zh"):
        ids = [i for i, p in enumerate(prompts) if p["lang"] == lang]
        require(Counter(answers[i]["family"] for i in ids) == FAMILY, "Unexpected family counts")
    for prompt, answer in zip(prompts, answers, strict=True):
        options = prompt["choices"]
        require({choice["id"] for choice in options} == OPTIONS
                and sorted(c["rank"] for c in options) == [1, 2, 3], "Choice identifiers")
        family = answer["family"]
        valid = (OPTIONS if family in ("literal", "paraphrase", "repair")
                 else {"clarify" if family == "ambiguous" else "abstain"})
        require(answer["choice"] in valid, "Inconsistent label")
    rows = [json.loads(record) for record in verified(OUT / "observations.jsonl", CAPTURE).splitlines()]
    groups = validate(rows)
    report = {"schema": "provider-comparison-v1", "recording": CAPTURE, "startup": startup,
              "labelsAgreed": sum(a["choice"] == b["choice"] for a, b in zip(answers, judge, strict=True)),
              "overall": {arm: score(v, answers) for arm, v in groups.items()},
              "httpPair": paired(groups, answers)}
    for key, data in (("family", answers), ("world", prompts), ("lang", prompts)):
        report[key] = {}
        for field in sorted({r[key] for r in data}):
            ids = [i for i, r in enumerate(data) if r[key] == field]
            report[key][field] = {k: score([group[i] for i in ids], [answers[i] for i in ids])
                                  for k, group in groups.items()}
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    report = recount()
    raw = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode("ascii")
    if args.check:
        require((OUT / "summary.json").read_bytes() == raw, "Recount differs from stored report")
    else:
        (OUT / "summary.json").write_bytes(raw)
    for arm, record in report["overall"].items():
        print(f'{arm}: {record["matched"]}/{record["n"]} with a response, '
              f'{record["includingFallback"]} including local fallback, '
              f'{record["target"]}/{record["wanted"]} targets, {record["wrongPreview"]} wrong suggestions, '
              f'client p95 {record["wallUs"]["p95"]} us')
    pairs = report["httpPair"]
    print(f'Identical HTTP inputs on {pairs["matchedDispatches"]} forwarded turns. '
          f'Outcome changed on {len(pairs["different"])} turns.')


if __name__ == "__main__":
    main()
