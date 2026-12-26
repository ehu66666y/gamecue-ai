"""Separate authoring, blind prediction, sealing, offline scoring and full replay."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

import ledger
from ledger import PANELS, HOSTS, JOBS, check, digest, encode, hashes, load, read, save, write
import runtime
import scores


def arguments():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    for action in ("freeze", "screen", "commit", "capture", "seal", "score", "verify", "run", "replay", "dry-run"):
        p = commands.add_parser(action)
        p.add_argument("--study", type=Path, required=True)
        if action in ("freeze", "capture", "run", "replay", "dry-run"):
            p.add_argument("--developer", type=Path, required=True, help="the complete Developer folder")
        if action in ("freeze", "dry-run"):
            p.add_argument("--deny", type=Path, action="append", default=[], required=action == "freeze",
                           help="merge a scene/text hash table, repeatable")
        if action in ("capture", "screen"):
            p.add_argument("--panel", choices=PANELS, required=action == "capture")
        if action == "capture":
            p.add_argument("--host", choices=HOSTS, required=True)
            p.add_argument("--retry-reason", help="explain an incomplete, unsealed infrastructure failure")
        if action in ("capture", "run", "replay", "dry-run"):
            p.add_argument("--engine", type=Path, required=action != "capture")
            p.add_argument("--editor", type=Path, required=action != "capture")
        if action in ("verify", "replay"):
            p.add_argument("--pin", help="external SHA-256 of the final SHA256SUMS.txt")
        if action in ("score", "verify", "run", "replay", "dry-run"):
            p.add_argument("--require-pass", action="store_true", help="return 2 on a missed qualification gate")
        if action == "replay":
            p.add_argument("--out", type=Path, required=True, help="fresh folder outside the sealed study")
        if action == "dry-run":
            p.add_argument("--replay-out", type=Path, help="also launch a second full, non-grading replay")
    return cli.parse_args()


def rehearse(root, args):
    # Rehearsals cannot be relabelled as prospective measurements.
    source = ledger.PUBLIC / "3op"
    ledger.freeze(root, args.developer, args.deny, rehearsal=True)
    commitments = load(source, "commitments.json")
    for old, panel in zip(("O", "P"), PANELS, strict=True):
        check(hashes(source / old, ledger.FILES) == commitments[old], "changed published fixtures")
        for name in ledger.FILES:
            dest = root / panel / name
            dest.parent.mkdir(exist_ok=True, parents=True)
            write(dest, read(source / old, name))
    ledger.commit(root)


def run(root, args):
    # No auto-retry, no replacement of a previous run. A manual recovery must
    # identify the incomplete job and give a reason before this can resume.
    for panel in PANELS:
        for host in HOSTS:
            jobs = runtime.attempts(root / "predictions" / panel / host)
            if jobs and (jobs[-1] / "seal.json").exists():
                continue
            runtime.capture(root, args.developer, panel, host, args.engine, args.editor)
    if not (root / "evidence.json").exists():
        runtime.seal(root)
    if not (root / "SHA256SUMS.txt").exists():
        scores.score(root)
    return scores.score(root, verify=True)


def replay(root, args, output):
    # Recomputed timing is diagnostic. Qualification always uses the
    # originally sealed cold readings, including any long initial call.
    passed = scores.score(root, verify=True, pin=getattr(args, "pin", None))
    original = runtime.sealed(root)
    lock, public = ledger.committed(root)
    output = output.resolve()
    check(not output.is_relative_to(root), "use a replay folder outside the original study")
    output.mkdir(exist_ok=False, parents=True)
    differences = 0
    summary = {"sourceLedger": digest(read(root, "SHA256SUMS.txt")), "jobs": {}}
    with runtime.harness(root, args.developer) as (follow, files):
        for panel in PANELS:
            for host in HOSTS:
                folder = output / panel / host
                folder.mkdir(parents=True)
                save(folder / "attempt.json", {"panel": panel, "host": host, "lock": lock, "retryReason": None})
                try:
                    pin = runtime.capture_job(folder, follow, files, lock, panel, host, public[panel],
                                              args.engine, args.editor)
                    current = runtime.inspect_job(folder, lock, panel, host, public[panel])
                except BaseException as exc:
                    save(folder / "failure.json", {"error": type(exc).__name__})
                    raise
                stats = {"seal": pin}
                for kind in JOBS:
                    info, before = original[panel, host][kind]
                    fresh, actual = current[kind]
                    check(fresh["payload"] == info["payload"], "replay input mismatch")
                    changed = scores.changed(before, actual)
                    differences += len(changed)
                    first_batch = actual[256:352] if kind == "port" else actual[:256]
                    stats[kind] = {**scores.distribution(fresh, first_batch), "rows": len(actual),
                                   "changedRows": changed, "inputSHA256": info["payload"],
                                   "nonTimingSHA256": digest(encode([r[:-1] for r in actual]))}
                summary["jobs"][f"{panel}/{host}"] = stats
    summary["differences"] = differences
    print("replay", save(output / "comparison.json", summary), "changed rows", differences, flush=True)
    check(differences == 0, "non-timing differences, see comparison.json")
    return passed


def main():
    args = arguments()
    action, root = args.command, args.study.resolve()
    passed = True
    if action == "freeze":
        ledger.freeze(root, args.developer, args.deny)
    elif action == "screen":
        groups = ledger.screen(root, (args.panel,) if args.panel else PANELS)
        for panel, (worlds, first, follow) in groups.items():
            print("public inputs", panel, len(worlds), len(first), len(follow))
    elif action == "commit":
        ledger.commit(root)
    elif action == "capture":
        runtime.capture(root, args.developer, args.panel, args.host, args.engine, args.editor,
                        retry=args.retry_reason)
    elif action == "seal":
        runtime.seal(root)
    elif action in ("score", "verify"):
        passed = scores.score(root, verify=action == "verify", pin=getattr(args, "pin", None))
    elif action in ("run", "dry-run"):
        if action == "dry-run":
            rehearse(root, args)
        passed = run(root, args)
        if getattr(args, "replay_out", None):
            replay(root, args, args.replay_out)
    elif action == "replay":
        passed = replay(root, args, args.out)
    if not passed and getattr(args, "require_pass", False):
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
