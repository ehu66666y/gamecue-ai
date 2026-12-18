"""Exercise Godot frame isolation on a verified, disposable SDK copy."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "Developer"))
import trials

# Same 1,202 outcomes as the previous reader on these observation fixtures.
EXPECTED = "b67c459fd550e1136815c91a615d154b840550a8a8fb90801dea02836368f320"


def run(kit, engine, name):
    with TemporaryDirectory(prefix="gamecue-observation-") as tmp:
        root = Path(tmp).resolve()
        shutil.copytree(kit / "Godot", root, dirs_exist_ok=True)
        shutil.copyfile(HERE / name, root / name)
        (root / "project.godot").write_text('config_version=5\n[application]\nconfig/name="Observation"\n',
                                           encoding="utf8")
        result = subprocess.run([engine, "--headless", "--quit", "--path", root,
                                 "--log-file", root / "test.log", "--script", "res://" + name],
                                cwd=root, env=dict(os.environ, APPDATA=tmp, LOCALAPPDATA=tmp),
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120)
        log = result.stdout.decode("utf8", "replace")
        reports = [s[7:] for s in log.splitlines() if s.startswith("REPORT:")]
        if result.returncode or "ERROR:" in log or len(reports) != 1:
            raise RuntimeError(name + "\n" + log[:1100])
        return json.loads(reports[0])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, required=True, help="built Developer folder")
    parser.add_argument("--engine", type=Path, required=True, help="Godot 4.8 console binary")
    parser.add_argument("--out", type=Path, help="new JSON report")
    args = parser.parse_args()
    if args.out and args.out.exists():
        parser.error("choose a new output file")
    engine = args.engine.resolve(strict=True)
    with trials.verified(args.kit / "DevKit") as (_, follow, kit):
        checks = run(kit, engine, "seal.gd")
        rows = run(kit, engine, "mutations.gd")
        summary = dict(kit=trials.field.KIT, assertions=checks, schedules=len(rows),
                       routes=dict(Counter(r[5] for r in rows)), decisions=sha256(follow.encode(rows)).hexdigest(),
                       simulatedWrites=sum(r[14] for r in rows), repeatSettlements=sum(r[11] for r in rows),
                       maxWrites=max(r[14] for r in rows))
        print(summary)
        if args.out:
            with args.out.open("x", encoding="utf8", newline="\n") as output:
                json.dump(summary, output, indent=2, sort_keys=True)
                output.write("\n")
        if (len(rows) != 1202 or checks != 278 or summary["decisions"] != EXPECTED
                or summary["simulatedWrites"] != 260 or summary["repeatSettlements"] or summary["maxWrites"] != 1):
            raise ValueError("Unexpected observation, veto or receipt behavior")


if __name__ == "__main__":
    main()
