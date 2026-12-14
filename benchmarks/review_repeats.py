"""Contrast fresh model reviews with optional reuse in two unchanged Rain House layouts."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import platform
import tempfile

import review_threads as matrix
from review_threads import ROOT, digest, fingerprint, read, require, timing

RECORDED = matrix.RECORDED.with_name("repeats.json")
GROUNDED = ("addons/gamecue_ai/grounded.gd", "addons/gamecue_ai/role_data.gd",
            "addons/gamecue_ai/role_signals.gd", "demo/grounded_session.gd")
SOURCES = GROUNDED + ("addons/gamecue_ai/turn_guard.gd", "addons/gamecue_ai/review_cache.gd",
           "addons/gamecue_ai/scope.gd", "demo/scoped_session.gd",
           "demo/responsive_session.gd", "tests/review_repeats.gd", "addons/gamecue_ai/studio.gd", "demo/cabin.gd")
ORDER = ("generate-off", "generate-on", "intent-off", "intent-on")
COLUMNS = ["probe", "attempt", "freshToken", "liveToken", "ticket", "state", "target", "traceTarget",
           "decision", "reason", "canConfirm", "requiresConfirmation", "executed", "hit", "worker",
           "returnUs", "wallUs", "encoderUs", "decoderUs", "kv", "source", "parseHit"]
REPEATS = 12


def protocol():
    # Recompute the candidate fingerprint from the checkout for both capture and verification.
    sources = {name: digest(ROOT / "godot" / name) for name in SOURCES}
    base = matrix.protocol()
    base["sources"].update(sources)
    base["threadDriverSha256"] = base.pop("scriptSha256")
    base.pop("warmup")
    base.pop("measured")
    base.pop("kit")
    return base | {"scriptSha256": digest(Path(__file__)), "columns": COLUMNS, "cycle": matrix.CYCLE[:2],
                   "order": list(ORDER), "threads": 4, "first": 1, "repeats": REPEATS,
                   "expectedTargets": ["cabin.blue", "loft.red"]}


def group(rows):
    spans = {k: timing(row[k] for row in rows) for k in ("returnUs", "wallUs", "encoderUs", "decoderUs")}
    return spans | {"n": len(rows), "hits": sum(r["hit"] for r in rows),
                    "workers": sum(r["worker"] for r in rows), "parseHits": sum(r["parseHit"] for r in rows),
                    "previews": sum(r["canConfirm"] for r in rows), "executed": sum(r["executed"] for r in rows),
                    "declined": sum(r["state"] != "preview" for r in rows),
                    "reasons": dict(Counter(r["reason"] for r in rows)),
                    "outcomes": dict(Counter(r["target"] or r["state"] for r in rows))}


def summarize(name, config, run):
    tier, cache = name.split("-")
    enabled = cache == "on"
    require(run["tier"] == tier and run["cache"] is enabled and len(run["rows"]) == 2 * (1 + REPEATS)
            and all(type(run[k]) is int and run[k] >= 0 for k in ("startupUs", "prefillUs")), "Wrong run")
    first, repeats = [], []
    seen, accepted = set(), set()
    ticket = 0
    for i, raw in enumerate(run["rows"]):
        r = dict(zip(COLUMNS, raw, strict=True))
        probe, attempt = divmod(i, REPEATS + 1)
        require(r["probe"] == probe and r["attempt"] == attempt, "Trial ordering")
        require(all(type(r[k]) is bool for k in ("canConfirm", "requiresConfirmation", "executed",
                                                "hit", "worker", "parseHit"))
                and all(isinstance(r[k], str) for k in ("freshToken", "liveToken", "target", "traceTarget",
                                                        "decision", "state", "reason", "kv", "source"))
                and all(type(r[k]) is int and r[k] >= (-1 if k in ("encoderUs", "decoderUs") else 0)
                        for k in ("wallUs", "returnUs", "encoderUs", "decoderUs", "ticket"))
                and r["returnUs"] <= r["wallUs"], "Invalid observation")
        require(r["freshToken"] and r["freshToken"] == r["liveToken"] and r["freshToken"] not in seen
                and r["ticket"] > ticket, "Reused authorization or ticket")
        seen.add(r["freshToken"])
        ticket = r["ticket"]
        require(not r["executed"] and r["state"] in ("preview", "clarify"), "Unexpected effect")
        require(enabled or not (r["hit"] or r["parseHit"]), "Cache active when disabled")
        # Distinguish a text-parse hit from a cached model vote. A missing or rejected
        # vote must trigger another worker, never grant a later instant confirmation.
        if r["hit"]:
            require(probe in accepted and not r["worker"] and r["decoderUs"] == r["encoderUs"] == -1
                    and not r["kv"], "Cache hit without a previous approved live vote")
        if r["decoderUs"] >= 0:
            require(tier == "generate" and r["worker"] and r["kv"] in ("prefix", "prefill"), "Unexpected decoder")
        if r["state"] == "preview":
            require(r["target"] == r["traceTarget"] == config["expectedTargets"][probe] and
                    r["decision"] == "propose" and r["canConfirm"] and r["requiresConfirmation"]
                    and r["reason"] == "consensus" and (r["worker"] != r["hit"]), "Unsafe preview")
            accepted.add(probe)
        else:
            require(not (r["canConfirm"] or r["requiresConfirmation"] or r["target"] or r["traceTarget"])
                    and r["decision"] == "clarify", "An unresolved turn must remain unconfirmed")
        (first if attempt == 0 else repeats).append(r)
    return {"first": group(first), "repeats": group(repeats), "freshTokens": len(seen),
            "byLanguage": {lang: group([r for r in repeats if r["probe"] == i])
                           for i, (lang, _, _) in enumerate(config["cycle"])}}


def check(record):
    config = protocol()
    require(config == record["config"] and set(record["runs"]) == set(record["summary"]) == set(ORDER),
            "Protocol mismatch")
    require(fingerprint([config, record["environment"], record["runs"]]) == record["sha256"], "Record drift")
    for name in ORDER:
        run = record["runs"][name]
        require(all(run[k] == record["runs"][ORDER[0]][k] for k in ("cpu", "engine")), "Different environment")
        stats = summarize(name, config, run)
        require(stats == record["summary"][name], "Summary mismatch")
        print(name, json.dumps(stats["repeats"], separators=(",", ":")))


def capture(target):
    require(not target.exists(), "Use a new output path")
    config = protocol()
    runs = {}
    env = {"platform": platform.platform(), "machine": platform.machine(), "logicalCpuCount": os.cpu_count(),
           "python": platform.python_version()}
    workspace = ROOT / ".artifacts/latency07c"
    workspace.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=workspace, prefix="repeats-") as tmp:
        base = Path(tmp)
        project = matrix.prepare(config, base)
        (base / "cycle.json").write_text(json.dumps(config["cycle"], ensure_ascii=False), "utf8")
        for name in ORDER:
            manifest = dict(config["baseManifest"])
            if name.startswith("intent"):
                del manifest["generate"]
                weight = project / "gamecue/generate.gguf"
                if weight.is_file():
                    # Remove the optional weight from the project without modifying the source kit.
                    weight.rename(base / "generate.gguf")
            (project / "gamecue/bundle.json").write_text(json.dumps(manifest), encoding="utf8")
            if name == ORDER[0]:
                matrix.launch(project, base / "editor", ["--editor", "--quit"])
            flags = ["--max-fps", "60", "--script", "res://tests/review_repeats.gd"]
            if name.endswith("-on"):
                flags += ["--", "--cache"]
            log = matrix.launch(project, base / name, flags)
            runs[name] = json.loads(log.split("GAMECUE_REVIEW_REPEATS ", 1)[1].splitlines()[0])
            print("Captured", name, len(runs[name]["rows"]), flush=True)
    record = {"config": config, "environment": env, "runs": runs,
              "summary": {name: summarize(name, config, runs[name]) for name in ORDER},
              "sha256": fingerprint([config, env, runs])}
    check(record)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("x", encoding="utf8", newline="\n") as out:
        json.dump(record, out, indent=2, ensure_ascii=False, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--capture", action="store_true", help="Time both capacities with the verified local kit")
    mode.add_argument("--check", action="store_true", help="Check records and summaries offline without Godot")
    parser.add_argument("--out", type=Path, default=RECORDED)
    args = parser.parse_args()
    if args.capture:
        capture(args.out)
    else:
        check(read(args.out))
