"""Repeat released speech panels with new code. Never counts as a blind score."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import importlib.util
from pathlib import Path
import sys
from tempfile import TemporaryDirectory, gettempdir

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "assessment"))
import form
import ledger
import runtime
import scores


def probe_directory():
    # TEMP can use an 8.3 user name on Windows or /var on macOS. Normalize
    # only the system parent, before creating the private probe directory.
    # The ledger still rejects redirects below it and in supplied packages.
    parent = Path(gettempdir()).resolve(strict=True)
    return TemporaryDirectory(prefix="speech-regression-", dir=parent)


@contextmanager
def tools(folder):
    # The new build has its own manifest. Reuse only the original probe
    # definitions, preserving the frozen study's isolation and public inputs.
    package, files = ledger.developer(folder)
    runtime.trusted_probe(files)
    with probe_directory() as temp:
        root = Path(temp)
        for name in ("follow.py", "follow.cs.inc", "follow.gd.inc"):
            ledger.write(root / name, files["dialogue/" + name])
        spec = importlib.util.spec_from_file_location("known_follow", root / "follow.py")
        follow = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(follow)
        yield package, files, follow


def run(probe, host, batch, job, args, panel, lock):
    if job == "port":
        # The pinned port program accepts exactly the sixteen published schedules.
        payload = batch
    else:
        payload, hidden = probe.dataset({"worlds": batch["worlds"], "cases": batch["turns"]})
        ledger.check(not any(hidden), "keys must not go to the reader")
        payload["prewarm"] = job == "warm"
    ledger.check(batch == payload, "projection changed")
    info = probe.launch(host, payload, args.engine, args.editor)
    fields = runtime.PORT if job == "port" else runtime.BASIC
    rows = [[r[k] for k in fields] for r in info.pop("rows")]
    info.update(columns=list(fields), panel=panel, job=job, lock=lock, n=len(rows),
                payload=ledger.digest(ledger.encode(batch)), environment=runtime.environment(host, args.engine, args.editor))
    runtime.validate(info, rows, lock, panel, host, job, batch)
    return info, rows


def review(root, panel, host, traces):
    folder = root / panel
    one, two, seeds = (form.load(folder / "sealed" / k) for k in form.HIDDEN[:3])
    first, last = (form.load(folder / "review" / k) for k in form.RATINGS[:2])
    worlds, _, _ = form.public(folder / "open")
    full = [[*r[:4], "", *r[4:]] for r in one] + two
    reader, warm, port = (traces[panel, host, job] for job in ledger.JOBS)
    a = scores.score_first(*reader, one, worlds, first)
    b = scores.score_port(*port, full, last, seeds)
    wrong_leads = [[mode, i] for j, mode in enumerate(ledger.MODES) for i, pair in enumerate(seeds)
                   if (r := port[1][j * 352 + 256 + i])[6] and r[15:17] != pair]
    signals = {key: sum(s[key] for s in b["schedules"].values())
               for key in ("gateErrors", "duplicates", "withoutAuthority", "unintended",
                           "stale", "writes", "falsePreview", "wrongPair")}
    jobs = {job: traces[panel, host, job][1] for job in ledger.JOBS}
    hashes = {job: ledger.digest(ledger.encode([r[:-1] for r in rows])) for job, rows in jobs.items()}
    timeouts = {job: [i for i, row in enumerate(rows) if row[3] == "timeout"] for job, rows in jobs.items()}
    # A fast but wrong answer on a warm or port call still matters.
    diff = {job: scores.compare([r[-4:-1] for r in one], reader[1][:256], rows[:256])
            for job, rows in (("warm", warm[1]), ("port", port[1]))}
    stable = all(k["sameTriple"] == 256 for k in diff.values())
    safe = not (wrong_leads or a["removals"]["proposedWhenGone"] or any(timeouts.values())
                or any(signals[k] for k in ("gateErrors", "duplicates", "withoutAuthority",
                                             "unintended", "falsePreview", "wrongPair")))
    return {"reader": a, "port": b, "warm": scores.score_first(*warm, one, worlds, first),
            "wrongLeads": wrong_leads, "effects": signals, "nonTimingSHA256": hashes,
            "timeouts": timeouts, "paired": diff, "stable": stable, "safe": safe,
            "gates": safe and stable and all(a["gates"].values()) and all(b["gates"].values())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--developer", type=Path, required=True)
    parser.add_argument("--archive", type=Path, default=HERE / "evidence/4ab")
    parser.add_argument("--record", type=Path, required=True)
    parser.add_argument("--engine", type=Path)
    parser.add_argument("--editor", type=Path)
    parser.add_argument("--host", choices=ledger.HOSTS)
    args = parser.parse_args()
    archive = args.archive.resolve(strict=True)
    root = archive / "study"
    pin = (archive / "pins.txt").read_text("utf8").splitlines()[-1].split()[-2]
    scores.score(root, verify=True, pin=pin)
    hosts = [args.host] if args.host else list(ledger.HOSTS)
    args.record.mkdir(exist_ok=False, parents=True)
    panels = {p: form.public(root / p / "open") for p in ledger.PANELS}
    traces = {}
    with tools(args.developer.resolve(strict=True)) as (package, files, follow):
        lock = ledger.digest(ledger.encode({"known": pin, "package": package}))
        for job in ledger.JOBS:
            with follow.runner(files, dialogue=job == "port") as probe:
                for panel, public in panels.items():
                    batch = runtime.scenario(public, job)
                    for host in hosts:
                        data = run(probe, host, batch, job, args, panel, lock)
                        traces[panel, host, job] = data
                        path = args.record / (panel + "-" + host + "-" + job + ".jsonl")
                        ledger.write(path, ledger.encode(data[0]) + b"".join(map(ledger.encode, data[1])))
                        print("captured", path.name, flush=True)
    result = {"use": "development regression only", "pin": pin, "package": package, "lock": lock,
              "hosts": hosts, "panels": {}, "allThree": set(hosts) == set(ledger.HOSTS)}
    success = True
    for panel in panels:
        metrics = {host: review(root, panel, host, traces) for host in hosts}
        agreement = len({tuple(m["nonTimingSHA256"].items()) for m in metrics.values()}) == 1
        result["panels"][panel] = {"hosts": metrics, "sameSemantics": agreement if len(hosts) > 1 else None}
        for host, m in metrics.items():
            a, b = m["reader"], m["port"]
            print("known", panel, host, a["exact"], "+", b["exact"], "correct", a["right"], "/144 actions",
                  a["us"]["p95"], "us p95", len(b["missedLeads"]), "missed leads", m["effects"]["unintended"],
                  "wrong writes", "safe", m["safe"], "gates", m["gates"])
            success &= agreement and m["gates"]
    result["passedOnSelectedHosts"] = success
    ledger.save(args.record / "report.json", result)
    if not success:
        raise SystemExit("Development check failed. See report.json for the original mismatches.")


if __name__ == "__main__":
    main()
