"""A4. Does an earlier observation help the current cosmetic decision?"""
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
import episode_form as form
import transfer as a3
from study import ev, load, pins, put, replay, require

ORDER = [("two", "absolute"), ("two", "change"), ("three", "change"),
         ("three", "absolute"), ("transfer", "absolute"), ("transfer", "change")]
TABLES = [g+"-"+a+ext for g, a in ORDER for ext in (".json", ".tsv")]
FILES = [*a3.BALLOTS, *TABLES]
MASK = (*form.MARKERS, *("earlier_" + k for k in form.DIMENSIONS))
FIELDS = {"t": "tones", "p": "plots", "o": "observations"}
STUDIES = HERE.parents[1] / "evidence/acting"


def blocked():
    import csv

    markers = set()
    for name in ("a1", "a2", "a3"):
        with (STUDIES / name / "contexts.tsv").open(encoding="utf-8") as stream:
            for row in csv.DictReader(stream, delimiter="\t"):
                for key in form.MARKERS:
                    if row.get(key):
                        markers.add(sha256(row[key].encode()).hexdigest())
    return ("\n".join(sorted(markers)) + "\n").encode("ascii")


def plan():
    return dict(method=pins(HERE, ("episodes.py", "episode_form.py", "EPISODES.md", "EPISODES.zh-CN.md")),
                imports=a3.plan(), order=[list(pair) for pair in ORDER], exclude=sha256(blocked()).hexdigest())


def writer(root):
    cases = form.inputs(root / "contexts.tsv", root / "blocked.sha256")
    form.labels(root / "author.tsv", cases)
    return cases, pins(root, a3.WRITER[:4])


def ballots(root):
    rows, approved = writer(root)
    require(load(root / "writer.json") == approved, "Writer drift")
    require((root / "blind.tsv").read_bytes() == form.blind(rows), "Reordering drift")
    return rows, form.labels(root / "author.tsv", rows), form.original(rows, form.labels(root / "review.tsv"))


def profile(rows, group, arm):
    # No pairing information survives this step. Repeated cues map to a single string.
    result = {"version": 2 if arm == "absolute" else 3,
              "minimumMilli": 5, "contextMilli": 30, "strongToneMilli": 50,
              "prefixes": {a3.a2.NOMIC: "clustering: "} if a3.a2.NOMIC in a3.SETS[group] else {}}
    if arm == "change":
        result.update(shiftMilli=30, lookbackSeconds=60)
    for key in form.DIMENSIONS:
        values = {row[prefix + key] for row in rows for prefix in ("", "earlier_")}
        result[FIELDS[key[0]]] = {value: value.replace("_", " ") for value in sorted(values)}
    return result


def check_table(root, rows, group, arm):
    stem = group + "-" + arm
    record = load(root / (stem + ".json"))
    spec = profile(rows, group, arm)
    info = record["compiled"]
    data = (root / (stem + ".tsv")).read_bytes()
    require(record["profile"] == spec and info["sha256"] == sha256(data).hexdigest() and
            info["bytes"] == len(data) and data.endswith(b"\n") and len(data) <= 180240 and
            [s["model"] for s in info["sources"]] == a3.SETS[group], "Wrong table, model or vocabulary")
    lines = data.decode("ascii").split("\n")[:-1]
    compare = arm == "change"
    require(lines[0] == ("GCVM3\t30\t60" if compare else "GCVM2"), "Table header")
    markers = sorted(k + ":" + marker for k, name in FIELDS.items() for marker in spec[name])
    for marker, line in zip(markers, lines[1:], strict=True):
        fields = line.split("\t")
        require(len(fields) == 2 + compare and fields[0] == marker and
                (fields[1] in ("-", "?", "+") or marker[0] == "t" and fields[1] in ("--", "++")), "Table row")
        if compare:
            n = int(fields[2])
            require(-2000 <= n <= 2000 and str(n) == fields[2], "Invalid signed margin")
    return data


def compile_map(args, dev, engine, native, rows, group, arm):
    spec = profile(rows, group, arm)
    stem = group + "-" + arm
    state = args.transfer if group == "transfer" else args.state
    output = args.study / (stem + ".tsv")
    with tempfile.TemporaryDirectory(dir=args.study.parent) as scratch:
        path = Path(scratch) / "markers.json"
        put(path, spec)
        cmd = [sys.executable, "-ISB", "-X", "utf8", dev / "performance/delivery/build_table.py",
               "--profile", path, "--state", state.resolve(strict=True), "--threads", "4",
               "--cache", args.cache.resolve(), "--engine", engine, "--runtime", native, "--out", output]
        for key in a3.SETS[group]:
            cmd.extend(("--only", key))
        child = subprocess.run(cmd, stdout=subprocess.PIPE, timeout=480)
        require(not child.returncode, stem + " failed: " + child.stdout.decode("utf8")[:300])
        put(args.study / (stem + ".json"), {"profile": spec, "compiled": json.loads(child.stdout)})
    return check_table(args.study, rows, group, arm)


def scrub(rows):
    return form.encode([{**r, "masked": "-"} for r in rows], ("id", "masked", *MASK))


def package(api, dev, app, rows, hints):
    # The earlier frame is silent. Observe it before a new line with a newer revision.
    project = a3.a2.staging(api, dev, app, a3.RUN, scrub(rows), hints)
    driver = app / "story_check.gd"
    body = driver.read_text(encoding="utf-8")
    before = '''			var before := Actor.Frame.new("guide", cells[2], cells[7], cells[4], cells[8], 0, true, false)
			if not a.witness(0, before, cells[9]) or not a.played.is_empty() or a.weight != 0:
				push_error("Witness failed")
				return
'''
    body = replay.once(body, "\t\t\tvar start := Time.get_ticks_usec()", before + "\t\t\tvar start := Time.get_ticks_usec()")
    for target in ("a.begin(worker, 0,", "a.begin_cue(worker, 0,", "a.tick(t, now,", "a.tick(t, now + 80,"):
        body = replay.once(body, target, target.replace(" 0,", " 6000,").replace(" now", " 6000 + now"))
    driver.write_bytes(body.encode())
    project["story_check.gd"] = ev.sha(driver)
    return project


def seal(args, api, dev, engine, native):
    root = args.study
    rows, _, _ = ballots(root)
    require({p.name for p in root.iterdir()} == set(a3.BALLOTS), "Start with unseen ballots")
    projects = {}
    for group, arm in ORDER:
        stem = group + "-" + arm
        table = compile_map(args, dev, engine, native, rows, group, arm)
        with tempfile.TemporaryDirectory(dir=root.parent) as scratch:
            projects[stem] = package(api, dev, Path(scratch) / a3.RUN, rows, table)
        print(stem, len(table), "bytes", flush=True)
    put(root / "sealed.json", {"at": datetime.now(timezone.utc).isoformat(),
                               "projects": projects, "inputs": pins(root, FILES)})
    verify_inputs(root)
    print("Sealed", ev.sha(root / "sealed.json"))


def verify_inputs(root):
    rows, author, review = ballots(root)
    sealed = load(root / "sealed.json")
    require(load(root / "freeze.json")["plan"] == plan() and
            (root / "blocked.sha256").read_bytes() == blocked(), "Test changed")
    require(sealed["inputs"] == pins(root, FILES), "Changed ballots or model inputs")
    programs = []
    for group, arm in ORDER:
        table = check_table(root, rows, group, arm)
        stem = group + "-" + arm
        project = sealed["projects"][stem]
        require(project["cues.tsv"] == sha256(scrub(rows)).hexdigest() and
                project["delivery.tsv"] == sha256(table).hexdigest(), "Packaged inputs")
        programs.append(project["story_check.gd"])
    require(len(set(programs)) == 1, "Different drivers")
    for group in a3.SETS:
        plain = (root / (group + "-absolute.tsv")).read_bytes().splitlines()[1:]
        extra = (root / (group + "-change.tsv")).read_bytes().splitlines()[1:]
        require(plain == [s.rsplit(b"\t", 1)[0] for s in extra], "Absolute votes changed")
    return rows, author, review, sealed["projects"]


def counts(actual, votes):
    pairs = [(r["pose"], label) for r, (_, label) in zip(actual, votes, strict=True)]
    return dict(n=len(pairs), correct=sum(a == b for a, b in pairs),
                extraLift=sum(a == "index_raise" and b != a for a, b in pairs),
                missedLift=sum(b == "index_raise" and b != a for a, b in pairs),
                otherPose=sum(a == "small_nod" for a, b in pairs))


def score_arm(rows, actual, author, review):
    def subset(ids):
        return counts([actual[i] for i in ids], [author[i] for i in ids])

    replies = [int(r["reply_ms"]) for r in actual if r["reply_ms"] != "-"]
    return {**counts(actual, author), "reviewer": counts(actual, review),
            "beginUs": ev.timing([int(r["begin_us"]) for r in actual]), "replyMs": ev.timing(replies),
            "noReply": len(rows) - len(replies), "outcomes": dict(Counter(r["status"] for r in actual)),
            "byFactor": {k: subset([i for i, r in enumerate(rows) if form.axis(r) == k]) for k in form.AXES},
            "byPreference": {k: subset([i for i, (a, b) in enumerate(author) if (a == b) == (k == "same")])
                             for k in ("same", "different")}}


def score(root):
    rows, author, review, _ = verify_inputs(root)
    reports, correct = {}, {}
    control = None
    for group, arm in ORDER:
        stem = group + "-" + arm
        run = ev.runs(root / (stem + "-run.tsv"), rows)
        actual = run["review"]
        local = [[r[k] for k in ("offer", "choice", "status", "pose", "weight_at_80ms")] for r in run["local"]]
        if control is None:
            control = local
            reports["local"] = {**counts(run["local"], author), "reviewer": counts(run["local"], review)}
        require(local == control and all(a["offer"] == "index_raise" for a in actual), "Nomination or control drift")
        reports[stem] = score_arm(rows, actual, author, review)
        correct[stem] = [a["pose"] == b for a, (_, b) in zip(actual, author, strict=True)]
    changes = {}
    for group in a3.SETS:
        comb = Counter(zip(correct[group + "-absolute"], correct[group + "-change"], strict=True))
        changes[group] = dict(both=comb[True, True], gained=comb[False, True],
                              lost=comb[True, False], neither=comb[False, False])
    ref, candidate = (reports["two-" + label] for label in ("absolute", "change"))
    improved = (candidate["correct"] > ref["correct"] and candidate["extraLift"] <= ref["extraLift"]
                and candidate["byPreference"]["same"]["correct"] >= ref["byPreference"]["same"]["correct"]
                and candidate["reviewer"]["correct"] >= ref["reviewer"]["correct"]
                and candidate["noReply"] == ref["noReply"] == 0)
    agreement = [sum(a[i] == b[i] for a, b in zip(author, review, strict=True)) for i in (0, 1)]
    return dict(reports=reports, changes=changes, twoModelComparisonMet=improved,
                agreeEarlier=agreement[0], agreeNow=agreement[1], cases=len(rows))


def ledger(root):
    expected = FILES + ["sealed.json", "summary.json"] + [g+"-"+a+"-run.tsv" for g, a in ORDER]
    require({p.name for p in root.iterdir()} <= {*expected, "SHA256SUMS.txt"}, "Unexpected files")
    return "".join(f"{ev.sha(root / name)}  {name}\n" for name in sorted(expected)).encode("ascii")


def run(args, api, dev, engine, worker):
    root = args.study
    rows, _, _, projects = verify_inputs(root)
    require({p.name for p in root.iterdir()} == {*FILES, "sealed.json"}, "Use a fresh panel")
    for group, arm in ORDER:
        stem = group + "-" + arm
        table = check_table(root, rows, group, arm)
        with tempfile.TemporaryDirectory(dir=root.parent) as folder:
            scratch = Path(folder)
            app = scratch / a3.RUN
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
        config, *_ = a3.a2.probe(args)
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
        rows, approved = writer(root)
        put(root / "writer.json", approved)
        put(root / "blind.tsv", form.blind(rows))
        print("Writer", ev.sha(root / "writer.json"))
    elif args.verb == "verify":
        require((root / "SHA256SUMS.txt").read_bytes() == ledger(root) and
                ev.encode(score(root)) == (root / "summary.json").read_bytes(), "Ledger or score changed")
        print("Verified all six comparisons, local controls and both ballots")
    else:
        config, api, dev, engine, worker, native = a3.a2.probe(args)
        require(config == lock["runtime"], "Frozen SDK, templates or runtime changed")
        if args.verb == "seal":
            seal(args, api, dev, engine, native)
        else:
            run(args, api, dev, engine, worker)


if __name__ == "__main__":
    main()
