"""Star Chimes. Offline verification or a new headless capture using a trusted Godot 4.8 build."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent
HOST, FIXTURES = HERE / "host", HERE / "fixtures"
RECORD = HERE.parent / "results" / "2026-12-14-chimes08"
ORIGINAL, PUBLISHED = RECORD / "original", RECORD / "replay"
ADDON = HERE.parents[1] / "godot" / "addons" / "gamecue_ai"
BUILD = "4.8.stable.official.6b1d9928d"
ORIGINAL_HASH = "60cc09d8efd6832330f8c59de0c962e77ed26107fe5162e45871411a4f12087e"
ADDITIONAL_HOSTS = {
    "optics.gd": "1be324e567f4b23de1566157eae9f4ad4c48614e7e589e904d48d888f0bbf718",
    "boundaries.gd": "4c8136576193b4e69a9e812a413243259845b559512983370db7cff77ec0052f",
    "stress.gd": "13e539bd8011be21ea464dd3add28cca4449ac199b0a99e1a5bf9c206e041be8",
}
SUITES = {"speech": 240, "main": 50, "optics": 18, "boundaries": 50, "stress": 1152}
LANGS = ("en", "zh-Hans")
SIZES = (1, 8, 32, 64, 96, 128)
EVENTS = ("stable", "stop", "obstructed", "revoked", "replaced", "expired", "retake", "stable")
REPORT_FILES = {"manifest.json", "summary.json"} | {name + ".jsonl" for name in SUITES}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "Duplicate JSON property")
    return result


def parse(text):
    return json.loads(text, object_pairs_hook=unique)


def read_rows(path):
    return [parse(row) for row in path.read_text(encoding="utf-8").splitlines()]


def encoded(value, pretty=False):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False,
                       indent=2 if pretty else None, separators=None if pretty else (",", ":")) + "\n").encode()


def verify_sources():
    # Original bytes live in two folders. Desktop-specific launch scripts are inert transcripts.
    manifest = ORIGINAL / "SHA256SUMS"
    require(digest(manifest) == ORIGINAL_HASH, "First-run manifest changed")
    mapping = {f"source/{name}": HOST / name for name in ("main.gd", "speech.gd", "project.godot")}
    mapping.update({name: FIXTURES / name for name in ("inputs.jsonl", "expected.jsonl", "vocabulary.json")})
    for old in ("README.md", "source/run.py", "source/freeze.py"):
        mapping[old] = ORIGINAL / "archive" / (Path(old).name + ".txt")
    mapping["raw/godot.log"] = ORIGINAL / "raw" / "godot.log.txt"
    for line in manifest.read_text(encoding="utf-8").splitlines():
        checksum, name = line.split("  ", 1)
        require(digest(mapping.get(name, ORIGINAL / name)) == checksum, "First-run file changed: " + name)
    for name, checksum in ADDITIONAL_HOSTS.items():
        require(digest(HOST / name) == checksum, "Additional host changed: " + name)
    return {name: digest(HOST / name) for name in ["project.godot", *(s + ".gd" for s in SUITES)]}


def records(output, name):
    lines = output.decode("utf-8").splitlines()
    require(lines and lines[0].startswith("Godot Engine v" + BUILD + " "), "Unexpected Godot build")
    body = [s for s in lines[1:] if s.strip()]
    require(len(body) == SUITES[name] + 1 and body[-1].startswith("CHIME_TOTAL ")
            and all(s.startswith("CHIME ") for s in body[:-1]), f"{name} missing rows or engine diagnostics")
    rows = [parse(s.removeprefix("CHIME ")) for s in body[:-1]]
    total = parse(body[-1].removeprefix("CHIME_TOTAL "))
    require(total["checked"] == len(rows) and total["failed"] == sum(r["pass"] is False for r in rows),
            f"{name} inconsistent total")
    return rows, total


def score_speech(rows):
    inputs, labels = (read_rows(FIXTURES / f) for f in ("inputs.jsonl", "expected.jsonl"))
    require(len(inputs) == len(labels) == len(rows) == 240, "Expected exactly 240 decisions")
    groups, intents, overall = defaultdict(Counter), defaultdict(Counter), Counter()
    normalized = []
    for i, (prompt, label, row) in enumerate(zip(inputs, labels, rows), 1):
        d = row["details"]
        key = (prompt["lang"], prompt["mode"], prompt["scene"])
        require((row["lang"], d["mode"], d["visibility"]) == key and row["case"] == label["case"]
                and prompt["id"] == label["id"] == i, f"Speech row {i} misaligned")
        # Use the actual confirmable suggestion. A clarification need not have one particular route.
        turn, expected = d["turn"], label["expected_target"]
        require(isinstance(turn.get("can_confirm"), bool), f"Missing preview status in row {i}")
        selected = turn.get("target", "") if turn["can_confirm"] else ""
        if turn["can_confirm"]:
            require(turn.get("route") == "preview" and selected in ("music.w", "music.e")
                    and turn.get("verb") == "annotate", f"Invalid preview in row {i}")
        status = "correct" if selected == expected else "wrong_preview" if selected else "miss"
        require((d["expected"], d["proposed"], d["status"]) == (expected, selected, status)
                and row["pass"] is (status != "wrong_preview") and row["writes"] == label["writes"] == 0,
                f"Speech row {i} disagrees with the host or wrote a note")
        for counts in (overall, groups["/".join(key)], intents[row["case"]]):
            counts.update({"rows": 1, "expected_previews": int(bool(expected)),
                           "correct": int(status == "correct"), "miss": int(status == "miss"),
                           "wrong_preview": int(status == "wrong_preview"),
                           "wrong_target": int(bool(expected and selected and selected != expected))})
        normalized.append({"id": i, "target": selected, "status": status, "turn": turn, "writes": row["writes"]})
    return {"overall": overall, "by_language_path_scene": groups, "by_intent": intents,
            "miss_ids": [r["id"] for r in normalized if r["status"] == "miss"],
            "wrong_preview_ids": [r["id"] for r in normalized if r["status"] == "wrong_preview"]}, normalized


def first_run():
    rows, total = records((ORIGINAL / "raw/console.txt").read_bytes(), "speech")
    require(rows == read_rows(ORIGINAL / "raw/samples.jsonl"), "Original console and rows differ")
    report, normalized = score_speech(rows)
    require(normalized == read_rows(ORIGINAL / "observed.jsonl") and total["failed"] == 56
            and report["overall"]["miss"] == 12 and report["overall"]["correct"] == 172,
            "First-run decisions differ from the frozen record")
    return report, normalized


def check_interactions(name, rows):
    cases = {
        "main": ("dual_local manual_stop other_listener_survives separate_views permission_revoked_and_restored "
                 "id_recycled expired retarget private callback stop_pending retired_callback").split(),
        "optics": ("open actual_occlusion anonymous_when_blocked unobstructed_neighbour turn_away memory_expired "
                   "permission_while_visible reused_label_and_id reselect_replacement").split(),
        "boundaries": ("callback_retarget callback_stop callback_expired callback_lost callback_permission "
                       "callback_generation callback_generation_only callback_changed_label callback_another_listener "
                       "shared_claim fresh_after_claim wrong_actor_receipt stop_invalid_coordinator "
                       "stop_invalid_direct reloaded").split(),
    }
    cases["main"] += [f"density_{n:03d}" for n in (1, 2, 7, 8, 9, 16, 32, 64, 96, 100, 112, 127, 128)]
    cases["boundaries"] += [f"crowded_{n:03d}" for n in (2, 7, 8, 9, 16, 32, 64, 100, 127, 128)]
    # Each suite restarts its in-memory journal at the start of each language or sub-world.
    writes = {
        "main": [0, 0, 1, 1, 1, 1, 1, 2, 2, 3, 3, 3, *range(1, 14)],
        "optics": [0, 0, 0, 1, 1, 1, 1, 1, 2],
        "boundaries": [1, *([0] * 8), 1, 2, 2, 0, 0, *([1] * 11)],
    }
    expected = [(lang, case, n) for lang in LANGS for case, n in zip(cases[name], writes[name], strict=True)]
    require([(r["lang"], r["case"], r["writes"]) for r in rows] == expected,
            f"{name} case sequence or journal mismatch")
    for row in rows:
        case, detail = row["case"], row["details"]
        require(row["pass"] is True, f"{name} failed {case}")
        if case.startswith("crowded_"):
            n = int(case[-3:])
            require(detail["visible"] == n and detail["first"]["route"] == "clarify"
                    and detail["requested"] is (n <= 8) and detail["last"]["target"] == "music.e",
                    f"Incorrect crowded result for {n} chimes")
        if case == "actual_occlusion":
            require((detail["io"], detail["sol"]) == (1, 2)
                    and detail["blocked"]["direction"] == "unknown", "Wrong occlusion result")


def check_stress(rows):
    times, pairs, deltas = [], {}, Counter()
    iterator = iter(rows)
    for lang, n, cached in product(LANGS, SIZES, (False, True)):
        generations, writes, warm = {"music.w": 1, "music.e": 1}, 0, []
        for i in range(48):
            row = next(iterator)
            detail = row["details"].copy()
            elapsed = detail.pop("us")
            require(type(elapsed) is int and elapsed >= 0, "Invalid duration")
            if i >= 8:
                warm.append(elapsed)
            event = EVENTS[i % len(EVENTS)]
            positive = event == "stable"
            actor = "io" if event == "obstructed" or i % 3 == 0 else "sol"
            target = "music.w" if n == 1 or event == "obstructed" or i % 3 == 1 else "music.e"
            writes += int(positive)
            expect = {"actor": actor, "target": target, "event": event, "accepted": True, "replayed": False,
                      "committed": positive, "generation": generations[target], "delta": int(positive), "n": n, "i": i}
            require(detail.pop("cached") is cached and row["lang"] == lang and row["case"] == "stress"
                    and row["pass"] is True and row["writes"] == writes and encoded(detail) == encoded(expect),
                    f"Unexpected stress outcome at {lang}, n={n}, cached={cached}, i={i}")
            if event == "replaced":
                generations[target] += 1
            deltas[event, detail["delta"]] += 1
            key, value = (lang, n, i), (detail, row["clock"], row["writes"])
            if cached:
                require(pairs.pop(key) == value, "Cached and raw behavior differ")
            else:
                pairs[key] = value
        warm.sort()
        times.append({"lang": lang, "n": n, "cached": cached, "samples": len(warm),
                      "p50_us": warm[19], "p95_us": warm[37]})
    require(not pairs, "Missing paired trials")
    return {"matching_pairs": len(rows) // 2, "single_writes": deltas["stable", 1],
            "interrupted_without_writes": {event: deltas[event, 0] for event in sorted(set(EVENTS) - {"stable"})},
            "timings": times}


def calculate(directory, hosts):
    meta = parse((directory / "manifest.json").read_text(encoding="utf-8"))
    require(meta["build"] == BUILD and meta["hosts"] == hosts and meta["original"] == ORIGINAL_HASH
            and meta["runner"] == digest(HERE / "run.py"), "Runner, engine build or source hashes differ")
    require(re.fullmatch("[0-9a-f]{64}", meta["engine_sha256"])
            and "perception.gd" in meta["addon"]
            and all(re.fullmatch(r"[a-zA-Z0-9_]+\.gd", k) and re.fullmatch("[0-9a-f]{64}", v)
                    for k, v in meta["addon"].items()), "Malformed runtime manifest")
    suites = {}
    for name, count in SUITES.items():
        rows = read_rows(directory / (name + ".jsonl"))
        total = meta["totals"][name]
        require(len(rows) == total["checked"] == count and total["failed"] == sum(r["pass"] is False for r in rows),
                f"Wrong totals for {name}")
        suites[name] = rows
    require(meta["totals"]["main"]["callbacks"] == 4 and meta["totals"]["boundaries"]["callbacks"] == 18
            and meta["totals"]["stress"]["sample_faults"] == 0, "Callback count or sampling failure")
    for name in ("main", "optics", "boundaries"):
        check_interactions(name, suites[name])
    stress = check_stress(suites["stress"])
    before, original = first_run()
    after, now = score_speech(suites["speech"])
    changes = defaultdict(list)
    audits = {"improved": [], "regressed": [], "still_unresolved": []}
    prompts, labels = (read_rows(FIXTURES / name) for name in ("inputs.jsonl", "expected.jsonl"))
    for first, current, prompt, label in zip(original, now, prompts, labels, strict=True):
        if first["status"] != current["status"]:
            changes[first["status"] + "_to_" + current["status"]].append(first["id"])
        if first["status"] == current["status"] == "correct":
            continue
        bucket = "regressed" if first["status"] == "correct" else (
            "improved" if current["status"] == "correct" else "still_unresolved")
        audits[bucket].append({**prompt, "case": label["case"], "expected": label["expected_target"],
                               "before": first["status"], "before_target": first["target"],
                               "after": current["status"], "after_target": current["target"]})
    goals = {"no_wrong_previews": not after["wrong_preview_ids"],
             "retained_every_original_success": not audits["regressed"],
             "no_misses": not after["miss_ids"]}
    return {"first_run": before, "replay": after, "changes_by_id": changes, "decisions": audits,
            "quality_goals": goals, "stress": stress,
            "interaction_checks": {name: len(rows) for name, rows in suites.items() if name != "speech"}}


def capture(engine, output, hosts):
    require(engine.is_file() and engine.suffix.lower() not in (".bat", ".cmd", ".ps1"),
            "Pass a verified Godot executable")
    require(not output.exists() and not output.is_symlink(), "Output already exists, choose a new directory")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="chimes-", dir=output.parent) as temp:
        work = Path(temp)
        home, project, data = work / "home", work / "project", work / "data"
        scripts = project / "addons" / "gamecue_ai"
        scripts.mkdir(parents=True)
        home.mkdir()
        data.mkdir()
        for key, checksum in hosts.items():
            shutil.copyfile(HOST / key, project / key)
            require(digest(project / key) == checksum, "The host changed during staging")
        for path in ADDON.glob("*.gd"):
            require(not path.is_symlink(), "Expected regular addon files")
            shutil.copyfile(path, scripts / path.name)
        addon = {p.name: digest(p) for p in scripts.glob("*.gd")}
        require("review_coordinator.gd" in addon and addon == {p.name: digest(p) for p in ADDON.glob("*.gd")},
                "Addon missing or changed during staging")
        env = {key: os.environ[key] for key in ("SYSTEMROOT", "WINDIR", "PATH", "LANG", "LC_ALL")
               if key in os.environ}
        for key in ("APPDATA", "LOCALAPPDATA", "HOME", "USERPROFILE", "TEMP", "TMP", "TMPDIR",
                    "XDG_CACHE_HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME"):
            env[key] = str(home)

        def godot(*args):
            return subprocess.run([str(engine), "--headless", *args], cwd=project, env=env, timeout=120,
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)

        version = godot("--version")
        require(version.returncode == 0 and version.stdout.decode().strip() == BUILD,
                "Use the official Godot " + BUILD + " build")
        totals = {}
        for name in SUITES:
            proc = godot("--path", str(project), "--log-file", str(work / (name + ".log")),
                         "--quit-after", "300", "--script", f"res://{name}.gd")
            rows, totals[name] = records(proc.stdout, name)
            # The original speech host exits 1 on wrong previews. Preserve adverse outcomes too.
            require(proc.returncode == int(totals[name]["failed"] > 0), f"Unexpected {name} exit")
            (data / (name + ".jsonl")).write_bytes(b"".join(encoded(row) for row in rows))
        metadata = {"build": BUILD, "engine_sha256": digest(engine), "original": ORIGINAL_HASH, "hosts": hosts,
                    "addon": addon, "runner": digest(HERE / "run.py"), "totals": totals}
        (data / "manifest.json").write_bytes(encoded(metadata, pretty=True))
        (data / "summary.json").write_bytes(encoded(calculate(data, hosts), pretty=True))
        checksums = "".join(f"{digest(data / key)}  {key}\n" for key in sorted(REPORT_FILES))
        (data / "SHA256SUMS").write_bytes(checksums.encode())
        output.mkdir(exist_ok=False)
        for name in REPORT_FILES | {"SHA256SUMS"}:
            shutil.copyfile(data / name, output / name)


def verify_report(directory, hosts, strict):
    checksums = "".join(f"{digest(directory / key)}  {key}\n" for key in sorted(REPORT_FILES))
    require((directory / "SHA256SUMS").read_bytes() == checksums.encode(), "Replay checksums differ")
    report = calculate(directory, hosts)
    require((directory / "summary.json").read_bytes() == encoded(report, pretty=True), "Summary differs")
    for side in ("first_run", "replay"):
        counts = report[side]["overall"]
        print(f"{side} correct={counts['correct']} miss={counts['miss']} wrong_preview={counts['wrong_preview']}")
    print("language/path/scene: original miss,wrong -> replay miss,wrong")
    groups = "by_language_path_scene"
    for key in sorted(report["first_run"][groups]):
        before, after = (report[side][groups][key] for side in ("first_run", "replay"))
        print(f"{key}: {before['miss']},{before['wrong_preview']} -> {after['miss']},{after['wrong_preview']}")
    print(f"Evidence verified for {sum(report['interaction_checks'].values())} interaction checks, "
          f"{report['stress']['matching_pairs']} raw/cache pairs and both 240-row records.")
    for goal, met in report["quality_goals"].items():
        print(goal, "met" if met else "UNMET")
    for bucket, decisions in report["decisions"].items():
        print(bucket, len(decisions), [row["id"] for row in decisions])
    for row in report["decisions"]["regressed"]:
        print("regression", row["id"], row["lang"], row["mode"], row["scene"], row["case"], row["after"])
    if strict:
        require(not report["replay"]["wrong_preview_ids"] and not report["decisions"]["regressed"],
                "Wrong preview or loss of an originally correct decision")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    command = parser.add_mutually_exclusive_group(required=True)
    command.add_argument("--check", type=Path, nargs="?", const=PUBLISHED, metavar="REPORT",
                         help="Recompute the archived scores or another capture without Godot")
    command.add_argument("--capture", type=Path, metavar="NEW_DIR", help="Record a fresh run in a new directory")
    parser.add_argument("--godot", type=Path, help="Explicit trusted Godot 4.8 stable executable")
    parser.add_argument("--require-no-regressions", action="store_true",
                        help="Also fail on any wrong preview or loss of any originally correct decision")
    args = parser.parse_args()
    if bool(args.capture) != bool(args.godot):
        parser.error("Use --godot only together with --capture")
    hosts = verify_sources()
    directory = (args.check or args.capture).absolute()
    if args.capture:
        capture(args.godot.resolve(strict=True), directory, hosts)
    verify_report(directory, hosts, args.require_no_regressions)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError, KeyError, subprocess.TimeoutExpired) as error:
        print("Star Chimes verification failed:", error, file=sys.stderr)
        raise SystemExit(1)
