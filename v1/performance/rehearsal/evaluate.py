"""Offline scoring of sealed stage directions. No model or engine needed to verify."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from form import COUNT, read_inputs, read_labels, require

RUNS = ("original","compact")
HEADER = "mode\tid\tpreferred\toffer\tchoice\tstatus\tpose\tbegin_us\treply_ms\tweight_at_80ms"
FILES = ("contexts.tsv","author.tsv","review.tsv")


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def encode(data):
    return (json.dumps(data,indent=2,sort_keys=True,ensure_ascii=False,allow_nan=False)+"\n").encode()


def scrub(rows):
    # The stock driver echoes columns 0-1 for scoring, but they never enter
    # the input frame. Replace the preference field and remove all prose.
    return ("id\tmasked\tscene\tplot\tbeat\ttone\tobservation\n"+"".join(
        "\t".join([r["id"],"-",*(r[k] for k in ("scene","plot","beat","tone","observation"))])+"\n"
        for r in rows)).encode("ascii")


def runs(path,source):
    raw = path.read_bytes().decode("ascii").splitlines()
    require(raw and raw[0] == HEADER and len(raw) == 2*COUNT+1, "Incomplete paired output")
    data = {}
    for j,mode in enumerate(("local","review")):
        rows = []
        for i in range(COUNT):
            row = dict(zip(HEADER.split("\t"),raw[1+i+j*COUNT].split("\t"),strict=True))
            require(row["id"] == source[i]["id"] and row["mode"] == mode and row["preferred"] == "-","Order or masking")
            require(row["pose"] in ("still","index_raise","small_nod") and row["offer"] in ("-","small_nod","index_raise"),
                    "Unknown pose or proposal")
            value = float(row["weight_at_80ms"])
            require(math.isfinite(value) and 0 <= value <= 1 and int(row["begin_us"]) >= 0,"Invalid measurements")
            require((value > 0) == (row["pose"] != "still") and (not value or row["offer"] == row["pose"]),
                    "Motion without a matching proposal")
            if mode == "review" and row["offer"] != "-":
                voted = row["reply_ms"] != "-"
                if voted:
                    require(int(row["reply_ms"]) >= 0 and row["choice"] in ("0","1"),"Invalid reviewer response")
                require(not value or (voted and row["choice"] == "1"),"Motion without a vote")
            rows.append(row)
        data[mode] = rows
    return data


def timing(values):
    if not values:
        return None
    return dict(n=len(values),median=statistics.median(values),
                p95=sorted(values)[math.ceil(.95*len(values))-1],maximum=max(values))


def grade(rows,labels):
    ok = [a["pose"] == b for a,b in zip(rows,labels,strict=True)]
    return {
        "correct": sum(ok),
        "bothCorrect":sum(a and b for a,b in zip(ok[::2],ok[1::2],strict=True)),
        "extraLift":sum(r["pose"] == "index_raise" and b == "still" for r,b in zip(rows,labels,strict=True)),
        "missedLift":sum(r["pose"] != "index_raise" and b == "index_raise" for r,b in zip(rows,labels,strict=True)),
        "otherPose":sum(r["pose"] == "small_nod" for r in rows),
        "requestedLift":labels.count("index_raise")
    }


def evaluate(root):
    source = read_inputs(root/"contexts.tsv")
    writer = read_labels(root/"author.tsv",paired=True)
    reviewer = read_labels(root/"review.tsv",paired=False)
    program = json.loads((root/"freeze.json").read_bytes())
    require(program["plan"] == sha(ROOT/"PROTOCOL.md") and program["forms"] == sha(ROOT/"form.py"),"Protocol changed")
    seals = json.loads((root/"sealed.json").read_bytes())
    require(seals["files"] == {k:sha(root/k) for k in (*FILES,"freeze.json")} and
            seals["masked"] == sha256(scrub(source)).hexdigest(),"Sealed inputs changed")
    results = {"cases":COUNT,"pairs":COUNT//2,"agreement":sum(a == b for a,b in zip(writer,reviewer,strict=True))}
    local = None
    for name in RUNS:
        captured = runs(root/(name+".tsv"),source)
        def semantic(rows):
            return [[r[k] for k in ("id","offer","choice","status","pose","weight_at_80ms")] for r in rows]
        if local is None:
            local = semantic(captured["local"])
        require(semantic(captured["local"]) == local, "Local control drifted across arms")
        require([s["offer"] for s in captured["local"]] == [s["offer"] for s in captured["review"]],
                "Reviewer changed proposals before voting")
        for kind,rows in captured.items():
            if kind == "local" and name != RUNS[0]:
                continue
            results[kind if kind == "local" else name] = {
                "author":grade(rows,writer),"reader":grade(rows,reviewer),
                "outcomes":dict(Counter(r["status"] for r in rows)),
                "offered":sum(r["offer"] != "-" for r in rows),
                "beginUs":timing([int(r["begin_us"]) for r in rows]),
                "replyMs":timing([int(r["reply_ms"]) for r in rows if r["reply_ms"] != "-"]) if kind == "review" else None,
                "withoutReply":sum(r["offer"] != "-" and r["reply_ms"] == "-" for r in rows) if kind == "review" else 0,
            }
    return results


def verify(root,pin):
    paths = [*FILES,"freeze.json","sealed.json",*(s+".tsv" for s in RUNS),"summary.json"]
    sums = "".join(f"{sha(root/p)}  {p}\n" for p in sorted(paths)).encode("ascii")
    require((root/"SHA256SUMS.txt").read_bytes() == sums and pin == sha256(sums).hexdigest(),"Panel pin mismatch")
    results = evaluate(root)
    require((root/"summary.json").read_bytes() == encode(results),"Derived comparison changed")
    return results


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--study",type=Path,required=True)
    cli.add_argument("--pin",required=True)
    args=cli.parse_args()
    print(encode(verify(args.study,args.pin)).decode("utf8").strip())
