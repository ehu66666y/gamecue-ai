"""Run the bundled two-bell tutorial. No model server, downloads or player logs."""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import trials


def main():
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("--out", type=Path, required=True, help="a new JSON file")
    cmd.add_argument("--engine", type=Path, help="also run a local Godot console binary")
    cmd.add_argument("--editor", type=Path, help="also run the Mono toolchain from Unity")
    cmd.add_argument("--require-timing", action="store_true", help="also gate this small sample at 1 ms P95")
    args = cmd.parse_args()
    trials.require(not args.out.exists(), "choose a new report file")
    hosts = ["dotnet"] + (["godot"] if args.engine else []) + (["unity"] if args.editor else [])
    data = trials.load(HERE / "field/orders.json")
    with trials.verified(HERE / "DevKit") as (reader, follow, root):
        trials.require(len(data["cases"]) == 24 and len(follow.MODES) == 16, "changed tutorial")
        public, private = trials.prepare(reader, follow, data, hosts, 100, 1000)
        recorded = trials.capture(reader, follow, root, public, args.engine, args.editor)
        report = trials.score(reader, follow, public, private, recorded, trials.pin(trials.encode(recorded)))
    trials.save(args.out, report)
    failed = []
    for name in hosts:
        rec = report["hosts"][name]
        stats = rec["counts"]
        print(name, rec["bothCorrect"], "of 24 complete conversations.",
              stats["falsePreviews"], "unsolicited.",
              stats["missedStops"], "missed stops.",
              "P95 (us)", rec["time"]["p95Us"])
        for key, passed in rec["checks"].items():
            if passed:
                continue
            print(name, "missed", key)
            if key != "p95" or args.require_timing:
                failed.append((name,key))
    if failed:
        raise SystemExit(f"Failed checks {failed}")


if __name__ == "__main__":
    main()
