"""Fixed policy, metamorphic checks and paired scoring. This module never opens a file."""

from collections import Counter
from dataclasses import replace
from itertools import combinations
from audit import REASONS, RELATIONS, score as score_spatial, timings
from panel import LANGS, check, encode, exact


ARMS = ("aliases", "scene")
METHODS = ("grammar", "bge", "selective", *ARMS, "attribute_first", "bge_first", "agreement",
           "hybrid", "hybrid_selective")
PRIMARY = "hybrid"
CONTROLS = ("reverse", "wire", "translate", "synonyms", "groups")
SNAPSHOTS = ("foreignRequest", "shortPanel", "duplicateRow", "unboundRows", "unpublishedRow", "staleBallot",
             "sameFamily")


def scoped(original):
    """Keep the original projection order and every eligible row, dropping only the two unrequested arms."""
    check("layout.json" in original.hashes and "predictions.json" in original.hashes and
          "receipt.json" in original.hashes, "Provide a pinned layout and the archived anonymous comparator")
    rows = [(key, task) for key, task in zip(original.mapping, original.tasks) if key[1] in ARMS]
    panel = replace(original, variants=ARMS, tasks=[t for _, t in rows], mapping=[k for k, _ in rows])
    allowed = {i for i, scope in enumerate(panel.scopes) if scope}
    check(set(panel.archived) == allowed and len(rows) == len(allowed) * len(ARMS) and
          set(panel.mapping) == {(i, a) for i in allowed for a in ARMS}, "Incomplete eligible scope")
    return panel


def translate(items):
    def shift(axis, options):
        return next(d for d in options if all(-32767 <= item[axis] + d <= 32767 for item in items))

    dx, dy = shift("x", (17, -17, 1, -1, 0)), shift("y", (-23, 23, -1, 1, 0))
    if dx or dy:
        return [dict(item, x=item["x"] + dx, y=item["y"] + dy) for item in items]
    return None


def trials(panel):
    """Workers receive public scoped data only, with no host route, archive outcome, world or source ID."""
    mapping, payload = [], []
    for (idx, arm), task in zip(panel.mapping, panel.tasks):
        source = task["items"]
        variants = {"base": source, "reverse": source[::-1], "wire": source}
        if task["valid"] and arm == "scene":
            shifted = translate(source)
            if shifted is not None:
                variants["translate"] = shifted
        if task["valid"] and any(len(group) > 1 for cell in source for group in cell["features"]):
            variants["synonyms"] = [dict(cell, features=[g[::-1] for g in cell["features"]]) for cell in source]
        if task["valid"] and any(len(cell["features"]) > 1 for cell in source):
            variants["groups"] = [dict(cell, features=cell["features"][::-1]) for cell in source]
        for control, items in variants.items():
            mapping.append((idx, arm, control))
            payload.append(dict(task, items=items, wire=control == "wire", timed=control == "base"))
    return mapping, payload


def quantitative(row, size):
    scores, floor, margin = row["scores"], row["floor"], row["margin"]
    check(type(scores) is list and type(floor) is type(margin) is int, "Malformed ballot")
    if not scores:
        check(floor == margin == 0, "Phantom thresholds")
        return -1
    check(len(scores) == size and all(type(n) is int and -10000 <= n <= 10000 for n in scores)
          and -10000 <= floor <= 10000 and 1 <= margin <= 20000, "Ballot shape or thresholds")
    check(floor == margin == 10000 and scores.count(10000) == 1 and scores.count(0) == size - 1,
          "Unexpected attribute calibration")
    first, second = sorted(range(size), key=lambda k: -scores[k])[:2]
    return first if scores[first] >= floor and scores[first] - scores[second] >= margin else -1


def validate(row, task, passes):
    exact(row, "slot reason relation clues matches immediate corrected resolved scores floor margin checks us")
    size = len(task["items"])
    check(type(row["slot"]) is int and row["slot"] == quantitative(row, size), "Decision disagrees with ballot")
    check(type(row["resolved"]) is int and row["slot"] == row["resolved"] and
          (row["slot"] >= 0) == bool(row["scores"]), "Resolution mismatch")
    check(type(row["matches"]) is int and 0 <= row["matches"] <= size and
          type(row["clues"]) is int and row["clues"] >= 0 and
          all(type(row[k]) is bool for k in ("immediate", "corrected")), "Diagnostic fields")
    check(row["reason"] in REASONS | {"no_evidence"} and row["relation"] in RELATIONS and
          (row["reason"] == "match") == (row["slot"] >= 0) == (row["matches"] == 1) and
          (row["reason"] == "ambiguous") == (row["matches"] > 1), "Inconsistent diagnostic code")
    check(task["valid"] or (row["reason"] == "invalid_layout" and row["slot"] < 0 and not row["scores"]),
          "Invalid publication issued a ballot")
    n = passes if task["timed"] else 0
    check(type(row["us"]) is list and len(row["us"]) == n and
          all(type(t) is int and t >= 0 for t in row["us"]), "Timing samples")
    expected = [True] * len(SNAPSHOTS) if task["timed"] else []
    check(encode(row["checks"]) == encode(expected), "A stale or incomplete observation was accepted")
    return {field: value for field, value in row.items() if field != "us"}


def fixed_policies(panel, evidence):
    """Every -1 preserves the host result. A conflicting positive pair never passes the primary policy."""
    picks = {name: [-1] * len(panel.turns) for name in METHODS if name != "grammar"}
    pairs = Counter()
    for idx, (bge, reviewed) in panel.archived.items():
        for arm in ARMS:
            picks[arm][idx] = evidence[idx, arm]["slot"]
        scene = picks["scene"][idx]
        conflict = scene >= 0 and bge >= 0 and scene != bge
        first = scene if scene >= 0 else bge
        second = bge if bge >= 0 else scene
        hybrid = -1 if conflict else first
        pairs["conflict" if conflict else "neither" if first < 0 else "agree" if scene == bge
              else "attribute_only" if bge < 0 else "bge_only"] += 1
        picks["bge"][idx] = bge
        picks["selective"][idx] = bge if bge >= 0 else reviewed
        picks["attribute_first"][idx] = first
        picks["bge_first"][idx] = second
        picks["agreement"][idx] = scene if scene == bge else -1
        picks["hybrid"][idx] = hybrid
        picks["hybrid_selective"][idx] = reviewed if first < 0 else hybrid
    for slots in picks.values():
        check(all(type(s) is int and -1 <= s < len(offer) for s, offer in zip(slots, panel.scopes)),
              "A prediction left its permitted scope")
    counts = {key: pairs[key] for key in ("conflict", "neither", "agree", "attribute_only", "bge_only")}
    counts.update(selectiveReviewRows=pairs["neither"] + pairs["attribute_only"],
                  hybridSelectiveReviewRows=pairs["neither"], avoidedReviews=pairs["attribute_only"])
    return picks, counts


def replay(panel, workers, passes):
    check(type(passes) is int and 2 <= passes <= 20, "Timing passes")
    mapping, payload = trials(panel)
    exact(workers, "dotnet godot")
    records, cost = {}, {}
    for engine in ("dotnet", "godot"):
        rows = workers[engine]
        check(type(rows) is list and len(rows) == len(mapping), "Worker coverage")
        times = {arm: [] for arm in ARMS}
        for key, task, row in zip(mapping, payload, rows):
            data = validate(row, task, passes)
            if engine == "dotnet":
                records[key] = data
            else:
                check(encode(records[key]) == encode(data), "Cross-engine difference")
            times[key[1]].extend(row["us"])
        cost[engine] = {arm: timings(times[arm]) for arm in ARMS}

    evidence, controls = {}, Counter()
    for (idx, arm, control), record in records.items():
        if control == "base":
            evidence[idx, arm] = record
            continue
        base = evidence[idx, arm]
        expected = base["slot"]
        if control == "reverse" and expected >= 0:
            expected = len(panel.scopes[idx]) - 1 - expected
        scores = base["scores"][::-1] if control == "reverse" else base["scores"]
        check(record["slot"] == expected and record["scores"] == scores and
              all(record[k] == base[k] for k in ("floor", "margin")), "Metamorphic decision mismatch on " + control)
        controls[control] += 1
    counts = {}
    for arm in ARMS:
        observations = [evidence[idx, arm] for idx in panel.archived]
        voted = [e for e in observations if e["slot"] >= 0]
        counts[arm] = dict(n=len(observations), votes=len(voted), abstained=len(observations) - len(voted),
                           reasons=dict(Counter(e["reason"] for e in observations)),
                           chosenRelations=dict(Counter(e["relation"] for e in voted)),
                           corrected=sum(e["corrected"] for e in voted), immediate=sum(e["immediate"] for e in voted))
    picks, pairs = fixed_policies(panel, evidence)
    snapshot_counts = {name: len(evidence) for name in SNAPSHOTS}
    snapshot_counts["staleBallot"] = sum(bool(e["scores"]) for e in evidence.values())
    snapshot_counts["sameFamily"] = snapshot_counts["staleBallot"]
    summary = dict(n=len(panel.turns), eligible=len(panel.archived), primary=PRIMARY, passes=passes,
                   time=cost, coverage=counts, pairs=pairs, snapshotChecks=snapshot_counts,
                   metamorphic={name: controls[name] for name in CONTROLS})
    return picks, summary, evidence


def score(panel, picks, evidence, key):
    """Keep spatial08's totals and add explicit eligible declines and all paired counterfactuals."""
    result = score_spatial(panel, picks, evidence, key)
    truth = [(case[3], case[4] or None) for case in key]
    base = [(r["grammar"]["route"], r["grammar"]["target"]) for r in panel.routes]
    outcomes = {"grammar": base}
    for name, slots in picks.items():
        outcomes[name] = [("preview", panel.scopes[i][s]) if s >= 0 else base[i] for i, s in enumerate(slots)]

    def extend(report, indices):
        eligible = [i for i in indices if panel.scopes[i]]
        for method in METHODS:
            row = report[method]
            proposed = sum(outcomes[method][i][0] == "preview" for i in eligible)
            row.update(eligible=len(eligible), proposed=proposed, declined=len(eligible) - proposed,
                       false_previews=row["wrong"])
            check(row["correct"] + row["mistarget"] + row["missed"] == row["wanted"] and
                  row["unwanted"] + row["mistarget"] == row["wrong"], "Inconsistent outcome totals")

    full = list(range(len(key)))
    extend(result["all"], full)
    extend(result["eligible"], list(panel.archived))
    for lang in LANGS:
        extend(result["language"][lang], [i for i in full if key[i][1] == lang])
    for n, group in enumerate(dict.fromkeys(case[5] for case in key)):
        extend(result["group"]["g" + str(n + 1)], [i for i in full if key[i][5] == group])

    for start, end in combinations(METHODS, 2):
        a, b = outcomes[start], outcomes[end]
        changed = [i for i in full if a[i] != b[i]]
        helped = sum(b[i] == truth[i] for i in changed)
        harmed = sum(a[i] == truth[i] for i in changed)
        bad = [(a[i][0] == "preview" and a[i] != truth[i],
                b[i][0] == "preview" and b[i] != truth[i]) for i in changed]
        entry = result["flips"].setdefault(start + "-to-" + end, {})
        entry.update(helped=helped, harmed=harmed, stillWrong=len(changed) - helped - harmed,
                     changed=len(changed), net=helped - harmed,
                     falseAdded=sum(not x and y for x, y in bad), falseRemoved=sum(x and not y for x, y in bad))
        before, after = result["all"][start], result["all"][end]
        check(entry["net"] == after["exact"] - before["exact"] and
              entry["falseAdded"] - entry["falseRemoved"] == after["wrong"] - before["wrong"],
              "Paired differences did not reconcile")
    return result
