"""Replay complete conversations. Never pass a reference answer to a game engine."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
EVENTS = {"read", "stop", "new_object", "replace_mid_input", "late_draft", "timeout",
          "commit", "reserve", "deny", "late_deny", "interrupt", "replace_after",
          "first_button", "back_button", "reconfigure"}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def scripts(files, follow):
    drivers = follow.source(files)
    for lang, cut, end in [("gd", "\tvar rows := []", "\tvar sink :="),
                           ("cs", "        int tick = 0;", "        using (Stream sink")]:
        key = "probes/reader." + lang
        code = drivers[key].decode()
        body = (HERE / ("stream." + lang + ".inc")).read_text("utf8")
        drivers[key] = (code[:code.index(cut)] + body + "\n" + code[code.index(end):]).encode()
    return {**files, **drivers}


def prepare(run, worlds, streams):
    prompts, schedule, expected = [], [], []
    for stream in streams:
        steps = stream["steps"]
        limit = stream.get("limit", 6)
        require(steps and type(limit) is int and 2 <= limit <= 16, "Empty stream or invalid limit")
        for index, step in enumerate(steps):
            text, event, route, verb, target = step
            require(event in EVENTS, "Unknown event")
            require(route == "preview" and verb and target or
                    route in ("none","clarify","cancel","stale") and verb == target == "", "Invalid answer")
            prompts.append([stream["world"], stream.get("lang", "mixed"), text,
                            "" if index else stream.get("offer","")])
            schedule.append(["" if index else str(limit), event])
            expected.append((stream["id"], index + 1, event, [route, verb, target]))
    payload, _ = run.dataset({"worlds":worlds,"cases":prompts})
    for turn, options in zip(payload["turns"], schedule, strict=True):
        turn.extend(options)
    return payload, expected


def score(trace, expected):
    errors, writes, correct = [], 0, 0
    for r, (name, index, event, want) in zip(trace["rows"], expected, strict=True):
        actual = [r["route"], r["verb"], r["target"]]
        is_preview = want[0] == "preview"
        reserved = is_preview and event in {"reserve", "commit", "late_deny", "interrupt", "replace_after"}
        effect = is_preview and event == "commit"
        writes += r["writes"]
        if (actual == want and not r["stale"] and not r["repeated"]
                and r["hasToken"] == is_preview and r["canConfirm"] == is_preview
                and r["accepted"] == reserved and r["settled"] == effect
                and r["writes"] == int(effect)
                and [r["writtenVerb"],r["writtenTarget"]] == (want[1:] if effect else ["",""])):
            correct += 1
        else:
            errors.append((name, index, want, actual, r["reason"], r["writes"], r["stale"]))
    print(trace["host"], "stream steps", correct, "/", len(expected), "verified writes", writes)
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--developer", type=Path, default=HERE.parent)
    parser.add_argument("--data", type=Path, default=HERE / "streams.json")
    parser.add_argument("--engine", type=Path)
    parser.add_argument("--editor", type=Path)
    parser.add_argument("--out", type=Path, help="Optional fresh directory for predictions without transcripts")
    parser.add_argument("--host", choices=["dotnet", "godot", "unity"])
    args = parser.parse_args()
    if args.out:
        args.out.mkdir(parents=True)
    root = args.developer.resolve(strict=True)
    sys.path.insert(0, str(root))
    import trials
    data = trials.load(args.data)
    hosts = [args.host] if args.host else ["dotnet"] + (["godot"] if args.engine else []) + (["unity"] if args.editor else [])
    with trials.verified(root/"DevKit") as (_, follow, kit):
        files = scripts(follow.load_files(kit), follow)
        errors = []
        with follow.runner(files,dialogue=False) as run:
            batch, expected = prepare(run, data["worlds"], data["streams"])
            for host in hosts:
                trace = run.launch(host,batch,args.engine,args.editor)
                if args.out:
                    trials.save(args.out / (host + ".json"), trace)
                errors.extend(score(trace,expected))
        if errors:
            for row in errors[:12]:
                print(*row)
            raise SystemExit(f"{len(errors)} mismatches")


if __name__ == "__main__":
    main()
