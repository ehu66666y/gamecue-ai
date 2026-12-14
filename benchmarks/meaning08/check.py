"""Audit the S study offline. Only archived observations are scored."""
import argparse
from collections import Counter
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from unicodedata import normalize

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
ROOT = BENCH.parent
OUT = BENCH / "results/2026-12-14-meaning08"
sys.path[:0] = [str(BENCH / "advice08"), str(BENCH)]
import audit  # noqa: E402
from run import commitment  # noqa: E402
from scoring import score  # noqa: E402
from transfer_eval import digest, read, require  # noqa: E402

PLAN = "3860942874e07bfdd7aa9b12139d9b09207c23a6065beeac8cac847462432601"
SEAL = "c233a9e6fa72c5c775924f240bcd7358846a0ca779310bfc38769792b2a0f5dd"
ADDITION = "7bbd197b6ae03b1fcbe441d4b944e9cc6d3d7a03f18617a26f36ff6a69067cca"
VOTES = "aac4040f36dd0e1d99ffd0801aac09ffa8d37e6f06473577a60f204bc23589a8"


def source(key, checksum):
    actual = ROOT / key
    previous = HERE / "pinned" / (actual.name + ".txt")
    if previous.is_file():
        actual = previous
    require(digest(actual) == checksum.lower(), "Source differs from the measured version " + key)
    return actual


def normalize_key(text):
    return audit.digest("".join(c for c in normalize("NFKC", text).casefold() if c.isalnum()).encode())


def run(path, *arguments):
    result = subprocess.run([sys.executable, "-B", str(path), *map(str, arguments)], cwd=ROOT, timeout=60,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    require(result.returncode == 0, path.name + " error " + result.stdout.decode("utf8", "replace")[-900:])


def verify():
    require(digest(HERE / "plan.json") == PLAN and digest(HERE / "official.json") == SEAL, "Protocol drift")
    require(digest(HERE / "addendum.json") == ADDITION, "Changed addendum")
    plan = read(HERE / "plan.json")
    for key, checksum in plan["other"].items():
        require(digest(ROOT / key) == checksum, "Changed protocol file " + key)
    for key, checksum in plan["sources"].items():
        source(key, checksum)
    sealed = read(HERE / "official.json")
    for key, checksum in sealed.items():
        require(digest(OUT / key) == checksum, "Changed recording " + key)
    for key, checksum in read(HERE / "inventory.json").items():
        require(digest(HERE / key) == checksum, "Changed authored file " + key)
    folder = HERE / "S"
    words = read(folder / "masked.json")
    history = set((HERE / "past.sha256").read_text("ascii").splitlines())
    keys = {normalize_key(r[2]) for r in words}
    recent = {normalize_key(r[2]) for r in read(BENCH / "follow08/E/masked.json")}
    require(len(history) == plan["nPast"] and len(keys) == plan["lines"] and not keys & (history | recent),
            "Overlap with developer and prior panels")
    require(Counter(r[1] for r in words) == plan["langs"], "Language distribution")
    labels = folder / "cases.json"
    require([c[3:5] for c in read(labels)] == read(HERE / "rating/ratings.json"), "Independent reference drift")
    run(folder / "build.py", "--check")
    advice = OUT / "advice"
    raw, checksum = commitment(advice, sealed["advice/predictions.json"])
    worlds, rows, _, hashes = audit.inputs(folder)
    require(hashes == plan["inputs"] and raw["method"] == plan["advice"], "Input or worker mismatch")
    require(raw["models"] == plan["models"] and raw["settings"] == plan["settings"], "Changed inference")
    paired = audit.verify(raw, worlds, rows, hashes, plan["sources"])
    for name in ("summary.json", "review.svg", "review.zh-CN.svg"):
        require((advice / name).is_file(), "Missing public score " + name)
    score(raw, rows, worlds, paired, checksum, labels, advice)

    batch = OUT / "projected"
    predictions = advice / "predictions.json"
    for world in ("worlds.json", "masked.json"):
        require((batch / world).read_bytes() == (folder / world).read_bytes(), "Projected input mismatch")
    run(BENCH / "semantic08/project.py", "--panel", batch, "--predictions", predictions,
        "--verify", OUT / "semantic")
    run(BENCH / "semantic08/study.py", "--transfer", batch, "--check", OUT / "semantic", "--labels", labels)
    common = ["--panel", batch, "--layout", HERE / "layout/layout.json", "--receipt", HERE / "receipt.json",
              "--advice", predictions, "--labels", labels]
    run(BENCH / "spatial08/study.py", *common, "--check", OUT / "spatial",
        "--expected-sha", sealed["spatial/raw.json"])
    # The exploratory study checks SDK hashes on every replay. Restore its
    # exact measured source files in an empty directory, never in the checkout.
    with TemporaryDirectory() as temp:
        stage = Path(temp)
        for key, checksum in read(HERE / "addendum.json")["sources"].items():
            dest = stage / key
            dest.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(source(key, checksum), dest)
        run(stage / "benchmarks/attribute08/study.py", *common, "--policy", HERE / "addendum.json",
            "--check", OUT / "attribute", "--expected-sha", VOTES)
    print("S checked. 192 unique turns, independent key, advice, BGE vectors, grid, attribute ballots and clocks.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", required=True, action="store_true")
    parser.parse_args()
    verify()
