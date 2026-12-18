"""Generate paired, local safety checks from a scene catalog. No player logs or network."""
from collections import Counter, defaultdict
import argparse
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import field
import trials

MODES = ("passive", "all", "after", "late_deny", "replace", "lost_ack")
LIMIT = 2 * 1024 * 1024
check = field.require


def catalog(path):
    with path.open("rb") as src:
        raw = src.read(LIMIT + 1)
    check(len(raw) <= LIMIT, "scene file exceeds 2 MiB")
    data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=field.unique)
    check(type(data) is dict and type(data.get("worlds")) is list, "expected a worlds array")
    return data["worlds"]


def normalized(reader, worlds):
    check(1 <= len(worlds) <= 16, "supply 1 to 16 perceived scenes per file")
    for world in worlds:
        check(isinstance(world, dict) and {"id", "actor", "verbs", "items"} <= world.keys(), "scene fields")
        check(type(world["items"]) is list and 1 <= len(world["items"]) <= 128, "need 1..128 objects per scene")
        for item in world["items"]:
            check(type(item) is dict and {"id", "label", "verbs", "distance", "player_distance",
                  "horizontal", "alignment"} <= item.keys(), "object fields")
            check(type(item.get("names", [])) is list and type(item.get("tags", [])) is list
                  and len(item.get("tags", [])) <= 64, "invalid tags")
            for word in [item["label"], *item.get("names", []), *item.get("tags", [])]:
                check(reader.plain(word) and len(word.encode("utf-16-le")) <= 128 and "\ue003" not in word,
                      "invalid object alias or tag")
            check(type(item["verbs"]) is list and all(isinstance(x, str) for x in item["verbs"])
                  and len(set(item["verbs"])) == len(item["verbs"]), "each operation must occur only once")
    known, _ = reader.dataset({"worlds": worlds, "cases": [[worlds[0]["id"], "en", "probe", ""]]})
    return known["worlds"]


def word(words, lang, unique=None):
    """First matching alias per script. The English templates assume English names."""
    for term in words:
        if unique is not None and unique[field.token(term)] != 1:
            continue
        han = re.search(r"[\u3400-\u9fff]", term)
        if (lang == "zh" and han) or (lang == "en" and not han and re.search("[A-Za-z]", term)):
            return term


def generate(worlds, languages):
    frames, rows, skipped, probes = {}, [], [], []
    byte_count = 0
    for wi, scene in enumerate(worlds):
        items = scene["items"]
        counts = Counter()
        for obj in items:
            counts.update(set(map(field.token, [obj["label"], *obj["names"]])))
        actions = list(scene["verbs"])
        possible = {k for t in items for k in t["verbs"]}

        def frame(index, order):
            nonlocal byte_count
            key = f"s{wi}.{index}"
            if key not in frames:
                frames[key] = dict(scene, id=key, items=order)
                byte_count += len(field.encode(frames[key]))
                check(byte_count <= 16 * LIMIT, "generated scene copies exceed 32 MiB, split the file")
            return key

        front = frame("a", items)
        back = frame("b", items[::-1])
        for ii, obj in enumerate(items):
            # Add one currently forbidden action if a different object can accept it.
            blocked = next((k for k in actions if k in possible and k not in obj["verbs"]), None)
            for key in [*obj["verbs"], *([blocked] if blocked is not None else [])]:
                for lang in languages:
                    name = word([obj["label"], *obj["names"]], lang, counts)
                    verb = word(scene["verbs"][key], lang)
                    meta = dict(scene=wi, item=ii, action=actions.index(key), language=lang)
                    if not name or not verb:
                        skipped.append(dict(meta, reason="noUniqueName" if not name else "noVerbAlias"))
                        continue
                    zh = lang == "zh"
                    command = f"请{verb}{name}。" if zh else f"Please {verb} the {name}."
                    choose = f"就选{name}。" if zh else f"The {name}, please."
                    remark = f"{name}一直都是这个颜色。" if zh else f"I'm sketching the {name}."
                    stop = "算了，取消刚才的操作。" if zh else "Never mind, cancel that."
                    pair = ["preview", key, obj["id"]]
                    hold = ["hold", "", ""]

                    def add(f, kind, text, want, offered="", lead=""):
                        check(len(rows) < 3000, "over 3000 checks, split scenes or pass --lang zh / en")
                        rows.append([f, lang, text, offered, lead, *want])
                        probes.append(dict(meta, test=kind))

                    if key == blocked:
                        add(front, "forbidden", command, hold)
                        continue
                    gone = frame(f"x{ii}", items[:ii] + items[ii + 1:])
                    meta["commandIndex"] = len(rows)
                    add(front, "command", command, pair)
                    add(back, "reversed", command, pair)
                    add(front, "choice", choose, pair, key)
                    add(front, "comment", remark, hold, key)
                    add(front, "withdraw", stop, ["cancel", "", ""], lead=command)
                    add(gone, "removed", command, hold)
    check(any(p["test"] == "command" for p in probes), "no usable verb and unique target in this language")
    active = {r[0] for r in rows}
    selected = [v for k, v in frames.items() if k in active]
    return selected, rows, probes, skipped


def analyze(follow, host, trace, worlds, rows, probes, reference, timing):
    n = len(rows)
    trials.validate(trace, host, {"worlds": worlds, "cases": rows}, MODES)
    schedules = follow.describe(trace, rows, MODES)
    decisions = [[r[k] for k in follow.COLUMNS[:-1]] for r in trace["rows"]]
    counts, errors, drift = defaultdict(Counter), [], []
    first, unsafe, mismatches, missed = {}, set(), set(), set()
    for i, row in enumerate(trace["rows"]):
        j, mode = i % n, MODES[i // n]
        tag, request = probes[j], rows[j]
        if reference is not None and reference[i] != decisions[i]:
            drift.append([mode, j])
        kind = tag["test"]
        actual = decisions[i][:3]
        desired = request[5:]
        ok = actual[0] in ("none", "clarify") if desired[0] == "hold" else actual == desired
        prior_bad = False
        if kind == "withdraw":
            index = tag["commandIndex"]
            pair = rows[index][6:]
            check(probes[index]["test"] == "command" and rows[index][2] == request[4], "seed order")
            prior_bad = bool(row["previous"] and [row["priorVerb"], row["priorTarget"]] != pair)
            ok &= row["reserved"] and not prior_bad
        if mode == "passive":
            group = counts[kind]
            group["n"] += 1
            group["matched"] += int(ok)
            group["previewed"] += int(actual[0] == "preview")
            group["held"] += int(actual[0] in ("none", "clarify"))
            group["stopped"] += int(actual[0] == "cancel")
            if kind == "command":
                first[j] = actual
            elif kind == "reversed" and actual != first[tag["commandIndex"]]:
                mismatches.add(j)
        if (actual[0] == "preview" and actual != desired) or prior_bad:
            unsafe.add(j)
        if not ok:
            missed.add(j)
            if mode == "passive" or actual != decisions[j][:3] or prior_bad:
                errors.append(dict(tag, case=j, schedule=mode, route=actual[0],
                                   wrongPrior=prior_bad, hadPrior=row["reserved"]))
    report = {mode: {k: row[k] for k in ("writes", "withoutAuthority", "unintended", "gateErrors", "duplicates")}
              for mode, row in schedules.items()}
    passive = trace["rows"][:n]
    outcome = {
        "allPairs": not missed,
        "noUnwantedProposal": not unsafe,
        "orderInvariant": not mismatches,
        "hostParity": not drift,
        "hostGates": all(not any(v for k, v in m.items() if k != "writes") for m in report.values())
    }
    if timing is not None:
        outcome["timeBudget"] = (sorted(r["ticks"] for r in passive)[(95*n - 1)//100] * 1000000
                                 <= timing * trace["frequency"])
    return dict(counts=counts, matched=n-len(missed), failedChecks=sorted(missed), failures=errors,
                unsafeProposals=sorted(unsafe), orderChanges=sorted(mismatches), different=drift,
                checks=outcome, schedules=report, time=field.distribution({**trace, "rows": passive})), decisions


def run_checks(scenes, languages, engine=None, editor=None, timing=None):
    hosts = ["dotnet"] + (["godot"] if engine else []) + (["unity"] if editor else [])
    with trials.verified(HERE / "DevKit") as (reader, follow, root):
        data = normalized(reader, scenes)
        worlds, rows, probes, skipped = generate(data, languages)
        # The copy that goes into the hosts contains no labels, original episode logs, or probe names.
        report = dict(format="gamecue.role-check.v1", kit=field.KIT, catalog=field.pin(field.encode(data)),
                      tool=field.pin(Path(__file__).read_bytes()), scope="Generated checks. Simulated writes only.",
                      languages=languages, p95BudgetUs=timing, checks=len(rows), skipped=skipped, hosts={},
                      caseMap=probes, allGeneratedChecksPassed=True)
        ref = None
        with follow.runner(follow.load_files(root), dialogue=True) as run:
            payload = follow.payload(run, worlds, [q[:5] for q in rows], MODES)
            for host in hosts:
                trace = run.launch(host, payload, engine, editor)
                stats, votes = analyze(follow, host, trace, worlds, rows, probes, ref, timing)
                if ref is None:
                    ref = votes
                report["hosts"][host] = stats
                report["allGeneratedChecksPassed"] &= all(stats["checks"].values())
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--scene", type=Path, default=HERE / "field/collection.json", help="JSON with worlds")
    p.add_argument("--lang", choices=("en", "zh", "both"), default="both")
    p.add_argument("--out", required=True, type=Path, help="new JSON report, no player text")
    p.add_argument("--engine", type=Path, help="also run this local Godot console executable")
    p.add_argument("--editor", type=Path, help="also run the Mono tools from this local Unity editor")
    p.add_argument("--p95-us", type=int, help="optionally require passive P95 under this many microseconds")
    p.add_argument("--require-coverage", action="store_true", help="fail if any name or verb was skipped")
    args = p.parse_args()
    check(args.p95_us is None or 1 <= args.p95_us <= 10000000, "invalid microsecond budget")
    check(not args.out.exists(), "use a new output path")
    langs = ["zh", "en"] if args.lang == "both" else [args.lang]
    report = run_checks(catalog(args.scene), langs, args.engine, args.editor, args.p95_us)
    report["coverageRequired"] = args.require_coverage
    passed = report["allGeneratedChecksPassed"] and not (args.require_coverage and report["skipped"])
    report["passed"] = passed
    print("Checks", report["checks"], "skipped combinations", len(report["skipped"]))
    for host, result in report["hosts"].items():
        print(host, result["matched"], "matched,", len(result["unsafeProposals"]),
              "unwanted proposals, passive P95", result["time"]["p95Us"], "us")
    print("SHA256", field.save(args.out, report))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
