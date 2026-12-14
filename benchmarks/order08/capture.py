"""Optional local repetition with rotated public IDs. Requires the pinned Windows CPU kit."""
import argparse
from contextlib import ExitStack
import importlib.util
import json
from pathlib import Path
import runpy
import tempfile
import time
import zipfile

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "providers08"
ROOT = HERE.parents[1]
ARMS = ("direct", "directB", "cached", "cachedB")
BALANCE = ((0, 1, 3, 2), (1, 2, 0, 3), (2, 3, 1, 0), (3, 0, 2, 1))


def rotated(turn):
    options = turn["choices"]
    if [c["id"] for c in options] != ["c1", "c2", "c3"]:
        raise ValueError("Three ordered choices are required")
    return dict(turn, choices=[dict(options[(i + 1) % 3], id=f"c{i+1}") for i in range(3)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("vendor", "assets", "broker", "record"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    spec = importlib.util.spec_from_file_location("previous", PREVIOUS / "capture.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    plan = json.loads((PREVIOUS / "plan.json").read_text("utf8"))
    for path, checksum in plan["inputs"].items():
        if Path(path).name not in ("answers.jsonl", "judge.jsonl"):
            module.need(module.digest(ROOT / path) == checksum, "Study inputs changed")
    known = json.loads((ROOT / "native/sources.json").read_text("utf8"))
    vendor = args.vendor.resolve(strict=True)
    assets = args.assets.resolve(strict=True)
    native = assets / "Plugins/x86_64"
    model = assets / "StreamingAssets/gamecue/generate.gguf"
    helpers = runpy.run_path(str(module.BROKER))
    dll = (args.broker / "LSM.GameAI.Review.dll").resolve(strict=True)
    prior = json.loads((HERE.parent / "results/2026-12-14-providers08/startup.json").read_bytes())
    module.need(module.digest(vendor) == known["llama-cpu.zip"]["sha256"] and
                module.digest(model) == helpers["QWEN"] and
                module.digest(dll) == prior["broker"], "Use the same pinned CPU archive, model and broker")
    turns = [json.loads(line) for line in (PREVIOUS / "prompts.jsonl").read_bytes().splitlines()]
    args.record.mkdir(parents=True, exist_ok=False)
    (ROOT / ".artifacts").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT / ".artifacts") as name, ExitStack() as leases:
        hosts, checks = {}, {}
        for arm in ARMS:
            observer = None
            if arm.startswith("cached"):
                folder = Path(name) / arm
                folder.mkdir()
                with zipfile.ZipFile(vendor) as archive:
                    for path in archive.namelist():
                        if module.LIBRARY.fullmatch(path):
                            with (folder / path).open("xb") as output:
                                output.write(archive.read(path))
                upstream = leases.enter_context(module.backend(folder, model, True))
                observer = leases.enter_context(module.observe(upstream, False))
            checks[arm] = observer
            hosts[arm] = leases.enter_context(module.host(dll, helpers, native, model, observer))
        finished = []
        with (args.record / "observations.jsonl").open("x", encoding="ascii", newline="\n") as output:
            for i, turn in enumerate(turns):
                if i >= 60:
                    time.sleep(max(0.0, 60.5 - (time.monotonic() - finished[i - 60])))
                for index in BALANCE[i % 4]:
                    arm = ARMS[index]
                    request = rotated(turn) if arm.endswith("B") else turn
                    sample = module.trial(request, arm, hosts[arm], checks[arm], helpers)
                    output.write(json.dumps(sample, sort_keys=True, separators=(",", ":")) + "\n")
                    output.flush()
                finished.append(time.monotonic())
                if (i + 1) % 8 == 0:
                    print(i + 1, "turns", flush=True)


if __name__ == "__main__":
    main()
