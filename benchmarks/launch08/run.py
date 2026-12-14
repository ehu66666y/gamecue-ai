"""Version 0.8.0 release study. Record first, then open the answer key and compare."""
import argparse
from hashlib import sha256
import importlib.util
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unicodedata import normalize

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
sys.path.insert(0, str(BENCH))
import transfer_eval as t  # noqa: E402
from transfer_eval import read, require, digest, encode, write_new  # noqa: E402

OUTPUT = BENCH / "results/2026-12-14-launch08"
PANELS = {"G": HERE / "G", "F": BENCH / "confirmation08/F"}
CONDITIONS = {
    "prior": ("baseline", "G"), "novel": ("candidate", "G"),
    "permuted": ("candidate", "G"), "crowded": ("candidate", "G"),
    "ambiguous": ("candidate", "G"), "dense": ("candidate", "G"),
    "development": ("candidate", "F"),
}


def protocol():
    # Use the same transformation, SDK staging, host checks and metric code as F.
    # Both protocol modules are isolated from imports made by the review experiment.
    source = BENCH / "confirmation08/run.py"
    spec = importlib.util.spec_from_file_location("_launch_previous", source)
    earlier = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(earlier)
    lab = earlier.protocol()
    lab.HERE = HERE
    lab.SCRATCH = t.ROOT / ".artifacts/launch08/runner"
    lab.CONDITIONS = earlier.CONDITIONS = CONDITIONS
    earlier.PANELS = PANELS
    plan = lab.spec()
    require(plan["adapter"] == digest(Path(__file__)) and plan["previous"] == digest(source), "Scorer changed")
    require(plan["observer"] == digest(BENCH / "absence08/run.py"), "Observation protocol changed")
    require(plan["text"] == digest(HERE / "PROTOCOL.md"), "Written plan changed")
    index = HERE / "past.sha256"
    require(digest(index) == plan["prior"], "History changed")
    history = set(index.read_text("ascii").splitlines())
    words = read(PANELS["G"] / "masked.json")
    keys = {sha256("".join(c for c in normalize("NFKC", row[2]).casefold() if c.isalnum()).encode()).hexdigest()
            for row in words}
    require(len(history) == plan["priorSize"] and len(keys) == 256 and not keys & history, "Prompt overlap")
    return lab, earlier, plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group(required=True)
    for mode in ("sources", "capture", "score", "check"):
        actions.add_argument("--" + mode, action="store_true")
    parser.add_argument("--godot", type=Path, default=t.ENGINE)
    parser.add_argument("--editor", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--expect")
    args = parser.parse_args()
    lab, earlier, plan = protocol()
    if args.sources:
        with TemporaryDirectory() as tmp:
            for version in ("baseline", "candidate"):
                lab.runtime(plan, version, Path(tmp) / version)
        print("Both sets of command SDK files verified")
        return
    if args.capture:
        require(args.out and not args.expect, "Choose a new output directory")
        lab.record(args.out, args.godot, args.editor or lab.EDITOR, PANELS)
        return
    out = args.out or OUTPUT
    expected = args.expect or (HERE / "official.sha256").read_text("ascii").strip()
    summary = earlier.summarize(lab, out, plan, PANELS, expected)
    path = out / "summary.json"
    if args.score:
        write_new(path, encode(summary))
    else:
        require(path.read_bytes() == encode(summary), "Changed score")
    for name, results in summary["conditions"].items():
        for host in t.HOSTS:
            stats = results["hosts"][host]
            metrics = stats["all"]
            print(name, host, " ".join(f"{metrics[k]['hits']}/{metrics[k]['n']}" for k in
                  ("exact", "activeRecall", "actionPrecision", "cancelRecall", "falseAction", "wrongAction")),
                  "P95(us)", metrics["askUs"]["p95"], "changed", len(stats.get("decisionsChanged", [])))


if __name__ == "__main__":
    main()
