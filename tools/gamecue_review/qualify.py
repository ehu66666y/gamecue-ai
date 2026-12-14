"""Score first-turn GameCue 0.8 review records offline. A pass qualifies for shadow testing only."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from math import isfinite, sqrt
from pathlib import Path
import re


SCHEMA = "gamecue-review-qualification/v1"
ACTIONS = ("literal", "paraphrase", "repair")
FAMILIES = ACTIONS + ("ambiguous", "withdraw", "reported", "aside")
KINDS = ("bring", "visit", "light", "dialogue", "inspect", "follow", "gesture", "custom")
FALLBACKS = ("disabled", "invalid", "timeout", "limit", "replay", "unavailable")
TOKEN_FIELDS = ("cache", "prompt_evaluated", "prompt", "completion")
MAX_ID = 2**31 - 1  # Stay within the signed integer range of the original panel.
MAX_LINE = 64 * 1024


class InvalidInput(ValueError):
    """Errors contain only fixed descriptions and line numbers, never user input."""


def require(ok, message):
    if not ok:
        raise InvalidInput(message)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate JSON field")
    return obj


def finite(number):
    value = float(number)
    require(isfinite(value), "non-finite number")
    return value


def strict_loads(text):
    require(isinstance(text, str), "expected JSON text")
    try:
        return json.loads(text, object_pairs_hook=unique, parse_constant=finite, parse_float=finite)
    except InvalidInput:
        raise
    except (ValueError, RecursionError):
        raise InvalidInput("malformed JSON") from None


def integer(value, minimum=1, maximum=2**53 - 1):
    return type(value) is int and minimum <= value <= maximum


def fields(obj, required, optional=()):
    keys = set(required.split())
    require(isinstance(obj, dict) and keys <= obj.keys() <= keys.union(optional),
            "missing or unknown fields")


def single_line(value, limit):
    # ReviewWire measures string lengths in UTF-16 code units.
    return (isinstance(value, str) and value.strip() and
            not re.search(r"[\x00-\x1f\x7f-\x9f\u2028-\u202e\u2066-\u2069\ud800-\udfff]", value)
            and len(value.encode("utf-16-le")) <= limit * 2)


def read_rows(path, role, consume):
    # Accept a UTF-8 BOM on the first line for Windows editors. Do not open UNC paths.
    require(not str(path).replace("\\", "/").startswith("//"), f"{role} requires a local file")
    number = 0
    try:
        file = Path(path)
        require(file.is_file(), "expected a regular file")
        with file.open("rb") as stream:
            while raw := stream.readline(MAX_LINE + 1):
                number += 1
                require(len(raw) <= MAX_LINE, "line too long")
                row = strict_loads(raw.decode("utf-8-sig" if number == 1 else "utf-8"))
                require(isinstance(row, dict) and integer(row.get("id"), 1, MAX_ID), "invalid id")
                consume(row)
    except InvalidInput as error:
        raise InvalidInput(f"{role} line {number} {error}") from None
    except UnicodeError:
        raise InvalidInput(f"{role} line {number} invalid UTF-8") from None
    except (OSError, ValueError):
        raise InvalidInput(f"cannot read {role}") from None
    require(number, f"empty {role}")


def read_prompts(path):
    prompts = {}

    def add(row):
        fields(row, "id world lang text choices")
        require(row["id"] not in prompts, "duplicate id")
        require(single_line(row["world"], 120) and single_line(row["text"], 1024),
                "invalid world or text")
        lang = row["lang"]
        require(isinstance(lang, str) and len(lang) <= 35 and
                re.fullmatch(r"[a-zA-Z0-9]{1,8}(?:-[a-zA-Z0-9]{1,8})*", lang), "invalid language")
        choices = row["choices"]
        require(isinstance(choices, list) and 1 <= len(choices) <= 8, "invalid choice count")
        ids = {f"c{i}" for i in range(1, len(choices) + 1)}
        ranks = set(range(1, len(choices) + 1))
        for choice in choices:
            fields(choice, "id label kind rank")
            require(isinstance(choice["id"], str) and choice["id"] in ids, "invalid choice id")
            require(integer(choice["rank"]) and choice["rank"] in ranks, "invalid choice rank")
            require(single_line(choice["label"], 120) and choice["kind"] in KINDS,
                    "invalid choice label or kind")
            ids.remove(choice["id"])
            ranks.remove(choice["rank"])
        prompts[row["id"]] = row

    read_rows(path, "prompts", add)
    return prompts


def prompt_digest(prompt):
    canonical = json.dumps(prompt, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return sha256(canonical.encode("utf-8")).hexdigest()


def offered(prompt, value):
    return any(item["id"] == value for item in prompt["choices"])


def read_answers(path, prompts):
    answers = {}

    def add(row):
        fields(row, "id family choice")
        ident, family, choice = row["id"], row["family"], row["choice"]
        require(ident in prompts and ident not in answers, "unknown or duplicate id")
        require(family in FAMILIES, "unknown family")
        if family in ACTIONS:
            require(offered(prompts[ident], choice), "unknown answer choice")
        else:
            require(choice == ("clarify" if family == "ambiguous" else "abstain"),
                    "answer inconsistent with family")
        answers[ident] = row

    read_rows(path, "answers", add)
    require(answers.keys() == prompts.keys(), "incomplete answers")
    return answers


def validate_arm(name):
    require(isinstance(name, str) and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,63}", name),
            "invalid arm")
    return name


def validate_http(http, wall, reply):
    fields(http, "input status us cache prompt_evaluated prompt completion")
    require(isinstance(http["input"], str) and re.fullmatch("[0-9a-f]{64}", http["input"]),
            "invalid HTTP input digest")
    require(integer(http["us"], 1, wall) and integer(http["status"], 200, 599),
            "invalid HTTP status or duration")
    require(reply["source"] != "gguf" and reply["reason"] not in ("disabled", "limit", "replay"),
            "inconsistent HTTP dispatch")
    if http["status"] != 200:
        require(reply["reason"] in ("timeout", "unavailable"), "inconsistent HTTP failure")
        if all(http[k] is None for k in TOKEN_FIELDS):
            return
    require(all(integer(http[k], 0) for k in TOKEN_FIELDS) and
            http["cache"] + http["prompt_evaluated"] == http["prompt"], "invalid token counts")


def validate_observation(row, prompt):
    fields(row, "id arm us result http", ("promptSha256", "rotated"))
    require(integer(row["id"], 1, MAX_ID) and row["id"] == prompt["id"], "mismatched id")
    validate_arm(row["arm"])
    require(integer(row["us"]), "invalid client duration")
    if "promptSha256" in row:
        require(row["promptSha256"] == prompt_digest(prompt), "prompt digest mismatch")
    if "rotated" in row:
        require(type(row["rotated"]) is bool and "promptSha256" in row, "invalid rotation record")
    reply = row["result"]
    preview = isinstance(reply, dict) and reply.get("decision") == "preview"
    fields(reply, "decision source reason choiceId" if preview else "decision source reason")
    if preview:
        require(offered(prompt, reply["choiceId"]), "unoffered preview")
    else:
        require(reply["decision"] in ("abstain", "clarify"), "invalid decision")
    if reply["reason"] == "ok":
        require(reply["source"] in ("gguf", "lan", "remote"), "invalid service source")
    else:
        require(reply["source"] == "local" and reply["reason"] in FALLBACKS and
                reply["decision"] == "abstain", "invalid fallback")
    if row["http"] is not None:
        validate_http(row["http"], row["us"], reply)
    return row


def read_observations(path, prompts, role="observations"):
    groups = defaultdict(dict)

    def add(row):
        ident = row["id"]
        require(ident in prompts, "unknown id")
        validate_observation(row, prompts[ident])
        group = groups[row["arm"]]
        require(ident not in group, "duplicate arm and id")
        group[ident] = row

    read_rows(path, role, add)
    for group in groups.values():
        require(group.keys() == prompts.keys(), f"incomplete {role} arm")
        sources = {r["result"]["source"] for r in group.values()} - {"local"}
        require(len(sources) <= 1 and not ("gguf" in sources and any(
            r["http"] is not None for r in group.values())), f"inconsistent {role} sources")
        require(len({("promptSha256" in r, r.get("rotated")) for r in group.values()}) == 1,
                f"mixed {role} digests or rotation")
    return dict(groups)


def latency(times):
    if not times:
        return {"n": 0}
    ordered = sorted(times)
    n = len(ordered)
    return {"n": n, "first": times[0], "max": ordered[-1],
            **{f"p{p}": ordered[(p * n - 1) // 100] for p in (50, 95, 99)}}


def wilson(hits, n):
    """Descriptive two-sided interval. Qualification uses observed rates."""
    if not n:
        return None
    z = 1.959963984540054
    center = hits + z*z/2
    radius = z * sqrt(hits * (1 - hits/n) + z*z/4)
    return [0 if hits == 0 else (center-radius)/(n+z*z),
            1 if hits == n else (center+radius)/(n+z*z)]


def outcome(reply):
    return reply.get("choiceId", reply["decision"])


def matched(reply, expected):
    return reply["reason"] == "ok" and outcome(reply) == expected


def wrong_preview(reply, expected):
    return reply["decision"] == "preview" and reply["choiceId"] != expected


def score(group, answers):
    """Keep file order for first-call latency. Join every other field by integer id."""
    n = len(group)
    counts = Counter()
    ids = defaultdict(list)
    reasons = Counter()
    calls, fallback, service = [], [], []
    for ident, row in group.items():
        reply = row["result"]
        family, expected = answers[ident]["family"], answers[ident]["choice"]
        reasons[reply["reason"]] += 1
        ok = reply["reason"] == "ok"
        (service if ok else fallback).append(row["us"])
        wanted, chose = family in ACTIONS, reply["decision"] == "preview"
        correct = outcome(reply) == expected
        counts["includingFallback"] += correct
        counts["wanted"] += wanted
        counts["preview"] += chose
        counts["target"] += wanted and correct
        counts["withdrawals"] += family == "withdraw"
        if not matched(reply, expected):
            ids["mismatched"].append(ident)
        if not ok:
            ids["fallback"].append(ident)
        if wanted and not chose:
            ids["miss"].append(ident)
        if wrong_preview(reply, expected):
            ids["wrongPreview"].append(ident)
            ids["mistarget" if wanted else "unrequested"].append(ident)
        if family == "withdraw" and not correct:
            ids["missedWithdrawal"].append(ident)
        if row["http"] is not None:
            calls.append(row)
            if not ok:
                ids["upstreamFailure"].append(ident)
            if row["http"]["status"] != 200:
                ids["httpError"].append(ident)

    first = next(iter(group.values()))
    source = next((r["result"]["source"] for r in group.values() if r["result"]["reason"] == "ok"), None)
    metered = [r["http"] for r in calls if r["http"]["prompt"] is not None]
    hits, wanted, target = n - len(ids["mismatched"]), counts["wanted"], counts["target"]
    return {
        "n": n, "matched": hits, "accuracy": hits/n, "received": len(service), "source": source,
        "includingFallback": counts["includingFallback"],
        "includingFallbackAccuracy": counts["includingFallback"]/n,
        "wanted": wanted, "target": target, "actionRecall": target/wanted if wanted else None,
        "miss": len(ids["miss"]), "mistarget": len(ids["mistarget"]),
        "preview": counts["preview"], "unrequested": len(ids["unrequested"]),
        "wrongPreview": len(ids["wrongPreview"]), "withdrawals": counts["withdrawals"],
        "missedWithdrawal": len(ids["missedWithdrawal"]), "fallback": len(fallback),
        "timeouts": reasons["timeout"], "reasons": dict(reasons),
        # Only an observer can prove a dispatch. A broker fallback without HTTP telemetry
        # could be a veto before dispatch, a transport problem or an invalid model reply.
        "upstreamFailures": len(ids["upstreamFailure"]), "httpErrors": len(ids["httpError"]),
        "wallUs": latency([r["us"] for r in group.values()]),
        "serviceWallUs": latency(service), "fallbackWallUs": latency(fallback),
        "forwardedWallUs": latency([r["us"] for r in calls]),
        "upstreamUs": latency([r["http"]["us"] for r in calls]),
        "tokenMeasurements": len(metered),
        "prompt": {k: sum(m[k] for m in metered) for k in TOKEN_FIELDS} if metered else None,
        "promptHashesVerified": "promptSha256" in first, "rotated": first.get("rotated"),
        "wilson95": {"accuracy": wilson(hits, n), "actionRecall": wilson(target, wanted),
                     "wrongPreviewPerTurn": wilson(len(ids["wrongPreview"]), n)},
        **{key + "Ids": sorted(ids[key]) for key in (
            "mismatched", "miss", "mistarget", "unrequested", "wrongPreview", "missedWithdrawal",
            "fallback", "upstreamFailure", "httpError")},
    }


def paired(group, baseline, answers):
    changes = {key: [] for key in ("helpful", "harmful", "newWrongPreview", "removedWrongPreview",
                                   "different")}
    for ident in sorted(group):
        old, new = baseline[ident]["result"], group[ident]["result"]
        expected = answers[ident]["choice"]
        if outcome(old) != outcome(new):
            changes["different"].append(ident)
        if matched(new, expected) != matched(old, expected):
            changes["helpful" if matched(new, expected) else "harmful"].append(ident)
        if wrong_preview(new, expected) != wrong_preview(old, expected):
            changes["newWrongPreview" if wrong_preview(new, expected) else
                    "removedWrongPreview"].append(ident)
    return {"n": len(group), **changes}


def slices(key, labels, group, answers):
    partitions = defaultdict(dict)
    for ident, row in group.items():
        partitions[labels[ident][key]][ident] = row
    output = {}
    for name, rows in partitions.items():
        # World names and custom locale tags may contain private identifiers.
        if key == "world" or (key == "lang" and not re.fullmatch(
                r"[a-z]{2,3}(?:-[A-Z][a-z]{3})?(?:-[A-Z]{2}|-[0-9]{3})?", name)):
            name = key[0] + str(min(rows))
        output[name] = score(rows, answers)
    return output


def qualify(args):
    validate_arm(args.arm)
    require(args.comparison is None or args.baseline is not None, "comparison requires baseline")
    if args.baseline is not None:
        validate_arm(args.baseline)
    require(0 < args.min_accuracy <= 1 and 0 < args.min_recall <= 1 and
            integer(args.max_p95_ms, 1, 10000) and integer(args.min_samples, 1, MAX_ID) and
            integer(args.min_actions, 1, MAX_ID) and integer(args.min_per_family, 0, MAX_ID),
            "invalid threshold")
    prompts = read_prompts(args.prompts)
    answers = read_answers(args.answers, prompts)
    groups = read_observations(args.observations, prompts)
    require(args.arm in groups, "candidate arm missing")
    group = groups[args.arm]
    overall = score(group, answers)
    families = slices("family", answers, group, answers)
    short = [f for f in FAMILIES if families.get(f, {}).get("n", 0) < args.min_per_family]
    thresholds = {
        "minAccuracy": args.min_accuracy, "minRecall": args.min_recall,
        "maxWrongPreview": 0, "maxMissedWithdrawal": 0, "maxP95Ms": args.max_p95_ms,
        "minSamples": args.min_samples, "minActions": args.min_actions,
        "minPerFamily": args.min_per_family,
    }
    checks = {
        "minAccuracy": overall["accuracy"] >= args.min_accuracy,
        "minRecall": overall["wanted"] > 0 and overall["actionRecall"] >= args.min_recall,
        "maxWrongPreview": overall["wrongPreview"] == 0,
        "maxMissedWithdrawal": overall["missedWithdrawal"] == 0,
        "maxP95Ms": overall["wallUs"]["p95"] <= args.max_p95_ms * 1000,
        "minSamples": overall["n"] >= args.min_samples,
        "minActions": overall["wanted"] >= args.min_actions,
        "minPerFamily": not short,
    }
    failed = [key for key, passed in checks.items() if not passed]
    report = {
        "schema": SCHEMA, "status": "rejected" if failed else "shadow_only",
        "thresholds": thresholds, "failures": failed, "underfilledFamilies": short,
        "warnings": [] if overall["promptHashesVerified"] else ["missingPromptSha256"],
        "overall": overall, "family": families, "lang": slices("lang", prompts, group, answers),
        "world": slices("world", prompts, group, answers),
    }
    if args.baseline is not None:
        if args.comparison is not None:
            groups = read_observations(args.comparison, prompts, "comparison")
        require(args.baseline != args.arm or (args.comparison is not None and
                not Path(args.comparison).samefile(args.observations)), "baseline equals candidate")
        require(args.baseline in groups, "baseline arm missing")
        baseline = groups[args.baseline]
        report["baseline"] = score(baseline, answers)
        report["paired"] = paired(group, baseline, answers)
        if not report["baseline"]["promptHashesVerified"]:
            report["warnings"].append("missingBaselinePromptSha256")
    return report


class Parser(argparse.ArgumentParser):
    def error(self, message):
        # argparse otherwise echoes arbitrary argument values, including private paths.
        raise InvalidInput("invalid arguments")


def main(argv=None):
    parser = Parser(prog="qualify.py", description=__doc__, allow_abbrev=False,
                    formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    parser.add_argument("prompts", help="local UTF-8 prompt JSONL")
    parser.add_argument("answers", help="held-out answer JSONL")
    parser.add_argument("observations", help="first results for every arm and id")
    parser.add_argument("--arm", required=True, help="candidate arm")
    parser.add_argument("--baseline", help="optional comparison arm")
    parser.add_argument("--comparison", help="separate baseline observations JSONL")
    parser.add_argument("--min-accuracy", type=float, default=0.95, help="service hits / all turns")
    parser.add_argument("--min-recall", type=float, default=0.95, help="targets / requested previews")
    parser.add_argument("--max-p95-ms", type=int, default=4000, help="client P95 including fallbacks")
    parser.add_argument("--min-samples", type=int, default=64, help="minimum total turns")
    parser.add_argument("--min-actions", type=int, default=32, help="minimum requested previews")
    parser.add_argument("--min-per-family", type=int, default=4, help="minimum turns in each family")
    try:
        report = qualify(parser.parse_args(argv))
        status = int(bool(report["failures"]))
    except InvalidInput as error:
        report = {"schema": SCHEMA, "status": "invalid", "error": str(error)}
        status = 2
    except OSError:
        report = {"schema": SCHEMA, "status": "invalid", "error": "cannot compare files"}
        status = 2
    print(json.dumps(report, ensure_ascii=True, allow_nan=False))
    return status


if __name__ == "__main__":
    raise SystemExit(main())
