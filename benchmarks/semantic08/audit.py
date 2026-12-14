"""Pure Python independent replay. No encoder, compiler or SDK is needed to verify a saved run."""

from collections import Counter
from dataclasses import dataclass
import json
import math


def check(condition, message):
    if not condition:
        raise ValueError(message)


def load(path):
    def strict(pairs):
        data = dict(pairs)
        check(len(pairs) == len(data), "Duplicate JSON field")
        return data

    return json.loads(path.read_bytes(), object_pairs_hook=strict)


def text(value, limit=256):
    return isinstance(value, str) and 0 < len(value.strip()) <= len(value) <= limit and "\0" not in value


@dataclass(frozen=True)
class Example:
    identity: tuple
    grammar: tuple
    candidates: tuple
    items: tuple


def inputs(panel, archive):
    """Only public content and the host's decision/scope are projected for inference."""
    worlds = {}
    langs = {"zh", "en"}
    for world in load(panel / "worlds.json"):
        check(set(world) == {"id", "kind", "noun", "items"} and text(world["id"])
              and world["id"] not in worlds and world["kind"] in ("bring", "inspect"), "World fields")
        check(set(world["noun"]) == langs and all(text(v) for v in world["noun"].values()), "Host noun")
        items = world["items"]
        check(2 <= len(items) <= 8 and all(set(item) == {"id", *langs} and all(text(v) for v in item.values())
                                           for item in items), "Public labels")
        check(len(set(x["id"] for x in items)) == len(items), "Duplicate item")
        worlds[world["id"]] = world

    if archive:
        routes = [{k: r[k] for k in ("index", "grammar", "scope")}
                  for run in load(archive)["runs"] for r in run["rows"]]
    else:
        routes = load(panel / "routes.json")
    masked = load(panel / "masked.json")
    check(1 <= len(masked) == len(routes) <= 10000, "Row count")
    by_index = {r["index"]: r for r in routes}
    check(set(by_index) == set(range(len(masked))), "Missing or duplicate index")
    batches = {lang: dict(lang=lang, scenes=[], trials=[]) for lang in langs}
    seen, scopes, rows = set(), {}, []
    for index, (world, lang, utterance) in enumerate(masked):
        check(world in worlds and lang in langs and text(utterance, 512), "Masked turn")
        identity = (world, lang, utterance)
        check(identity not in seen, "Duplicate masked turn")
        seen.add(identity)
        entry = by_index[index]
        check(set(entry) == {"index", "grammar", "scope"} and type(entry["index"]) is int, "Route fields")
        host, scope = entry["grammar"], entry["scope"]
        check(set(host) == {"route", "target", "reason"} and text(host["reason"]), "Host outcome")
        spec = worlds[world]
        items = tuple(item["id"] for item in spec["items"])
        route, target = host["route"], host["target"]
        check(route in ("preview", "none", "cancel", "clarify") and
              (target in items if route == "preview" else target is None), "Host target")
        check(isinstance(scope, list) and all(type(i) is int and 0 <= i < len(items) for i in scope)
              and len(scope) == len(set(scope)), "Scope indices")
        if scope:
            check(route == "clarify" and host["reason"] in ("ambiguous", "no_target") and len(scope) >= 2,
                  "Scope on an ineligible turn")
            key = (lang, world, tuple(scope))
            batch = batches[lang]
            if key not in scopes:
                scopes[key] = len(batch["scenes"])
                batch["scenes"].append(dict(kind=spec["kind"], noun=spec["noun"][lang],
                                            labels=[spec["items"][i][lang] for i in scope]))
            batch["trials"].append(dict(index=index, scene=scopes[key], text=utterance))
        rows.append(Example(identity, (route, target), tuple(items[i] for i in scope), items))
    return rows, batches


def winner(scores, floor, gap):
    ranked = sorted(enumerate(scores), key=lambda x: x[1], reverse=True)
    if ranked[0][1] >= floor and ranked[0][1] - ranked[1][1] >= gap:
        return ranked[0][0]
    return None


def replay(evidence, mode, size):
    """Re-derive the shipping baseline, ablations and the single-encoder research policy."""
    check(set(evidence) == {"full", "clean", "peak", "covered", "veto"}, "Evidence fields")
    full, clean, peak, covered, veto = (evidence[k] for k in ("full", "clean", "peak", "covered", "veto"))
    methods = {"focus": None, "coverage": None, "literal": None, "paired": None, "guarded": None}
    if veto is not None:
        check(mode == "semantic" and veto in {"command", "scope", "relation", "empty", "incomplete"}
              and full == clean == peak == covered == [], "Invalid veto")
        return methods, veto
    for scores in (full, clean, peak):
        check(isinstance(scores, list) and all(type(s) is int and -10000 <= s <= 10000 for s in scores),
              "Score range")
    check(len(full) == size, "Evidence length")
    if mode == "raw":
        check(clean == peak == covered == [], "Baseline evidence")
        slot = winner(full, 7200, 500)
        return {"raw": slot}, "raw" if slot is not None else "uncertain"
    check(len(clean) == len(peak) == len(covered) == size and all(type(x) is bool for x in covered)
          and all(a <= b for a, b in zip(clean, peak)), "Descriptor evidence")
    methods["focus"] = winner(clean, 7200, 500)
    if sum(covered) > 1:
        return methods, "shared"
    if sum(covered) == 1:
        slot = covered.index(True)
        methods["coverage"] = slot
        if slot == winner(clean, 5000, 200):
            methods.update(literal=slot, paired=slot, guarded=slot)
            return methods, "literal"
        return methods, "conflict"
    slot = winner(clean, 5000, 500)
    if slot is None or winner(peak, 6000, 500) != slot:
        return methods, "uncertain"
    methods["paired"] = slot
    if winner(full, 5000, 500) != slot:
        return methods, "context"
    methods["guarded"] = slot
    return methods, "semantic"


def timing(samples):
    values = sorted(samples)
    return {"n": len(values), **{k: values[math.ceil(q * len(values)) - 1] if values else None
                                 for q, k in ((.5, "p50Us"), (.95, "p95Us"))}}


def audit(run, rows, batches, archive):
    predictions = {name: [row.grammar for row in rows]
                   for name in ("grammar", "raw", "focus", "coverage", "literal", "paired", "guarded")}
    previous = {} if not archive else {row["index"]: row["review"]
                                       for batch in load(archive)["runs"] for row in batch["rows"]}
    needed = {(lang, mode) for lang in batches if batches[lang]["trials"] for mode in ("raw", "semantic")}
    passes = run["passes"]
    check(type(passes) is int and 2 <= passes <= 20, "Timing passes")
    costs = {}
    for worker in run["runs"]:
        lang, mode = worker["lang"], worker["mode"]
        check((lang, mode) in needed and worker["passes"] == passes, "Unexpected process")
        needed.remove((lang, mode))
        batch = batches[lang]
        check([r["index"] for r in worker["rows"]] == [t["index"] for t in batch["trials"]]
              and worker["reversed"] == len(batch["trials"]), "Trial coverage")
        indexes = worker["indexes"]
        check(len(indexes) == len(batch["scenes"]), "Scene coverage")
        for index, scene in zip(indexes, batch["scenes"]):
            check(1 <= index["vectorCount"] <= len(scene["labels"]) * (1 if mode == "raw" else 14),
                  "Index budget")
        times = [worker["openUs"], worker["verifyUs"], *(v["buildUs"] for v in indexes)]
        check(all(type(i) is int and i >= 0 for i in times), "Setup timings")
        reasons, first, all_calls, active, encoded = Counter(), [], [], [], []
        for record in worker["rows"]:
            idx = record["index"]
            offer, evidence = rows[idx].candidates, record["evidence"]
            methods, reason = replay(evidence, mode, len(offer))
            selected = methods["raw" if mode == "raw" else "guarded"]
            check(record["vote"] == {"slot": selected, "reason": reason}, "Worker policy mismatch")
            if archive and mode == "raw":
                result = previous[idx]
                check(result["scores"] == evidence["full"] and
                      (result["bge"]["target"] if result["bge"] else None) ==
                      (offer[selected] if selected is not None else None), "Frozen BGE mismatch")
            for name, slot in methods.items():
                if slot is not None:
                    predictions[name][idx] = ("preview", offer[slot])
            reasons[reason] += 1
            total, query = record["totalUs"], record["encodeUs"]
            check(len(total) == len(query) == passes and all(type(t) is int and type(q) is int
                  and t >= q >= 0 and (q > 0) == (evidence["veto"] is None) for t, q in zip(total, query)),
                  "Timing trace")
            first.append(total[0])
            all_calls.extend(total[1:])
            if evidence["veto"] is None:
                active.extend(total[1:])
                encoded.extend(query[1:])
        costs[f"{lang}-{mode}"] = dict(verifyUs=worker["verifyUs"], openUs=worker["openUs"],
            indexUs=sum(i["buildUs"] for i in indexes), scopeBuild=timing(i["buildUs"] for i in indexes),
            vectors=sum(i["vectorCount"] for i in indexes), reasons=dict(reasons), firstPass=timing(first),
            warmAll=timing(all_calls), warmEncoded=timing(active), encodeOnly=timing(encoded))
    check(not needed, "Missing process")
    return predictions, costs


def evaluate(key, rows, predictions):
    check(len(key) == len(rows), "Key length")
    expected, groups = [], []
    for row, case in zip(rows, key):
        check(len(case) == 6 and tuple(case[:3]) == row.identity and text(case[5]), "Key alignment")
        route, target = case[3:5]
        check(route in ("preview", "none", "cancel", "clarify") and
              (target in row.items if route == "preview" else target in (None, "")), "Expected target")
        expected.append((route, target or None))
        groups.append(case[5])

    def totals(indices, methods):
        result = {}
        for name in methods:
            pairs = [(expected[i], predictions[name][i]) for i in indices]
            wanted = sum(a[0] == "preview" for a, _ in pairs)
            correct = sum(a == b and a[0] == "preview" for a, b in pairs)
            unwanted = sum(a[0] != "preview" and b[0] == "preview" for a, b in pairs)
            mistarget = sum(a[0] == b[0] == "preview" and a != b for a, b in pairs)
            result[name] = dict(n=len(indices), exact=sum(a == b for a, b in pairs), wanted=wanted,
                correct=correct, wrong=unwanted + mistarget, unwanted=unwanted, mistarget=mistarget,
                missed=wanted - correct - mistarget)
        return result

    def shifts(start, end):
        changed = [(a, b, truth) for a, b, truth in zip(predictions[start], predictions[end], expected) if a != b]
        helped = sum(b == truth for _, b, truth in changed)
        harmed = sum(a == truth for a, _, truth in changed)
        return dict(helped=helped, harmed=harmed, stillWrong=len(changed) - helped - harmed)

    picked = ("raw", "guarded")
    language = {lang: totals([i for i, r in enumerate(rows) if r.identity[1] == lang], picked)
                for lang in ("zh", "en")}
    group = {g: totals([i for i, v in enumerate(groups) if v == g], picked) for g in sorted(set(groups))}
    flips = {f"{method}-to-guarded": shifts(method, "guarded") for method in predictions if method != "guarded"}
    return dict(all=totals(range(len(rows)), predictions), language=language, group=group, flips=flips,
                eligible=totals([i for i, r in enumerate(rows) if r.candidates], picked))
