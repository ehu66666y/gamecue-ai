"""Run the A3 voice vs. context comparisons from separately signed ballots."""
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import argparse
import json
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import study as a2
from study import ballot, ev, load, pins, put, replay, require

DEV = [a2.BGE, a2.NOMIC]
CN = "faf21cebcff4e4df96edcc79780f63ee31aaea76252317801642f4f23e7823c3"
TRANSFER = "06507c7b42688469c4e7298b0a1e16deff06caf291cf0a5b278c308249c3e439"
SETS = {"two": DEV, "three": sorted(DEV + [CN]), "transfer": [TRANSFER]}
ARMS = ["voice", "prompt", "context"]
ORDER = [(group, label) for i, group in enumerate(SETS) for label in ARMS[i:] + ARMS[:i]]
WRITER = ("freeze.json", "blocked.sha256", "contexts.tsv", "author.tsv", "writer.json", "blind.tsv")
BALLOTS = WRITER + ("review.tsv",)
RUN = "nominated-directed"


def blocked():
    rows = a2.context(a2.V1 / "evidence/acting/a2")
    banned = set(a2.blocked().decode().splitlines())
    banned.update(sha256(row[k].encode("ascii")).hexdigest()
                  for row in rows for k in ("scene", "beat", "tone"))
    return ("\n".join(sorted(banned)) + "\n").encode("ascii")


def plan():
    return dict(method=pins(HERE, ("transfer.py", "TRANSFER.md", "TRANSFER.zh-CN.md")),
                imports=a2.identity(), sets=SETS, order=[list(pair) for pair in ORDER],
                exclude=sha256(blocked()).hexdigest())


def profile(rows, group, arm):
    kinds = {"tone": "tones"}
    if arm == "context":
        kinds.update(plot="plots", observation="observations")
    return {"version": 1 if arm == "voice" else 2, "minimumMilli": 5,
            "prefixes": {a2.NOMIC: "clustering: "} if a2.NOMIC in SETS[group] else {},
            **{field: {r[key]: r[key].replace("_", " ") for r in rows} for key, field in kinds.items()}}


def marker_plan(root, rows, group, arm):
    """Verify the compiled vocabulary without interpreting the labels."""
    stem = group + "-" + arm
    data = (root / (stem + ".tsv")).read_bytes()
    record = load(root / (stem + ".json"))
    spec = profile(rows, group, arm)
    require(spec == record["profile"], "Changed profile")
    info = record["compiled"]
    require([s["model"] for s in info["sources"]] == SETS[group] and
            info["sha256"] == sha256(data).hexdigest() and info["bytes"] == len(data), "Compilation identity")
    if arm == "voice":
        replay.checked_delivery(root / (stem + ".tsv"), info["sha256"])
        allowed = sorted(spec["tones"])
    else:
        require(data.startswith(b"GCVM2\n") and data.endswith(b"\n") and len(data) <= 163840
                and info["contextMilli"] == 30 and info["strongToneMilli"] == 50, "Invalid context table")
        allowed = sorted(prefix + ":" + marker for prefix, name in
                         (("t", "tones"), ("p", "plots"), ("o", "observations")) for marker in spec.get(name, {}))
    lines = data.decode("ascii").split("\n")[1:-1]
    require(len(lines) == len(allowed), "Vocabulary size")
    for key, line in zip(allowed, lines, strict=True):
        marker, tab, sign = line.partition("\t")
        require(tab and marker == key and (sign in ("+", "-", "?") or
                (key.startswith("t:") and sign in ("++", "--"))), "Bad marker")
    return data


def compile_map(args, dev, engine, native, rows, group, arm):
    spec = profile(rows, group, arm)
    stem = group + "-" + arm
    state = args.transfer if group == "transfer" else args.state
    output = args.study / (stem + ".tsv")
    with tempfile.TemporaryDirectory(dir=args.study.parent) as scratch:
        plan_file = Path(scratch) / "profile.json"
        put(plan_file, spec)
        cmd = [sys.executable, "-I", "-S", "-B", "-X", "utf8", dev / "performance/delivery/build_table.py",
               "--profile", plan_file, "--state", state.resolve(strict=True),
               "--cache", args.cache.resolve(), "--threads", "4", "--engine", engine,
               "--runtime", native, "--out", output]
        for key in SETS[group]:
            cmd.extend(("--only", key))
        child = subprocess.run(cmd, stdout=subprocess.PIPE, timeout=480)
        if child.returncode:
            raise ValueError("Compilation failed for " + stem + ": " + child.stdout.decode("utf8")[:300])
        put(args.study / (stem + ".json"), {"profile": spec, "compiled": json.loads(child.stdout)})
    return marker_plan(args.study, rows, group, arm)


def package(api, dev, app, rows, hints):
    return a2.staging(api, dev, app, RUN, ev.scrub(rows), hints)


def files():
    return list(BALLOTS) + [group+"-"+arm+ext for group, arm in ORDER for ext in (".json", ".tsv")]


def seal(args, api, dev, engine, native):
    root = args.study
    rows, _, _ = a2.inputs(root)
    require({p.name for p in root.iterdir()} == set(BALLOTS), "Use fresh ballots")
    projects = {}
    for group, arm in ORDER:
        stem = group + "-" + arm
        table = compile_map(args, dev, engine, native, rows, group, arm)
        with tempfile.TemporaryDirectory(dir=root.parent) as scratch:
            projects[stem] = package(api, dev, Path(scratch) / RUN, rows, table)
        print(stem, len(table), "bytes", flush=True)
    put(root / "sealed.json", {"at": datetime.now(timezone.utc).isoformat(),
                               "projects": projects, "inputs": pins(root, files())})
    print("Sealed", ev.sha(root / "sealed.json"))


def verify_inputs(root):
    rows, author, review = a2.inputs(root)
    sealed = load(root / "sealed.json")
    require(load(root / "freeze.json")["plan"] == plan() and
            (root / "blocked.sha256").read_bytes() == blocked(), "Test changed")
    require(sealed["inputs"] == pins(root, files()), "Changed ballots or model inputs")
    for group, arm in ORDER:
        marker_plan(root, rows, group, arm)
        stem = group + "-" + arm
        project = sealed["projects"][stem]
        require(project["cues.tsv"] == sha256(ev.scrub(rows)).hexdigest() and
                project["delivery.tsv"] == ev.sha(root / (stem + ".tsv")), "Project input drift")
    return rows, author, review, sealed["projects"]


def grade(actual, author, review):
    result = ev.grade(actual, author)
    result.update(againstReviewer=ev.grade(actual, review),
                  beginUs=ev.timing([int(x["begin_us"]) for x in actual]), byFactor={})
    for field in sorted(set(ballot.AXES)):
        idx = [i for i in range(len(actual)) if ballot.AXES[i//2] == field]
        values = [actual[i] for i in idx]
        result["byFactor"][field] = {**ev.grade(values, [author[i] for i in idx]), "pairs": len(idx)//2,
            "changes": sum(a["pose"] != b["pose"] for a, b in zip(values[::2], values[1::2], strict=True))}
    return result


def score(root):
    rows, author, review, _ = verify_inputs(root)
    ref = None
    reports, poses = {}, {}
    for group, arm in ORDER:
        stem = group + "-" + arm
        track = ev.runs(root / (stem + "-run.tsv"), rows)
        local, actual = track["local"], track["review"]
        ctrl = [[r[k] for k in ("id", "offer", "choice", "status", "pose", "weight_at_80ms")] for r in local]
        if ref is None:
            ref = ctrl
            reports["local"] = grade(local, author, review)
        require(ref == ctrl and all(row["offer"] == "index_raise" for row in actual), "Proposal or control drift")
        replies = [int(row["reply_ms"]) for row in actual if row["reply_ms"] != "-"]
        reports[stem] = {**grade(actual, author, review), "replyMs": ev.timing(replies),
                         "noReply": len(rows) - len(replies), "outcomes": dict(Counter(x["status"] for x in actual))}
        good = [r["pose"] == want for r, want in zip(actual, author, strict=True)]
        poses[stem] = [a and b for a, b in zip(good[::2], good[1::2], strict=True)]
    changes = {}
    for group in SETS:
        for arm in ("voice", "prompt"):
            key = group + "-" + arm
            pairing = Counter(zip(poses[key], poses[group + "-context"], strict=True))
            changes[key] = dict(both=pairing[True, True], gained=pairing[False, True],
                                lost=pairing[True, False], neither=pairing[False, False])
    primary, alt = (reports["two-" + s] for s in ("context", "prompt"))
    improved = (primary["bothCorrect"] > alt["bothCorrect"] and primary["extraLift"] <= alt["extraLift"]
                and all(primary["byFactor"][k]["bothCorrect"] for k in ("plot", "observation"))
                and primary["noReply"] == alt["noReply"] == 0)
    return {"reports": reports, "pairedChange": changes, "twoModelComparisonMet": improved,
            "agreement": sum(a == b for a, b in zip(author, review, strict=True)), "cases": len(rows)}


def ledger(root):
    expected = files() + ["sealed.json", "summary.json"] + [g+"-"+a+"-run.tsv" for g, a in ORDER]
    require({p.name for p in root.iterdir()} <= {*expected, "SHA256SUMS.txt"}, "Unexpected files")
    return "".join(f"{ev.sha(root / name)}  {name}\n" for name in sorted(expected)).encode("ascii")


def run(args, api, dev, engine, worker):
    root = args.study
    rows, _, _, projects = verify_inputs(root)
    require({p.name for p in root.iterdir()} == {*files(), "sealed.json"}, "Use a fresh panel")
    for group, arm in ORDER:
        stem = group + "-" + arm
        table = marker_plan(root, rows, group, arm)
        with tempfile.TemporaryDirectory(dir=root.parent) as folder:
            scratch = Path(folder)
            app = scratch / RUN
            require(package(api, dev, app, rows, table) == projects[stem], "Project drift")
            print("Running", stem, flush=True)
            replay.capture(api, scratch, engine, app, worker, root / (stem + "-run.tsv"))
    put(root / "summary.json", score(root))
    put(root / "SHA256SUMS.txt", ledger(root))
    print("Ledger", ev.sha(root / "SHA256SUMS.txt"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    verbs = parser.add_subparsers(dest="verb", required=True)
    for verb in ("freeze", "writer", "seal", "run", "verify"):
        action = verbs.add_parser(verb)
        fields = ["study"]
        if verb in ("freeze", "seal", "run"):
            fields += ["developer", "engine", "story", "runtime"]
        if verb == "seal":
            fields += ["state", "transfer", "cache"]
        for field in fields:
            action.add_argument("--" + field, type=Path, required=True)
        if verb != "freeze":
            action.add_argument("--pin", required=True)
    args = parser.parse_args()
    root = args.study = args.study.resolve()
    if args.verb == "freeze":
        root.parent.mkdir(parents=True, exist_ok=True)
        config, *_ = a2.probe(args)
        root.mkdir()
        put(root / "freeze.json", {"plan": plan(), "runtime": config, "at": datetime.now(timezone.utc).isoformat()})
        put(root / "blocked.sha256", blocked())
        print("Freeze", ev.sha(root / "freeze.json"))
        return
    anchor = {"writer": "freeze.json", "seal": "writer.json", "run": "sealed.json", "verify": "SHA256SUMS.txt"}
    require(ev.sha(root / anchor[args.verb]) == args.pin, "Expected external digest")
    lock = load(root / "freeze.json")
    require(lock["plan"] == plan() and (root / "blocked.sha256").read_bytes() == blocked(), "Freeze mismatch")
    if args.verb == "writer":
        rows, approved = a2.writer(root)
        put(root / "writer.json", approved)
        put(root / "blind.tsv", ballot.blind_copy(rows))
        print("Writer", ev.sha(root / "writer.json"))
    elif args.verb == "verify":
        require((root / "SHA256SUMS.txt").read_bytes() == ledger(root) and
                ev.encode(score(root)) == (root / "summary.json").read_bytes(), "Ledger or score changed")
        print("Verified all nine comparisons, local controls and both ballots")
    else:
        config, api, dev, engine, worker, native = a2.probe(args)
        require(config == lock["runtime"], "Frozen SDK, templates or runtime changed")
        if args.verb == "seal":
            seal(args, api, dev, engine, native)
        else:
            run(args, api, dev, engine, worker)


if __name__ == "__main__":
    main()
