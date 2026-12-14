"""Check both engines, replay the fixed policies, then optionally join a separately supplied key."""

from collections import Counter
from math import ceil

from panel import LANGS, ROUTES, check, encode, exact, line


REASONS = {"match", "ambiguous", "no_match", "invalid_text", "invalid_rows", "invalid_vocabulary",
           "unknown_word", "incomplete", "invalid_correction", "conflict", "missing_geometry",
           "duplicate_cell", "missing_anchor", "ambiguous_anchor", "invalid_layout"}
RELATIONS = {"", "attribute", "above", "below", "left", "right", "diagonal", "adjacent", "between",
             "leftmost", "rightmost", "topmost", "bottommost"}


def timings(samples):
    values = sorted(samples)
    return dict(n=len(values), **{key: values[ceil(q * len(values)) - 1] if values else None
                                for key, q in (("p50Us", .50), ("p95Us", .95))})


def validate(row, task, passes):
    exact(row, "slot reverse us reason relation clues matches immediate corrected")
    size = len(task["items"])
    slot = row["slot"]
    check(type(slot) is int and -1 <= slot < size and type(row["reverse"]) is int and
          row["reverse"] == (-1 if slot < 0 else size - 1 - slot), "Order-sensitive choice")
    check(type(row["matches"]) is int and 0 <= row["matches"] <= size and type(row["clues"]) is int
          and 0 <= row["clues"] <= 256 and all(type(row[k]) is bool for k in ("immediate", "corrected")),
          "Diagnostic fields")
    check(row["relation"] in RELATIONS and row["reason"] in REASONS and
          (row["reason"] == "match") == (slot >= 0) == (row["matches"] == 1) and
          (row["reason"] == "ambiguous") == (row["matches"] > 1) and
          (row["reason"] != "invalid_layout") == task["valid"], "Diagnostic inconsistency")
    check(type(row["us"]) is list and len(row["us"]) == passes and
          all(type(t) is int and t >= 0 for t in row["us"]), "Timing samples")
    return {key: value for key, value in row.items() if key != "us"}


def replay(panel, engines, passes):
    """-1 always preserves the grammar route, including every direct preview and cancellation."""
    check(type(passes) is int and 2 <= passes <= 20, "Timing passes")
    exact(engines, "dotnet godot")
    evidence, cost = {}, {}
    for engine in ("dotnet", "godot"):
        rows = engines[engine]
        check(type(rows) is list and len(rows) == len(panel.tasks), "Worker coverage")
        timing = {name: [] for name in panel.variants}
        for task, key, row in zip(panel.tasks, panel.mapping, rows):
            decision = validate(row, task, passes)
            if engine == "dotnet":
                evidence[key] = decision
            else:
                check(evidence[key] == decision, "Cross-engine diagnostic difference")
            timing[key[1]].extend(row["us"])
        cost[engine] = {key: timings(samples) for key, samples in timing.items()}

    eligible = [i for i, scope in enumerate(panel.scopes) if scope]
    check(len(evidence) == len(eligible) * len(panel.variants), "Missing variant")
    picks = {name: [-1] * len(panel.turns) for name in panel.variants}
    coverage = {}
    for name in panel.variants:
        rows = [evidence[i, name] for i in eligible]
        for index, row in zip(eligible, rows):
            picks[name][index] = row["slot"]
        chosen = [row for row in rows if row["slot"] >= 0]
        coverage[name] = dict(n=len(rows), votes=len(chosen), abstained=len(rows) - len(chosen),
                              reasons=dict(Counter(r["reason"] for r in rows)),
                              chosenRelations=dict(Counter(r["relation"] for r in chosen)),
                              corrections=sum(r["corrected"] for r in chosen),
                              immediate=sum(r["immediate"] for r in chosen))

    comparison = {}
    if "predictions.json" in panel.hashes:
        check(set(panel.archived) == set(eligible), "Archived coverage")
        for name in ("bge", "selective"):
            picks[name] = [-1] * len(panel.turns)
        if "scene" in picks:
            for name in ("hybrid", "hybrid_selective", "agreement"):
                picks[name] = [-1] * len(panel.turns)
        weak, saved, conflicts = 0, 0, 0
        for idx in eligible:
            bge, reviewed = panel.archived[idx]
            picks["bge"][idx] = bge
            picks["selective"][idx] = bge if bge >= 0 else reviewed
            weak += bge < 0
            if "scene" in picks:
                scene = picks["scene"][idx]
                local = bge if bge >= 0 else scene
                picks["hybrid"][idx] = local
                picks["hybrid_selective"][idx] = local if local >= 0 else reviewed
                picks["agreement"][idx] = bge if bge == scene else -1
                saved += bge < 0 <= scene
                conflicts += bge >= 0 and scene >= 0 and bge != scene
        comparison["selectiveReviewRows"] = weak
        if "scene" in picks:
            comparison.update(hybridSelectiveReviewRows=weak - saved, avoidedReviews=saved, localConflicts=conflicts)
    for slots in picks.values():
        check(all(-1 <= slot < len(scope) for slot, scope in zip(slots, panel.scopes)), "Pick outside host offer")
    summary = dict(n=len(panel.turns), eligible=len(eligible), passes=passes, coverage=coverage,
                   time=cost, archive=comparison)
    return picks, summary, evidence


def score(panel, picks, evidence, key):
    check(type(key) is list and len(key) == len(panel.turns), "Key coverage")
    expected, groups = [], []
    for case, masked in zip(key, panel.turns):
        check(type(case) is list and len(case) == 6 and case[:3] == masked, "Key alignment")
        route, target, group = case[3:]
        allowed = [item["id"] for item in panel.worlds[masked[0]]["items"]]
        check(route in ROUTES and (target in allowed if route == "preview" else target in (None, ""))
              and line(group, 80), "Invalid key fields")
        expected.append((route, target or None))
        groups.append(group)

    grammar = [(r["grammar"]["route"], r["grammar"]["target"]) for r in panel.routes]
    predictions = {"grammar": grammar}
    for name, slots in picks.items():
        predictions[name] = [("preview", panel.scopes[i][slot]) if slot >= 0 else grammar[i]
                             for i, slot in enumerate(slots)]

    def totals(indices):
        results = {}
        for name, predictions_for_arm in predictions.items():
            pairs = [(expected[i], predictions_for_arm[i]) for i in indices]
            wanted = sum(truth[0] == "preview" for truth, _ in pairs)
            correct = sum(truth == pick and pick[0] == "preview" for truth, pick in pairs)
            unwanted = sum(truth[0] != "preview" and pick[0] == "preview" for truth, pick in pairs)
            mistarget = sum(truth[0] == pick[0] == "preview" and truth != pick for truth, pick in pairs)
            results[name] = dict(n=len(indices), exact=sum(a == b for a, b in pairs), wanted=wanted,
                                 correct=correct, wrong=unwanted + mistarget, unwanted=unwanted,
                                 mistarget=mistarget, missed=wanted - correct - mistarget)
        return results

    def shift(start, end):
        a, b = predictions[start], predictions[end]
        changed = [i for i in range(len(key)) if a[i] != b[i]]
        helped = sum(b[i] == expected[i] for i in changed)
        harmed = sum(a[i] == expected[i] for i in changed)
        result = dict(helped=helped, harmed=harmed, stillWrong=len(changed) - helped - harmed)
        if end in panel.variants:
            strata = {}
            for i in changed:
                row = evidence[i, end]
                code = row["relation"] if row["slot"] >= 0 else row["reason"]
                values = strata.setdefault(code, dict(helped=0, harmed=0, stillWrong=0))
                outcome = "helped" if b[i] == expected[i] else "harmed" if a[i] == expected[i] else "stillWrong"
                values[outcome] += 1
            result["byEvidence"] = strata
        return result

    contrasts = [("grammar", name) for name in picks] + [
        ("labels", "grid"), ("labels", "aliases"), ("labels", "scene"), ("grid", "scene"),
        ("aliases", "scene"), ("bge", "scene"), ("bge", "hybrid"), ("selective", "hybrid_selective")]
    flips = {a + "-to-" + b: shift(a, b) for a, b in contrasts if a in predictions and b in predictions}
    by_language = {lang: totals([i for i, turn in enumerate(panel.turns) if turn[1] == lang]) for lang in LANGS}
    # Group membership is useful for auditing. Neither keys nor per-turn outcomes go in the report.
    by_group = {f"g{n + 1}": totals([i for i, g in enumerate(groups) if g == group])
                for n, group in enumerate(dict.fromkeys(groups))}
    return dict(all=totals(range(len(key))), eligible=totals([i for i, scope in enumerate(panel.scopes) if scope]),
                language=by_language, group=by_group, flips=flips)
