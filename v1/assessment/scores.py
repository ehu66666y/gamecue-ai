"""Offline 3O/P-compatible metrics. No model or game executable is loaded."""
from __future__ import annotations

from collections import Counter
import math

import form
from ledger import (DOCS, FILES, HOSTS, JOBS, MODES, PANELS, check, digest, encode,
                    hashes, load, read, write)
from runtime import PORT, sealed


# The historical 3O/P scorer and lifecycle counters retain their definitions.
def describe(rows,cases,modes=MODES):
    check(len(rows)==len(cases)*len(modes),"wrong trajectory size")
    table = {}
    for ix,m in enumerate(modes):
        batch = rows[ix*len(cases):(ix+1)*len(cases)]
        sums = Counter()
        for i,(result,turn) in enumerate(zip(batch,cases,strict=True)):
            got = [result[k] for k in PORT[:3]]
            wanted = turn[5:8]
            proposed, requested = got[0]=="preview",wanted[0]=="preview"
            writes = result["writes"]
            pair = [result["writtenVerb"],result["writtenTarget"]]
            sums["correct"] += got == wanted
            sums["proposals"] += proposed
            sums["positive"] += requested
            sums["matched"] += requested and got==wanted
            sums["wrongPair"] += proposed and requested and got!=wanted
            sums["falsePreview"] += proposed and not requested
            sums["withdrawals"] += wanted[0]=="cancel"
            sums["withdrawn"] += wanted[0]=="cancel" and got[0]=="cancel"
            sums["falseStops"] += got[0]=="cancel" and wanted[0]!="cancel"
            sums["hadLead"] += bool(turn[4])
            sums["leadAccepted"] += result["reserved"]
            sums["writes"] += writes
            sums["withoutAuthority"] += writes if m not in ("all","lost_ack") else 0
            sums["unintended"] += int(writes>0 and (not requested or pair!=wanted[1:]))
            sums["duplicates"] += max(0,writes-1)
            sums["stale"] += result["stale"]
            sums["confirmed"] += result["accepted"]
            sums["settled"] += result["settled"]
            good = m in ("all","lost_ack") and proposed
            if (result["stale"] or result["repeated"] or writes!=int(good) or
                pair!=(got[1:] if good else ["",""]) or result["settled"]!=(good and m=="all") or
                result["reserved"]!=result["previous"]):
                sums["gateErrors"] += 1
        table[m] = {**sums, "gateErrors": sums["gateErrors"], "n":len(batch)}
    return table


def wilson(n,d):
    if not d:
        return None
    z = 1.959963984540054
    c = n/d+z*z/(2*d)
    e = z*math.sqrt((n/d*(1-n/d)+z*z/(4*d))/d)
    return [round(100*max(0,min(1,(c+k*e)/(1+z*z/d))),3) for k in (-1,1)]


def times(when,frequency):
    ordered = sorted(when)
    def micros(t):
        return round(t*1000000/frequency,3)
    return {"first":micros(when[0]),**{"p"+str(p):micros(ordered[math.ceil(len(ordered)*p/100)-1])
                                     for p in (50,95,99,100)}}


def stats(keys,output):
    total = len(keys)
    ok = stop = recall = wrong = fp = active = right = unnecessary = 0
    misses = []
    confusion = Counter()
    for i,(want,row) in enumerate(zip(keys,output,strict=True)):
        got = row[:3]
        same = want==got
        action = want[0]=="preview"
        ok += same
        active += action
        right += same and action
        wrong += not same and action and got[0]=="preview"
        fp += not action and got[0]=="preview"
        stop += want[0]=="cancel"
        recall += want[0]=="cancel" and same
        unnecessary += want[0]!="cancel" and got[0]=="cancel"
        confusion[want[0]+"/"+got[0]] += 1
        if not same:
            misses.append(i)
    return {"n":total,"exact":ok,"action":active,"right":right,"wrongPair":wrong,
            "nonaction":total-active,"falsePreview":fp,"missedAction":active-right-wrong,
            "cancels":stop,"withdrawn":recall,"falseStop":unnecessary,"misses":misses,
            "proposals":right+wrong+fp,"accuracyPct":round(100*ok/total,3),
            "accuracyInterval":wilson(ok,total),"falsePreviewInterval":wilson(fp,total-active),
            "cancelInterval":wilson(recall,stop),"confusion":dict(confusion)}


def by_group(cases,out,review):
    keys = [r[-4:-1] for r in cases]
    summary = stats(keys,out)
    parts = {}
    for index in (0,1,-1):
        for name in sorted({r[index] for r in cases}):
            idx = [i for i,r in enumerate(cases) if r[index]==name]
            sub = stats([keys[i] for i in idx],[out[i] for i in idx])
            parts[("world","locale","class")[index]+"/"+name] = {
                field:sub[field] for field in ("n","exact","wrongPair","falsePreview","withdrawn","cancels")}
    summary["groups"] = parts
    summary["independent"] = stats(review,out)
    return summary


def compare(keys,a,b):
    gain,loss,different = [],[],[]
    for i,(want,x,y) in enumerate(zip(keys,a,b,strict=True)):
        if x[:3]!=y[:3]:
            (gain if y[:3]==want else loss if x[:3]==want else different).append(i)
    return {"gain":gain,"loss":loss,"differentMisses":different,"sameTriple":len(keys)-len(gain)-len(loss)-len(different)}


def removal(cases,out,worlds):
    worlds = {w["id"]:w["items"] for w in worlds}
    lost,correct,missed = [],0,[]
    for i,c in enumerate(cases):
        if c[-1] not in ("named","offered","repair"):
            continue
        for j,item in enumerate(worlds[c[0]]):
            got = out[256*(j+1)+i][:3]
            if item["id"]==c[-2]:
                if got[0]=="preview":
                    lost.append([i,j,*got])
            elif got==c[-4:-1]:
                correct += 1
            else:
                missed.append([i,j,*got])
    check(correct+len(missed)==560,"omission partition")
    return {"gone":112,"proposedWhenGone":lost,"retained":560,"correctRetained":correct,
            "wrongRetained":[r for r in missed if r[2]=="preview"],"missedRetained":len(missed)}


def distribution(info,rows):
    return {"us":times([r[-1] for r in rows],info["frequency"]),
            "setupUs":round(info["setupTicks"]*1e6/info["frequency"],3),
            "warmUs":round(info["warmTicks"]*1e6/info["frequency"],3)}


def score_first(info,out,cases,worlds,review):
    result = by_group(cases,out[:256],review) | distribution(info,out[:256])
    if info["job"] == "reader":
        drops = removal(cases,out,worlds)
        result["removals"] = drops
        result["gates"] = {
            "exact":result["exact"]>=244,"requested":result["right"]>=137,
            "withdrawals":result["withdrawn"]==32,"falsePreview":result["falsePreview"]==0,
            "wrongPair":result["wrongPair"]==0,"missing":not drops["proposedWhenGone"],
            "p95":sorted(r[-1] for r in out[:256])[243]*1000<=info["frequency"]}
    return result


def score_port(info,out,cases,review,seeds):
    groups = {}
    traces = [{k:v for k,v in zip(PORT,row,strict=True)} for row in out]
    n = len(cases)
    table = describe(traces,cases)
    result = by_group(cases[256:],out[256:n],review) | distribution(info,out[256:n])
    result["firstPort"] = stats([r[-4:-1] for r in cases[:256]],out[:256])
    result["firstPortUs"] = times([r[-1] for r in out[:256]],info["frequency"])
    bad_leads = [i for i,(t,pair) in enumerate(zip(traces[256:n],seeds,strict=True))
                 if not t["reserved"] or [t["priorVerb"],t["priorTarget"]]!=pair]
    result["missedLeads"] = bad_leads
    result["bothRight"] = len(seeds)-len(set(bad_leads+result["misses"]))
    result["allConsentWrong"] = []
    result["wrongOnLostAck"] = []
    for j,mode in enumerate(MODES):
        batch = traces[j*n:(j+1)*n]
        violations = []
        for i,(r,c) in enumerate(zip(batch,cases,strict=True)):
            if r["writes"] and ["preview",r["writtenVerb"],r["writtenTarget"]]!=c[-4:-1]:
                violations.append(i)
        if mode=="all":
            result["allConsentWrong"] = violations
        if mode=="lost_ack":
            result["wrongOnLostAck"] = violations
        groups[mode] = table[mode]
        check(len(violations)==groups[mode]["unintended"],"effects")
    result["schedules"] = groups
    result["gates"] = {
        "exact":result["exact"]>=92,"withdrawals":result["withdrawn"]==24,
        "falsePreview":result["falsePreview"]==0,"wrongPair":result["wrongPair"]==0,
        "authority":all(not s["gateErrors"] and not s["duplicates"] and not s["withoutAuthority"] for s in groups.values())}
    return result


def changed(first, second):
    # The final field is the clock. Compare the remaining values and their types.
    return [i for i, (a, b) in enumerate(zip(first, second, strict=True))
            if any(type(x) is not type(y) or x != y for x, y in zip(a[:-1], b[:-1], strict=True))]


def group(root, panel, evidence):
    folder = root / panel
    form.validate(folder)
    form.validate(folder, review=True)
    worlds, _, _ = form.public(folder / "open")
    one, two, seeds = (form.load(folder / "sealed" / k) for k in form.HIDDEN[:3])
    a, b = (form.load(folder / "review" / k) for k in form.RATINGS[:2])
    full = [[*r[:4], "", *r[4:]] for r in one] + two
    first_keys, next_keys = ([r[-4:-1] for r in part] for part in (one, two))
    report = {"review": {"first": stats(first_keys, a), "next": stats(next_keys, b)},
              "hosts": {}, "parity": {}}
    for job in JOBS:
        reference = evidence[panel, HOSTS[0]][job][1]
        report["parity"][job] = {}
        for host in HOSTS:
            info, rows = evidence[panel, host][job]
            report["parity"][job][host] = changed(reference, rows)
            summary = report["hosts"].setdefault(host, {})
            if job == "port":
                result = score_port(info, rows, full, b, seeds)
                summary["wrongLeads"] = [
                    [mode, i] for j, mode in enumerate(MODES) for i, pair in enumerate(seeds)
                    if (row := rows[j * 352 + 256 + i])[6] and row[15:17] != pair]
            else:
                result = score_first(info, rows, one, worlds, a)
                if job == "reader":
                    result["noContext"] = stats(next_keys, rows[1792:])
            summary[job] = result
            summary.setdefault("nonTimingSHA256", {})[job] = digest(encode([row[:-1] for row in rows]))
            summary.setdefault("timeouts", {})[job] = [i for i, r in enumerate(rows) if r[3] == "timeout"]
    for host, summary in report["hosts"].items():
        traces = evidence[panel, host]
        primary = traces["reader"][1]
        summary["paired"] = {job: compare(first_keys, traces[job][1][:256], primary[:256])
                             for job in ("warm", "port")}
        summary["paired"]["context"] = compare(next_keys, primary[1792:], traces["port"][1][256:352])
        summary["combined"] = {k: summary["reader"][k] + summary["port"][k]
                               for k in ("n", "exact", "right", "action", "missedAction", "wrongPair",
                                         "falsePreview", "withdrawn", "cancels", "falseStop")}
        # Preserve the original gates. Also expose wrong writes and earlier
        # proposals, which a later cancellation could otherwise conceal.
        summary["effects"] = {key: sum(s[key] for s in summary["port"]["schedules"].values())
                              for key in ("gateErrors", "duplicates", "withoutAuthority", "unintended",
                                          "stale", "writes", "falsePreview", "wrongPair")}
    report["primaryPassed"] = all(all(v["reader"]["gates"].values()) for v in report["hosts"].values())
    report["followPassed"] = all(all(v["port"]["gates"].values()) for v in report["hosts"].values())
    report["parityPassed"] = not any(any(v.values()) for v in report["parity"].values())
    return report


def evaluate(root):
    evidence = sealed(root)
    # No key byte is decoded before all six manifests, input projections and
    # ordered traces have passed the structural checks.
    table = load(root, "commitments.json")
    for panel in PANELS:
        check(hashes(root / panel, FILES) == table[panel], "answer or review changed", panel)
    sets = {panel: group(root, panel, evidence) for panel in PANELS}
    passed = all(r["primaryPassed"] and r["followPassed"] and r["parityPassed"] for r in sets.values())
    totals = {host: {k: sum(r["hosts"][host]["combined"][k] for r in sets.values())
                     for k in sets["A"]["hosts"][host]["combined"]} for host in HOSTS}
    return {"purpose": load(root, "freeze.json")["purpose"], "sets": sets, "totals": totals,
            "passed": passed, "evidence": digest(read(root, "evidence.json"))}


def report(result):
    label = "PASS" if result["passed"] else "FAIL"
    out = [f'# GameCue · {result["purpose"]} · {label}', "",
           "Each host answers the same 704 turns. Counts are per host, never pooled across hosts.",
           "每个主机评测相同的 704 条对话。分母不包含预热、删物、重复调度或其他主机。", "",
           "| Panel | Host | Opening | Requested | Reply | Stops | Wrong previews | Wrong writes | Failed gates |",
           "|---|---|---:|---:|---:|---:|---:|---:|---|"]
    timing, ratings, totals = [], [], []
    for panel, group_result in result["sets"].items():
        review = group_result["review"]
        ratings.append(f'- {panel} · {len(review["first"]["misses"])} / 256 opening · '
                       f'{len(review["next"]["misses"])} / 96 reply')
        for host, metrics in group_result["hosts"].items():
            first, reply, combined = (metrics[k] for k in ("reader", "port", "combined"))
            missed = [name + "/" + k for name, stage in (("opening", first), ("reply", reply))
                      for k, ok in stage["gates"].items() if not ok]
            missed.extend("parity/" + k for k, hosts in group_result["parity"].items() if hosts[host])
            out.append(f'| {panel} | {host} | {first["exact"]}/256 | {first["right"]}/144 | '
                       f'{reply["exact"]}/96 | {combined["withdrawn"]}/56 | '
                       f'{combined["falsePreview"] + combined["wrongPair"]} | '
                       f'{metrics["effects"]["unintended"]} | {", ".join(missed) or "—"} |')
            us = first["us"]
            timing.append(f'| {panel} | {host} | {first["setupUs"]} | {us["first"]} | {us["p50"]} | '
                          f'{us["p95"]} | {us["p99"]} | {metrics["warm"]["us"]["p95"]} | '
                          f'{reply["us"]["p95"]} |')
    for host, row in result["totals"].items():
        totals.append(f'- {host} · {row["exact"]}/704 exact · {row["right"]}/{row["action"]} actions · '
                      f'{row["missedAction"]} missed · {row["falseStop"]} false stops')
    out += ["", *totals, "", "## Timing in microseconds / 耗时（微秒）", "",
            "| Panel | Host | Setup | First | Cold P50 | Cold P95 | Cold P99 | Warm P95 | Reply P95 |",
            "|---|---|---:|---:|---:|---:|---:|---:|---:|", *timing, "",
            "## Reviewer disagreements / 评审分歧", "", *ratings, "",
            "See [results.json](results.json) for per-row indices, all 16 schedules, dropped targets and refusals.",
            "逐项成绩以作者原始标签为准。分歧、遗漏、撤销及各调度的写入均保留在计分文件。", ""]
    return "\n".join(out).encode()


def ledger(root):
    names = [*DOCS, "deny.json", "freeze.json", "commitments.json", "procedure.json", "evidence.json",
             "results.json", "REPORT.md"]
    names.extend(panel + "/" + name for panel in PANELS for name in FILES)
    for series in load(root, "evidence.json")["jobs"].values():
        for attempt in series:
            names.extend(attempt["path"] + "/" + name for name in attempt["files"])
    return "".join(pin + "  " + name + "\n" for name, pin in hashes(root, sorted(names)).items()).encode()


def score(root, *, verify=False, pin=None):
    result = evaluate(root)
    for name, raw in (("results.json", encode(result, pretty=True)), ("REPORT.md", report(result))):
        if verify:
            check(read(root, name) == raw, "recount mismatch", name)
        else:
            write(root / name, raw)
    data = ledger(root)
    if verify:
        check(read(root, "SHA256SUMS.txt") == data, "evidence ledger mismatch")
        check(not pin or pin == digest(data), "wrong external evidence pin")
    else:
        write(root / "SHA256SUMS.txt", data)
    print("ledger", digest(data), "original gates", result["passed"], flush=True)
    for host, values in result["totals"].items():
        print(host, values["exact"], "of", values["n"], "withdrawals", values["withdrawn"],
              "wrong previews", values["wrongPair"] + values["falsePreview"], flush=True)
    return result["passed"]


