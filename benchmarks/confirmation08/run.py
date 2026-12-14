"""Fresh F against 0.7 plus the E development replay. No labels in capture."""
import argparse
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unicodedata import normalize
from hashlib import sha256

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
sys.path.insert(0, str(BENCH))
import transfer_eval as t  # noqa: E402
from transfer_eval import read, require, digest, encode, write_new  # noqa: E402

OUTPUT = BENCH / "results/2026-12-14-confirmation08"
PANELS = {"F": HERE / "F", "E": BENCH / "follow08/E"}
CONDITIONS = {
    "prior": ("baseline", "F"), "novel": ("candidate", "F"),
    "permuted": ("candidate", "F"), "crowded": ("candidate", "F"),
    "ambiguous": ("candidate", "F"), "dense": ("candidate", "F"),
    "development": ("candidate", "E"),
}


def protocol():
    # Use a separate instance of the frozen E driver so importing this adapter
    # cannot change another study's paths, compiled binaries or order of tests.
    path = BENCH / "follow08/run.py"
    plan = read(HERE / "plan.json")
    amendment = read(HERE / "continuation.json")
    require(digest(Path(__file__)) == amendment["fixed"] and plan["adapter"] == amendment["original"] and
            digest(HERE / "plan.json") == amendment["plan"] and digest(path) == plan["method"], "Changed protocol")
    spec = importlib.util.spec_from_file_location("_confirmation_protocol", path)
    lab = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lab)
    lab.HERE = HERE
    lab.SCRATCH = t.ROOT / ".artifacts/confirmation08"
    lab.CONDITIONS = CONDITIONS
    original = lab.variant

    def variant(worlds, turns, name):
        if name != "dense":
            return original(worlds, turns, name)
        dense = deepcopy(worlds)
        for index, room in enumerate(dense):
            rows = room["items"]
            require(len(rows) == 6, "Wrong F density")
            for j in range(6, 128):
                twin = deepcopy(rows[j % 6])
                twin["id"] = f"twin_{index}_{j}"
                rows.append(twin)
        # Already expanded. The two-copy driver takes at most 64 source items.
        blob = json.dumps({"worlds": dense, "turns": turns}, ensure_ascii=False, allow_nan=False,
                          separators=(",", ":")).encode() + b"\n"
        return dense, {}, blob

    lab.variant = variant
    return lab


def verify_history(paths, plan):
    prior = HERE / "past.sha256"
    require(digest(prior) == plan["prior"], "Historical index changed")
    history = set(prior.read_text("ascii").splitlines())
    require(len(history) == plan["priorSize"], "History size")
    words = read(paths["F"] / "masked.json")
    keys = {sha256("".join(c for c in normalize("NFKC", row[2]).casefold() if c.isalnum()).encode()).hexdigest()
            for row in words}
    require(len(keys) == 256 and not keys & history, "Duplicate or historical prompt")


def references(panel, plan):
    folder = PANELS[panel]
    for name, checksum in plan["data"][panel].items():
        require(digest(folder / name) == checksum, "Changed panel " + panel + " " + name)
    cases = read(folder / "cases.json")
    require(len(cases) == 256 and [r[4:7] for r in cases] == read(folder / "ratings.json"), "Independent key mismatch")
    return cases


def summarize(lab, out, plan, paths, expected):
    raw, payload, mapping = lab.check_raw(plan, out, paths, expected)
    panels = {p: references(p, plan) for p in PANELS}
    analyses = {}
    for name, (_, panel) in CONDITIONS.items():
        worlds, turns = payload[name]
        cases = deepcopy(panels[panel])
        require(turns == [case[:4] for case in cases], "Prompt alignment")
        for case in cases:
            if name in ("dense", "ambiguous") and case[4] == "preview":
                case[4:7] = ["clarify", "", ""]
            if name == "permuted" and case[6]:
                case[6] = mapping[name][case[6]]
        hosts, flags = {}, {}
        for host in t.HOSTS:
            data = raw[name][host]
            rows = data["rows"]
            flags[host] = [t.classify(c, r) for c, r in zip(cases, rows)]
            result = t.host_summary(worlds, cases, t.breakdown(cases), data, flags[host])
            if name in ("ambiguous", "dense"):
                result["missedTargets"] = [x for x in result["missedTargets"] if x != "activeRecall"]
            if name in ("permuted", "crowded"):
                pairs = zip(raw["novel"][host]["rows"], rows)
                result["decisionsChanged"] = [i for i, (a, b) in enumerate(pairs, 1)
                                              if lab.pick(a, mapping[name]) != lab.pick(b)]
            if name == "novel":
                changes = {k: [] for k in ("fixed", "regressed", "bothCorrect", "bothWrong")}
                before = raw["prior"][host]["rows"]
                for i, (c, r, flag) in enumerate(zip(cases, before, flags[host]), 1):
                    pair = (("bothWrong", "fixed"), ("regressed", "bothCorrect"))
                    changes[pair[t.classify(c, r)["correct"]][flag["correct"]]].append(i)
                result["paired"] = changes
            hosts[host] = result
        pairs = t.paired(*(raw[name][h]["rows"] for h in t.HOSTS), *(flags[h] for h in t.HOSTS))
        analyses[name] = {"hosts": hosts, "engineAgreement": pairs}
    return {"recording": expected, "conditions": analyses}


def finish_first_recording(lab, plan, paths, godot, editor):
    """Complete the two conditions which had never reached their first host."""
    completed = read(OUTPUT / "first.json")
    verify_first(plan, completed)
    require(not (OUTPUT / "recording.json").exists(), "Already complete")
    remaining = {name: CONDITIONS[name] for name in ("dense", "development")}
    require(not any((OUTPUT / name).exists() for name in remaining), "No repeat of an existing condition")
    lab.SCRATCH.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=lab.SCRATCH) as tmp:
        archive = Path(tmp) / "remaining"
        # The complete plan was checked before taking this suffix.
        lab.CONDITIONS = remaining
        lab.spec = lambda: plan
        lab.record(archive, godot, editor, paths)
        lab.CONDITIONS = CONDITIONS
        for name in remaining:
            for file in (*t.HOSTS, "metadata"):
                path = Path(name) / (file + ".json")
                write_new(OUTPUT / path, (archive / path).read_bytes())
    verify_first(plan, completed)
    write_new(OUTPUT / "recording.json", encode(lab.raw_hashes(OUTPUT)))
    print("Full recording SHA-256", digest(OUTPUT / "recording.json"))


def verify_first(plan, completed):
    first = {f"{name}/{file}.json" for name in plan["order"][:5] for file in (*t.HOSTS, "metadata")}
    require(digest(OUTPUT / "first.json") == "877542a1a0bd3cba67ad3fb8cfa3b4a1991febdaea66aa2ba7f8d77f484286da"
            and set(completed) == first and all(digest(OUTPUT / k) == v for k, v in completed.items()),
            "First recordings changed")


def main():
    lab = protocol()
    plan = lab.spec()
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    for name in ("sources", "capture", "score", "check", "continue-first"):
        mode.add_argument("--" + name, action="store_true")
    parser.add_argument("--godot", type=Path, default=t.ENGINE)
    parser.add_argument("--editor", type=Path, default=lab.EDITOR)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--expect")
    args = parser.parse_args()
    paths = PANELS.copy()
    verify_history(paths, plan)
    if args.continue_first:
        require(not args.out and not args.expect, "First published recording only")
        finish_first_recording(lab, plan, paths, args.godot, args.editor)
        return
    if args.sources:
        with TemporaryDirectory() as tmp:
            for version in ("baseline", "candidate"):
                lab.runtime(plan, version, Path(tmp) / version)
        print("Both sets of command SDK files verified")
        return
    if args.capture:
        require(args.out and not args.expect, "Choose an empty destination with no result hash")
        lab.record(args.out, args.godot, args.editor, paths)
        return
    out = args.out or OUTPUT
    expected = args.expect or (HERE / "official.sha256").read_text("ascii").strip()
    if out.resolve() == OUTPUT.resolve():
        verify_first(plan, read(OUTPUT / "first.json"))
    summary = summarize(lab, out, plan, paths, expected)
    path = out / "summary.json"
    if args.score:
        write_new(path, encode(summary))
    else:
        require(path.read_bytes() == encode(summary), "Changed score")
    for name, record in summary["conditions"].items():
        for host in t.HOSTS:
            stats = record["hosts"][host]
            metrics = stats["all"]
            print(name, host, " ".join(f"{metrics[k]['hits']}/{metrics[k]['n']}" for k in
                  ("exact", "activeRecall", "actionPrecision", "cancelRecall", "falseAction", "wrongAction")),
                  "P95(us)", metrics["askUs"]["p95"], "changed", len(stats.get("decisionsChanged", [])))


if __name__ == "__main__":
    main()
