"""Blind transfer on new rooms plus deterministic changes of the same observations.

The capture process has only the two masked files in each input directory.
Verification has no inference dependency. Scores are counts of proposals, not effects.
"""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BENCH, ROOT = HERE.parent, HERE.parents[1]
sys.path.insert(0, str(BENCH))
import transfer_eval as t  # noqa: E402
from transfer_eval import digest, encode, read, require, write_new  # noqa: E402

DIR = BENCH / "results/2026-12-14-follow08"
SCRATCH = ROOT / ".artifacts" / "follow08"
EDITOR = Path("C:/Program Files/Unity 2022.3.62f2c1/Editor/Unity.exe")
CONDITIONS = {
    "prior": ("baseline", "E"), "novel": ("candidate", "E"),
    "permuted": ("candidate", "E"), "crowded": ("candidate", "E"),
    "ambiguous": ("candidate", "E"), "development": ("candidate", "D"),
}


def spec():
    plan = read(HERE / "plan.json")
    require(plan["method"] == digest(Path(__file__)) and list(CONDITIONS) == plan["order"], "Protocol has changed")
    require(plan["drivers"] == t.hashes(t.RUNNER), "Driver changed")
    return plan


def variant(worlds, turns, mode):
    # No words, labels or alias distributions depend on the answer key.
    rooms = deepcopy(worlds)
    names = {}
    for index, world in enumerate(rooms):
        original = world["items"]
        require(1 <= len(original) <= 64, "Oversized source for a paired copy")
        if mode == "permuted":
            world["actor"] = "observer_" + str(index)
            for j, obj in enumerate(original):
                code = f"anon_{index}_{(1 - j) % len(original)}"
                names[obj["id"]] = code
                obj["id"] = code
                obj["generation"] += 31
                obj["names"].reverse()
                obj["verbs"].reverse()
            original.reverse()
            world["verbs"] = {k: list(reversed(v)) for k, v in reversed(tuple(world["verbs"].items()))}
        elif mode == "crowded":
            world["verbs"]["isolated"] = ["xqzsecondaryaction"]
            filler = []
            for j in range(128 - len(original)):
                filler.append({"id": f"other_{index}_{j}", "generation": j + 2,
                               "label": f"extra_{index}_{j}", "verbs": ["isolated"], "tags": ["public"],
                               "names": [f"extra_{index}_{j}_{n}" for n in range(6)],
                               "distance": 0.02 + j / 16, "player_distance": 0.01 + j / 16,
                               "horizontal": (j - 61) / 62, "alignment": 0.9})
            midpoint = len(filler) // 2
            world["items"] = filler[:midpoint] + original + filler[midpoint:]
        elif mode == "ambiguous":
            # Any would-be referent has an equally authorized, equally
            # visible lookalike with identical measurements and public names.
            for j, item in enumerate(list(original)):
                twin = deepcopy(item)
                twin["id"] = f"twin_{index}_{j}"
                original.append(twin)
    require(len(names) == (sum(len(w["items"]) for w in worlds) if mode == "permuted" else 0), "World IDs must be unique")
    blob = json.dumps({"worlds": rooms, "turns": turns}, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":")).encode() + b"\n"
    return rooms, names, blob


def inputs(plan, panel, path):
    for name in ("worlds.json", "masked.json"):
        require(digest(path / name) == plan["data"][panel][name], "Input seal changed " + panel)
    worlds, turns = (read(path / name) for name in ("worlds.json", "masked.json"))
    require(len(worlds) == 4 and len(turns) == 256 and all(len(q) == 4 for q in turns), "Wrong input shape")
    return worlds, turns


def runtime(plan, version, target):
    prefix = BENCH / "transfer08/previous"
    for name, sha in {**plan["drivers"], **plan["source"][version]}.items():
        path = ROOT / name
        old = prefix / (name + ".txt")
        if version == "baseline" and old.exists():
            path = old
        pinned = HERE / "pinned" / (Path(name).name + ".txt")
        if version == "candidate" and pinned.exists():
            path = pinned
        body = path.read_bytes()
        require(sha256(body).hexdigest() == sha, "Runtime mismatch " + name)
        write_new(target / name, body)


def record(out, engine, editor, paths):
    plan = spec()
    panels = {k: inputs(plan, k, path) for k, path in paths.items()}
    SCRATCH.mkdir(parents=True, exist_ok=True)
    require(not out.exists(), "Existing output")
    out.mkdir(parents=True)
    with TemporaryDirectory(dir=SCRATCH) as work:
        base = Path(work)
        for version in ("baseline", "candidate"):
            runtime(plan, version, base / version)
        for condition, (version, panel) in CONDITIONS.items():
            worlds, turns = panels[panel]
            _, _, payload = variant(worlds, turns, condition)
            folder = base / condition
            folder.mkdir()
            # The same pinned toolchain and minimal driver run all conditions.
            t.ROOT = base / version
            try:
                env, commands = t.prepare(folder, engine, editor, payload,
                                          {**plan["drivers"], **plan["source"][version]})
            finally:
                t.ROOT = ROOT
            stamp = {"condition": condition, "version": version,
                     "plan": digest(HERE / "plan.json"), "input": sha256(payload).hexdigest(),
                     "environment": env, "started": datetime.now(timezone.utc).isoformat(timespec="seconds")}
            write_new(out / condition / "metadata.json", encode(stamp))
            for host in t.HOSTS:
                cwd = folder / host
                lines = [s for s in t.run(commands[host], cwd).splitlines() if s.strip()]
                if host == "godot" and lines and lines[0].startswith("Godot Engine v" + t.GODOT):
                    lines.pop(0)
                require(lines == [f"GAMECUE_TRANSFER07 {host} rows={len(turns)}"],
                        "Unexpected driver result " + str(lines)[:200])
                name = host + ".json"
                require((cwd / "input.json").read_bytes() == payload, "Modified input")
                t.validate_raw(read(cwd / name), host, turns)
                write_new(out / condition / name, (cwd / name).read_bytes())
            print("Recorded", condition, flush=True)
    seal = encode(raw_hashes(out))
    write_new(out / "recording.json", seal)
    print("Recording SHA-256", sha256(seal).hexdigest())


def raw_hashes(out):
    return {f"{c}/{file}.json": digest(out / c / (file + ".json"))
            for c in CONDITIONS for file in (*t.HOSTS, "metadata")}


def check_raw(plan, out, paths, expected):
    require(digest(out / "recording.json") == expected and
            (out / "recording.json").read_bytes() == encode(raw_hashes(out)), "Changed recording")
    versions = {}
    raw, inputs_by_name, remap = {}, {}, {}
    common = None
    for condition, (version, panel) in CONDITIONS.items():
        worlds, turns = inputs(plan, panel, paths[panel])
        rooms, mapping, payload = variant(worlds, turns, condition)
        data = read(out / condition / "metadata.json")
        require(data["plan"] == digest(HERE / "plan.json") and data["version"] == version and
                data["condition"] == condition and data["input"] == sha256(payload).hexdigest(),
                "Corrupt condition header")
        env = deepcopy(data["environment"])
        require(env["godot"] == t.GODOT and env["unity"].split("_")[0] == t.UNITY, "Unexpected build")
        t.verify_hashes(env["sha256"], t.BINARIES, "engine")
        managed = [env["sha256"].pop(name) for name in ("LSM.GameAI.dll", "TransferReplay.exe")]
        require(versions.setdefault(version, managed) == managed, "Managed build changed")
        if common is None:
            common = env
        require(common == env, "Environment changed")
        inputs_by_name[condition] = (rooms, turns)
        remap[condition] = mapping
        raw[condition] = {}
        for host in t.HOSTS:
            host_rows = read(out / condition / (host + ".json"))
            t.validate_raw(host_rows, host, turns)
            raw[condition][host] = host_rows
    return raw, inputs_by_name, remap


def labels(plan, panel):
    path = HERE / panel if panel == "E" else BENCH / "panels08/D"
    for key, checksum in plan["data"][panel].items():
        require(digest(path / key) == checksum, "Panel changed " + key)
    cases = read(path / "cases.json")
    ratings = read(path / "ratings.json")
    require(len(cases) == 256 and [c[4:7] for c in cases] == ratings, "Rater mismatch")
    return cases


def pick(row, mapping=None):
    item = row["target"]
    target = mapping.get(item, item) if mapping else item
    return [row["route"], row["verb"], target, row["hasToken"], row["canConfirm"]]


def summarize(out, paths, expected):
    plan = spec()
    raw, payload, mapping = check_raw(plan, out, paths, expected)
    panels = {p: labels(plan, p) for p in ("D", "E")}
    analyses = {}
    for cond, (version, panel) in CONDITIONS.items():
        worlds, phrases = payload[cond]
        cases = deepcopy(panels[panel])
        require(phrases == [row[:4] for row in cases], "Answer alignment")
        if cond == "ambiguous":
            for c in cases:
                if c[4] == "preview":
                    c[4:7] = ["clarify", "", ""]
        if cond == "permuted":
            for c in cases:
                if c[6]:
                    c[6] = mapping[cond][c[6]]
        splits = t.breakdown(cases)
        flags = {h: [t.classify(c, r) for c, r in zip(cases, raw[cond][h]["rows"])] for h in t.HOSTS}
        hosts = {}
        for host in t.HOSTS:
            stats = t.host_summary(worlds, cases, splits, raw[cond][host], flags[host])
            if cond == "ambiguous":
                # No preview is ever appropriate, so recall of requested previews is undefined.
                stats["missedTargets"] = [x for x in stats["missedTargets"] if x != "activeRecall"]
            if cond in ("permuted", "crowded"):
                before = raw["novel"][host]["rows"]
                after = raw[cond][host]["rows"]
                stats["decisionsChanged"] = [i for i, (a, b) in enumerate(zip(before, after), 1)
                                             if pick(a, mapping[cond]) != pick(b)]
            if cond == "novel":
                changes = {k: [] for k in ("fixed", "regressed", "bothCorrect", "bothWrong")}
                for i, (case, before, flag) in enumerate(zip(cases, raw["prior"][host]["rows"], flags[host]), 1):
                    pair = (("bothWrong", "fixed"), ("regressed", "bothCorrect"))
                    changes[pair[t.classify(case, before)["correct"]][flag["correct"]]].append(i)
                stats["paired"] = changes
            hosts[host] = stats
        pairs = t.paired(*(raw[cond][h]["rows"] for h in t.HOSTS), *(flags[h] for h in t.HOSTS))
        analyses[cond] = {"hosts": hosts, "engineAgreement": pairs}
    return {"recording": expected, "conditions": analyses}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    op = parser.add_mutually_exclusive_group(required=True)
    for key in ("capture", "check", "score", "sources"):
        op.add_argument("--" + key, action="store_true")
    parser.add_argument("--godot", type=Path, default=t.ENGINE)
    parser.add_argument("--editor", type=Path, default=EDITOR)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--expect")
    parser.add_argument("--e", type=Path, default=HERE / "E")
    parser.add_argument("--d", type=Path, default=BENCH / "panels08/D")
    args = parser.parse_args()
    if args.sources:
        plan = spec()
        with TemporaryDirectory() as tmp:
            for v in ("baseline", "candidate"):
                runtime(plan, v, Path(tmp) / v)
        print("Both host versions verified")
        return
    paths = {"E": args.e, "D": args.d}
    if args.capture:
        require(args.out and not args.expect, "Choose new --out without expected results")
        record(args.out, args.godot, args.editor, paths)
        return
    out = args.out or DIR
    expected = args.expect or (HERE / "official.sha256").read_text("ascii").strip()
    summary = summarize(out, paths, expected)
    target = out / "summary.json"
    if args.score:
        write_new(target, encode(summary))
    else:
        require(target.read_bytes() == encode(summary), "Changed summary")
    for c in CONDITIONS:
        for host in t.HOSTS:
            result = summary["conditions"][c]["hosts"][host]
            scores = result["all"]
            print(c, host, " ".join(str(scores[k]["hits"]) + "/" + str(scores[k]["n"])
                  for k in ("exact", "activeRecall", "actionPrecision", "cancelRecall", "falseAction", "wrongAction")),
                  "P95(us)", scores["askUs"]["p95"], "changed", len(result.get("decisionsChanged", [])))


if __name__ == "__main__":
    main()
