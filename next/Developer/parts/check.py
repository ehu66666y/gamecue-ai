"""Replay named items, related people and removable components on a verified SDK."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import field
import role_check as roles
import trials


def load(path):
    with path.open("rb") as stream:
        blob = stream.read(roles.LIMIT + 1)
    field.require(len(blob) <= roles.LIMIT, "input exceeds 2 MiB")
    raw = json.loads(blob.decode("utf-8-sig"), object_pairs_hook=field.unique)
    field.require(type(raw) == dict and set(raw) == {"worlds", "cases"}, "expected worlds and cases")
    rows = raw["cases"]
    field.require(type(rows) == list and 1 <= len(rows) <= 1000, "expected 1 to 1,000 cases")
    field.require(type(raw["worlds"]) == list and 1 <= len(raw["worlds"]) <= 16, "expected 1 to 16 scenes")
    seen = set()
    for r in rows:
        field.require(type(r) == list and len(r) == 8 and all(type(s) == str for s in r), "eight strings per case")
        field.require(r[1] in ("zh","en") and r[5] in ("preview","none","clarify","hold","cancel"), "language or route")
        field.require(not r[4] and "\ue003" not in r[2], "use trials.py for conversations")
        key = tuple(r[:5])
        field.require(key not in seen, "duplicate input")
        seen.add(key)
    return raw, field.pin(blob)


def run(path, engine=None, editor=None):
    data, digest = load(path)
    hosts = ["dotnet"] + (["godot"] if engine else []) + (["unity"] if editor else [])
    rows = data["cases"]
    report = dict(format="gamecue.components.v1", source=digest, kit=field.KIT,
                  tool=field.pin(Path(__file__).read_bytes()), cases=len(rows),
                  schedules=list(roles.MODES), hosts={}, passed=True)
    with trials.verified(HERE.parent / "DevKit") as (reader, follow, base):
        worlds = roles.normalized(reader, data["worlds"])
        legal = {v["id"]:{(op,obj["id"]) for obj in v["items"] for op in obj["verbs"]} for v in worlds}
        for r in rows:
            field.require(r[0] in legal and (tuple(r[6:]) in legal[r[0]] if r[5]=="preview"
                          else r[6:] == ["",""]), "unknown scene or illegal expected pair")
        reader.dataset({"worlds": data["worlds"], "cases": [r[:4] for r in rows]})
        n = len(rows)
        ids = set(legal)
        copies = {}
        for i, v in enumerate(worlds):
            key = "mirror_" + str(i)
            while key in ids:
                key += "x"
            ids.add(key)
            copies[v["id"]] = key
        worlds = worlds + [{**v, "id": copies[v["id"]], "items": list(reversed(v["items"]))}
                           for v in worlds]
        rows = rows + [[copies[r[0]], *r[1:]] for r in rows]
        probes = ([dict(test="command") for _ in range(n)] +
                  [dict(test="reversed", commandIndex=i) for i in range(n)])
        report["checksPerSchedule"] = len(rows)
        reference = None
        with follow.runner(follow.load_files(base), dialogue=True) as runner:
            job = follow.payload(runner, worlds, [r[:5] for r in rows], roles.MODES)
            for host in hosts:
                trace = runner.launch(host, job, engine, editor)
                result, answers = roles.analyze(follow, host, trace, worlds, rows, probes, reference, None)
                if reference is None:
                    reference = answers
                result["decisionDigest"] = field.pin(field.encode(answers))
                report["hosts"][host] = result
                report["passed"] &= all(result["checks"].values())
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", type=Path, default=HERE/"catalog.json")
    p.add_argument("--engine", type=Path, help="also run Godot using this executable")
    p.add_argument("--editor", type=Path, help="also run the Unity installation's bundled Mono compiler and runtime")
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    field.require(not a.out.exists(), "use a fresh report path")
    report = run(a.data, a.engine, a.editor)
    for host, detail in report["hosts"].items():
        print(host, detail["matched"], "/", report["checksPerSchedule"], "on", len(report["schedules"]), "schedules.",
              len(detail["unsafeProposals"]), "wrong previews.")
    print("SHA256", field.save(a.out, report))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
