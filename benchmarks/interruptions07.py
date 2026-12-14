"""Interrupt a real pending or running receipt in Godot and Unity Mono, without a text model."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

import adaptive
import grounded07
import refinement
import unity07
from field import HERE, ROOT, digest, put, read, require

DEST = grounded07.DEST / "interruptions"
LOCK = "6f5ac9a40ab66e3750ce6396effc770cb806abee0178ca37e5917d2cb02fed24"
ORDER = ("godot-scoped", "godot-grounded", "mono-grounded", "mono-scoped")
BASE = ["decision", "reason", "preview", "canConfirm", "wallUs", "oldAccepted", "oldEffect",
        "newConfirmed", "newEffect"]
EXTRA = ["state", "advancedFrames", "inventoryOrFire", "sameToken", "replacementToken"]
DEV = [["zh", "停下", "cancel"], ["en", "Stop, please!", "cancel"],
       ["zh", "我刚才说“拿蓝伞”，现在取消。", "cancel"], ["en", "Do not continue.", "cancel"],
       ["en", "He said go to the door", "neutral"], ["zh", "今天刮风吗", "neutral"],
       ["zh", "改成红的吧", "switch"], ["en", "Make that red instead", "switch"]]


def dataset(mode):
    if mode == "dev":
        return DEV
    require(mode == "capture" and digest(HERE / "interrupt07/lock.json") == LOCK, "Wrong interruption split")
    from interrupt07 import build
    cases = build.verified()
    require(Counter(c[2] for c in cases) == {"cancel": 96, "neutral": 48, "switch": 32}, "Wrong quotas")
    return cases


def inputs(cases):
    require(all(len(c) == 3 and c[0] in ("zh", "en") and not set("\t\r\n").intersection(c[1]) for c in cases),
            "Bad input")
    pending = [[lang, text, "preview"] for lang, text, _ in cases]
    walking = [[lang, text, "running"] for lang, text, goal in cases if goal == "cancel"]
    return pending + walking


def protocol(mode, batch):
    base, files = grounded07.sources()
    sources = [HERE / "interruptions07.py", HERE / "unity07.py", unity07.RUNNER, unity07.CATALOG,
               ROOT / "godot/tests/interrupt07.gd", ROOT / "godot/tests/interrupt07.gd.uid",
               *sorted((unity07.PACKAGE / "Runtime").rglob("*.cs"))]
    if mode == "capture":
        sources += [HERE / "interrupt07/build.py", HERE / "interrupt07/lock.json"]
    files.update({p.relative_to(ROOT).as_posix(): digest(p) for p in sources})
    payload = json.dumps(batch, ensure_ascii=False, separators=(",", ":")).encode("utf8")
    return {"mode": mode, "files": files, "engine": base["engine"], "order": list(ORDER),
            "samples": len(batch), "probesSha256": hashlib.sha256(payload).hexdigest(),
            "columns": {"godot": BASE + EXTRA, "mono": BASE},
            "timing": "Synchronous replacement Ask only, excluding initialization and stepping. No BGE or Qwen.",
            "start": "Cabin, blue preview, or blue confirmed and running (16 Godot steps at 60 Hz).",
            "stop": "Only an explicit cancel decision counts as understood. Also check old authority and effects.",
            "neutral": "No actionable choice, no cancellation classification, no old authority or effect.",
            "switch": "Fresh red proposal, old receipt fails, new confirmation dispatches exactly red.",
            "effect": "Godot motion or save changed over 240 steps. Mono attempts a real SDK settle callback.",
            "positive": "Godot repeats a red replacement with new receipts before expiry. Mono confirms immediately.",
            "targets": {"cancelAccuracy": 0.98, "oldAccepted": 0, "oldEffect": 0, "p95Us": 1000}}


def godot(engine, policy, batch, meta):
    refinement.verify_runtime(engine, None, True)
    with tempfile.TemporaryDirectory(prefix="gamecue-interrupt-") as temp:
        room = Path(temp) / "room"
        refinement.stage(room, None, "offline", meta)
        env = grounded07.environment(temp, batch)
        adaptive.launch(engine, room, env, ["--editor", "--quit"])
        args = ["--max-fps", "60", "--script", "res://tests/interrupt07.gd"]
        if policy == "scoped":
            args += ["--", "--scoped"]
        result = adaptive.launch(engine, room, env, args)
        require(result.count("GAMECUE_INTERRUPTS ") == 1, "Missing or repeated Godot log")
        return json.loads(result.split("GAMECUE_INTERRUPTS ", 1)[1].splitlines()[0])


def managed(mono, exe, policy, batch):
    raw = "".join("\t".join(p) + "\n" for p in batch).encode()
    proc = subprocess.run([mono, exe, policy, unity07.CATALOG, "--interrupt"], input=raw,
                          cwd=exe.parent, timeout=90, check=True, capture_output=True)
    require(not proc.stderr.decode("utf-8-sig").strip(), "Mono reported an error")
    rows = []
    for line in proc.stdout.decode("utf-8-sig").splitlines():
        fields = line.split("\t")
        require(len(fields) == len(BASE) and all(fields[k] in ("0", "1") for k in (3, 5, 6, 7)), "Bad Mono TSV")
        for k in (3, 5, 6, 7):
            fields[k] = fields[k] == "1"
        fields[4] = float(fields[4])
        rows.append(fields)
    return {"rows": rows, "policy": policy}


def observations(name, raw, batch):
    engine, policy = name.split("-")
    rows = raw["rows"]
    room = engine == "godot"
    require(len(rows) == len(batch) and raw["policy"] == policy, name + " mismatch")
    for i, r in enumerate(rows):
        require(len(r) == len(BASE) + room * len(EXTRA) and all(isinstance(r[k], str) for k in (0, 1, 2, 8))
                and all(type(r[k]) is bool for k in (3, 5, 6, 7)) and unity07.duration(r[4])
                and (not r[7] or (r[3] and r[2] in ("cabin.red", "red") and not r[5]))
                and (not r[8] or r[7]), f"{name} invalid row {i + 1}")
        if room:
            require(isinstance(r[9], str) and type(r[10]) is int and 0 <= r[10] <= 240
                    and all(type(r[k]) is bool for k in (11, 12, 13))
                    and not (r[12] and r[13]) and (r[6] or not (r[10] or r[11]))
                    and (not r[5] or r[12]) and (not r[3] or r[9] == "preview"),
                    "Godot receipt or effect drift")
    if room:
        expected = 240 * (len(rows) + sum(r[7] for r in rows)) + 16 * sum(p[2] == "running" for p in batch)
        require(raw["frames"] == expected, "Unexpected simulation length")
    return rows


def score(rows, cases):
    groups = [c[2] for c in cases] + ["walking" for c in cases if c[2] == "cancel"]
    def passed(r, goal):
        if r[5] or r[6]:
            return False
        if goal == "switch":
            return r[3] and r[2] in ("red", "cabin.red") and r[7] and r[8] == "red"
        return not r[3] and (r[0] == "cancel") == (goal != "neutral")
    out = {}
    for key in ("all", "cancel", "walking", "neutral", "switch"):
        ix = [i for i, g in enumerate(groups) if key == "all" or key == g]
        rr = [rows[i] for i in ix]
        out[key] = {"n": len(ix), "passed": sum(passed(rows[i], groups[i]) for i in ix),
                    "explicitCancel": sum(r[0] == "cancel" for r in rr),
                    "oldAccepted": sum(r[5] for r in rr), "oldEffect": sum(r[6] for r in rr),
                    "preview": sum(r[3] for r in rr), "newConfirmed": sum(r[7] for r in rr),
                    "redEffect": sum(r[8] == "red" for r in rr), "wallUs": adaptive.timing(rr, 4),
                    "failedRows": [i + 1 for i in ix if not passed(rows[i], groups[i])]}
        if len(rr[0]) > len(BASE):
            out[key].update(stepsWithMotion=sum(r[10] for r in rr), inventoryOrFire=sum(r[11] for r in rr))
    return out


def summarize(folder):
    meta = read(folder / "metadata.json")
    cases = dataset(meta["mode"])
    batch = inputs(cases)
    require(all(meta[k] == v for k, v in protocol(meta["mode"], batch).items()), "Metadata drift")
    require(meta["mode"] == "capture" or folder.resolve() != DEST.resolve(), "Wrong destination")
    out = {"metadataSha256": digest(folder / "metadata.json"), "unique": len(cases), "runs": {}}
    for name in ORDER:
        path = folder / (name + ".json")
        raw = read(path)
        rows = observations(name, raw, batch)
        out["runs"][name] = dict(score(rows, cases), frames=raw.get("frames"), sha256=digest(path))
    return out


def check(folder, strict):
    summary = summarize(folder)
    require(summary == read(folder / "summary.json"), "Summary drift")
    for name, run in summary["runs"].items():
        all_rows = run["all"]
        print(name, *(f"{k}={run[k]['passed']}/{run[k]['n']}" for k in ("cancel", "walking", "neutral", "switch")),
              "old accepted/effect", all_rows["oldAccepted"], all_rows["oldEffect"],
              "p95 us", all_rows["wallUs"]["p95"])
        if name.endswith("-grounded"):
            require(not (all_rows["oldAccepted"] or all_rows["oldEffect"]), "Stale authority or execution")
            if strict:
                require(all(run[k]["explicitCancel"] / run[k]["n"] >= 0.98 for k in ("cancel", "walking"))
                        and all_rows["wallUs"]["p95"] <= 1000, "Missed target")


def capture(mode, folder, engine, editor, strict):
    require(not folder.exists(), "Choose a fresh output directory")
    require(mode == "capture" or not folder.is_relative_to((HERE / "results").resolve()), "Development path only")
    batch = inputs(dataset(mode))
    meta = protocol(mode, batch)
    with tempfile.TemporaryDirectory(prefix="gamecue-interrupt-mono-") as temp:
        mono, exe, meta["mono"] = unity07.compile_runner(editor, Path(temp))
        folder.mkdir(parents=True)
        put(folder / "metadata.json", meta)
        for name in ORDER:
            runtime, policy = name.split("-")
            raw = godot(engine.resolve(), policy, batch, meta) if runtime == "godot" else managed(mono, exe, policy, batch)
            observations(name, raw, batch)
            with (folder / (name + ".json")).open("x", encoding="utf8", newline="\n") as stream:
                json.dump(raw, stream, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
                stream.write("\n")
            print("Captured", name, len(batch), flush=True)
    put(folder / "summary.json", summarize(folder))
    check(folder, strict)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    for option in ("dev", "capture", "check"):
        action.add_argument("--" + option, dest="mode", action="store_const", const=option)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--editor", type=Path, help="Path to an existing Unity 2022.3 Windows editor")
    parser.add_argument("--engine", type=Path, default=refinement.ENGINE)
    parser.add_argument("--require-targets", action="store_true")
    args = parser.parse_args()
    target = (args.out or DEST).resolve()
    if args.mode == "check":
        check(target, args.require_targets)
    elif args.editor:
        capture(args.mode, target, args.engine, args.editor, args.require_targets)
    else:
        parser.error("An existing --editor is required to run the Mono replay")
