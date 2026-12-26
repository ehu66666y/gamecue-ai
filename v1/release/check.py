"""Recount the published 1.0.0 replays without changing the original gates.

Run in the extracted evidence bundle. The source checkout has the compact
record and chart, the separate evidence asset contains all 72 raw traces.
"""
import argparse
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from regression import form, ledger, review, runtime

KITS = {
    "before": "68c5d23362338fe6c32cc1732a286834645978d687e120bba019171b0b9297e0",
    "release": "0a7168b3371037c70394e3728cfaa3c429ac0ce12b14309d99c75d99f1dd54e2",
}
STUDIES = {
    "4ab": "7c1967efd962470634a6cac045bde2ec63530f447e72050da4a1578455385e6d",
    "4cd": "c5d0e798b1972af565fc62dd182cd56929949d3bdcbb8949c807017ddbe795f6",
}


def recount(root, build, code):
    path = root / build / code
    original = HERE.parent / "evidence" / code / "study"
    report = json.loads((path / "report.json").read_bytes())
    pin = STUDIES[code]
    manifest = (original / "SHA256SUMS.txt").read_bytes()
    ledger.check(sha256(manifest).hexdigest() == pin, "unexpected original ledger")
    for line in manifest.decode().splitlines():
        digest, key = line.split("  ", 1)
        ledger.check(sha256(ledger.read(original, key)).hexdigest() == digest, "changed study " + key)
    package = report["package"]
    ledger.check(report["pin"] == pin and package["developerSHA256"] == KITS[build], "unknown run")
    lock = ledger.digest(ledger.encode({"known": pin, "package": package}))
    ledger.check(lock == report["lock"] and report["allThree"], "wrong run identity")
    ok = True
    result = []
    for panel in ledger.PANELS:
        public = form.public(original / panel / "open")
        trials = {}
        for job in ledger.JOBS:
            data = runtime.scenario(public, job)
            for host in ledger.HOSTS:
                trace = path / f"{panel}-{host}-{job}.jsonl"
                info, *records = map(json.loads, trace.read_bytes().splitlines())
                runtime.validate(info, records, lock, panel, host, job, data)
                trials[panel, host, job] = info, records
        sample = report["panels"][panel]
        hashes = set()
        for host in ledger.HOSTS:
            current = review(original, panel, host, trials)
            expected = sample["hosts"][host]
            ledger.check(ledger.encode(current) == ledger.encode(expected), f"score drift {code} {panel} {host}")
            hashes.add(tuple(current["nonTimingSHA256"].values()))
            a, b = current["reader"], current["port"]
            ok &= current["gates"]
            result.append(dict(
                build=build, panel=code[0] + code[1 + "AB".index(panel)].upper(), host=host,
                first=a["exact"], follow=b["exact"], exact=a["exact"] + b["exact"],
                n=a["n"] + b["n"], cancelled=a["withdrawn"] + b["withdrawn"],
                cancelCount=a["cancels"] + b["cancels"],
                falsePreviews=a["falsePreview"] + b["falsePreview"],
                wrongPairs=a["wrongPair"] + b["wrongPair"], missedLeads=len(b["missedLeads"]),
                wrongWrites=current["effects"]["unintended"], timeouts=sum(map(len, current["timeouts"].values())),
                p50Us=a["us"]["p50"], p95Us=a["us"]["p95"], p99Us=a["us"]["p99"],
                protocolPassed=current["gates"],
            ))
        ledger.check((len(hashes) == 1) == sample["sameSemantics"], "host agreement changed")
        ok &= len(hashes) == 1
    ledger.check(ok == report["passedOnSelectedHosts"], "changed gate result")
    return result


def table(rows):
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue().encode("utf8")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--records", type=Path, default=HERE / "records")
    args = cli.parse_args()
    results = [row for version in KITS for code in STUDIES for row in recount(args.records, version, code)]
    ledger.check(table(results) == (HERE / "replays.csv").read_bytes(), "different release table")
    for host in ledger.HOSTS:
        rows = [row for row in results if row["host"] == host and row["build"] == "release"]
        print(host, sum(r["exact"] for r in rows), "of", sum(r["n"] for r in rows),
              "protocol passed", all(r["protocolPassed"] for r in rows))
    print("Reproduced the recorded results. A failed threshold stays failed.")


if __name__ == "__main__":
    main()
