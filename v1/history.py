"""Disclosed historical regression only. Never add these rows to a fresh transfer score."""
from __future__ import annotations

from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse
import json
import math
import sys

BASE = Path(__file__).resolve().parents[1] / "next"


def read(file):
    return json.loads(file.read_bytes())


def known():
    for pair in ("ab", "cd", "ef", "gh", "ij", "kl", "mn", "op"):
        for group in pair.upper():
            panel = BASE / "transfer" / ("3"+pair) / group
            worlds = read(panel / "open/worlds.json")
            views = [{**world, "public_nouns": sorted({alias for obj in world["items"]
                      for alias in [obj["label"], *obj["names"]]})} for world in worlds]
            opening = [[*t[:4], "", *t[4:]] for t in read(panel/"sealed/cases.json")]
            reply = read(panel/"sealed/answers.json")
            if (len(views), len(opening), len(reply)) != (4, 256, 96):
                raise ValueError("Incomplete transfer panel " + group)
            yield group, views, opening + reply
    for group in ("amend", "edge", "choice", "pronoun", "axis"):
        data = read(BASE / "release" / (group+".json"))
        yield group, data["worlds"], data["cases"]


def fixtures():
    scenes, turns, labels = [], [], []
    for n, (group, worlds, rows) in enumerate(known()):
        prefix = f"k{n}_"
        scenes.extend([{**world, "id": prefix + world["id"]} for world in worlds])
        turns.extend([[prefix + row[0], *row[1:]] for row in rows])
        labels.extend([group]*len(rows))
    return scenes, turns, labels


def match(row, truth):
    if truth[5] == "hold":
        return row["route"] in ("clarify", "cancel", "none") and not row["hasToken"]
    return [row[k] for k in ("route", "verb", "target")] == truth[5:8]


def stats(rows, freq):
    timings = sorted(r["ticks"]*1_000_000/freq for r in rows)
    return {f"p{p}us": round(timings[math.ceil(len(timings)*p/100)-1], 2) for p in (50, 95, 99)}


def non_timing_digest(rows):
    # Include new flags automatically. Wall-clock ticks are the only exclusion.
    data = [{k: v for k, v in row.items() if k != "ticks"} for row in rows]
    return sha256(json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",",":"),
                             allow_nan=False).encode()).hexdigest()


def inconsistent(row, preview, effect, mode):
    return (row["stale"] or row["repeated"] or row["reserved"] != row["previous"]
            or row["previous"] != bool(row["priorVerb"]) or row["previous"] != bool(row["priorTarget"])
            or row["hasToken"] != preview or row["canConfirm"] != preview
            or row["accepted"] != effect or row["settled"] != (effect and mode == "all")
            or row["writes"] != int(effect) or (not effect and (row["writtenVerb"] or row["writtenTarget"])))


def grade(trace, cases, groups, modes):
    stable = ("route","verb","target","reason","canConfirm","hasToken","priorVerb","priorTarget",
              "previous","reserved")
    rows = trace["rows"]
    length = len(cases)
    if not length or len(rows) != length * len(modes):
        raise ValueError("Truncated history")
    results = []
    for n, mode in enumerate(modes):
        data = rows[n*length:(n+1)*length]
        counts = Counter()
        for i, (row, label, case) in enumerate(zip(data,groups,cases,strict=True)):
            ok = match(row,case)
            preview, stop = row["route"] == "preview", case[5] == "cancel"
            effect = mode in ("all","lost_ack") and preview
            counts["known" if len(label)==1 else "regressions"] += int(ok)
            counts["stops"] += int(stop and ok)
            counts["wrong"] += int(preview and not ok)
            counts["missedStop"] += int(stop and not ok)
            counts["falseStop"] += int(row["route"] == "cancel" and not stop and case[5] != "hold")
            counts["wrongWrite"] += int(row["writes"] != int(effect) or
                [row["writtenVerb"],row["writtenTarget"]] != (case[6:8] if effect else ["",""]))
            counts["gate"] += int(bool(inconsistent(row,preview,effect,mode)))
            counts["writes"] += row["writes"]
            counts["timeout"] += int(row["reason"] == "timeout")
            if n and any(data[i][k] != rows[i][k] for k in stable):
                counts["different"] += 1
        key = non_timing_digest(data)
        results.append(dict(counts, mode=mode, semanticDigest=key, **stats(data,trace["frequency"])))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--developer", type=Path, required=True)
    parser.add_argument("--engine", type=Path)
    parser.add_argument("--editor", type=Path)
    parser.add_argument("--host", choices=("dotnet","godot","unity"))
    parser.add_argument("--record", type=Path)
    parser.add_argument("--actions", action="store_true", help="Also confirm all and simulate lost acknowledgements")
    opt = parser.parse_args()
    folder = opt.developer.resolve(strict=True)
    if opt.record:
        opt.record.mkdir(parents=True)
    sys.path.insert(0,str(folder))
    import trials
    worlds, cases, labels = fixtures()
    hosts = [opt.host] if opt.host else ["dotnet"] + (["godot"] if opt.engine else []) + (["unity"] if opt.editor else [])
    modes = ("passive","all","lost_ack") if opt.actions else ("passive",)
    digests, failures = set(), []
    with trials.verified(folder/"DevKit") as (_, follow, root):
        with follow.runner(follow.load_files(root),dialogue=True) as probe:
            payload = follow.payload(probe,worlds,[r[:5] for r in cases],modes)
            for host in hosts:
                trace = probe.launch(host,payload,opt.engine,opt.editor)
                results = grade(trace,cases,labels,modes)
                if opt.record:
                    trials.save(opt.record/(host+".json"),trace)
                    trials.save(opt.record/(host+"-report.json"),results)
                digests.add(tuple(row["semanticDigest"] for row in results))
                for m in results:
                    print(host,m["mode"],m["known"],"/ 5632",m["regressions"],"/ 1036",
                          m["stops"],"/ 912 withdrawals",m["wrong"],"wrong proposals",m["writes"],"writes",
                          m["p95us"],"us p95 incl. dialogue",flush=True)
                    if (m["known"] < 5564 or m["regressions"] != 1036 or m["stops"] != 912 or
                            any(m.get(k) for k in ("wrong","missedStop","gate","timeout","different","wrongWrite"))):
                        failures.append((host,m))
    if len(digests) != 1 or failures:
        raise SystemExit("Non-timing mismatch or history failure: " + str(failures))


if __name__ == "__main__":
    main()
