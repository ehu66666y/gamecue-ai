"""Offline CUDA duty-cycle and allocator budgets for training the six frozen-recipe heads."""
import argparse
import hashlib
import json
from pathlib import Path
from statistics import median
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "tools/gamecue_fit"))
from data import digest, load_spec, read, save
from fit import vector_request, fit_vectors
from train import normalized

LEVELS = (1, 2, 4, 8)
STEPS, BLOCK, REPEATS = 480, 4, 3


def require(value, message):
    if not value:
        raise ValueError(message)


def reference_hash():
    model = read(HERE / "results/2026-12-13-specialists/training.json")["models"][0]
    selected, = [c["sha256"] for c in model["candidates"] if c["precision"] == model["selected"]]
    return selected


def prepare(args, tasks):
    """Either use verified input ordering or encode the training split locally. Never publish vectors."""
    batch = vector_request(tasks)
    reference = reference_hash()
    if args.vectors:
        source = read(args.vectors)
        require(source.get("modelSha256") == reference and source.get("batchSha256") == batch["batchSha256"],
                "Use the reference BGE zh Q4 model and matching inputs.")
        rows = source["vectors"]
    else:
        from runner import run
        model = (args.kit / "gamecue/intent.gguf").resolve(strict=True)
        require(digest(model) == reference, "Wrong reference encoder.")
        with tempfile.TemporaryDirectory(dir=args.out) as scratch:
            data = run(args.engine.resolve(strict=True), args.kit,
                       {"inputs": batch["inputs"], "threads": 2, "model": str(model)}, scratch)
        rows = [x[1] for x in data]
    return batch["batchSha256"], reference, {k: normalized(v) for k, v in zip(batch["inputs"], rows, strict=True)}


def sha(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()).hexdigest()


def run_one(torch, vectors, tasks, divisor):
    # Synchronize the same number of times at every level. The hook is removed before returning.
    from torch.optim.optimizer import register_optimizer_step_post_hook
    torch.manual_seed(42)
    torch.cuda.synchronize()
    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats()
    total = torch.cuda.get_device_properties(0).total_memory
    limit = (4096 // divisor) * (1 << 20)
    require(total >= limit, "Need a CUDA device with at least 4 GiB for this fixed sweep.")
    torch.cuda.memory.set_per_process_memory_fraction(float(limit / total))
    start_event, end_event = [torch.cuda.Event(enable_timing=True) for _ in range(2)]
    records = []
    steps = 0

    def pace(*_):
        nonlocal steps, start
        steps += 1
        if steps % BLOCK:
            return
        end_event.record()
        end_event.synchronize()
        now = time.perf_counter_ns()
        active = now - start
        gpu = round(start_event.elapsed_time(end_event) * 1000)
        if divisor > 1:
            time.sleep(active * (divisor - 1) / 1e9)
        current = time.perf_counter_ns()
        records.append([active, current - now, gpu])
        start_event.record()
        start = current

    handle = register_optimizer_step_post_hook(pace)
    try:
        start_event.record()
        origin = start = time.perf_counter_ns()
        heads, results = fit_vectors(vectors, tasks, "cuda")
        torch.cuda.synchronize()
        elapsed = time.perf_counter_ns() - origin
    finally:
        handle.remove()
    require(steps == STEPS, "Optimizer step count changed.")
    return {"divisor": divisor, "peakBytes": torch.cuda.max_memory_reserved(), "allocatorLimit": limit,
            "headsSha256": sha(heads), "metricsSha256": sha(results), "wallNs": elapsed, "blocks": records}


def collect(args):
    import torch
    args.out.mkdir(parents=True)
    _, tasks = load_spec(ROOT / "examples/fit/ferry.json")
    batch, model, vectors = prepare(args, tasks)
    require(torch.cuda.is_available(), "A CUDA device is required.")
    torch.set_num_threads(2)
    torch.backends.cuda.matmul.allow_tf32 = False
    warmup = run_one(torch, vectors, tasks, 1)
    meta = {"gpu": torch.cuda.get_device_name(0), "torch": str(torch.__version__), "cuda": torch.version.cuda,
            "modelSha256": model, "batchSha256": batch, "warmupNs": warmup["wallNs"],
            "steps": STEPS, "block": BLOCK, "units": ["activeNs", "yieldNs", "eventUs"]}
    with (args.out / "gpu.jsonl").open("x", encoding="utf-8", newline="\n") as file:
        print(json.dumps(meta), file=file)
        for i in range(REPEATS):
            for divisor in LEVELS[i:] + LEVELS[:i]:
                data = run_one(torch, vectors, tasks, divisor)
                print(json.dumps(data, separators=(",", ":")), file=file, flush=True)
                print(divisor, round(data["wallNs"] / 1e6, 1), "ms", flush=True)

def report(folder):
    path = folder / "gpu.jsonl"
    meta, *runs = [json.loads(line) for line in path.read_text("utf-8").splitlines()]
    _, tasks = load_spec(ROOT / "examples/fit/ferry.json")
    require(meta["batchSha256"] == vector_request(tasks)["batchSha256"], "Different training inputs.")
    require(meta["modelSha256"] == reference_hash(),
            "Different base encoder.")
    require((meta["steps"], meta["block"]) == (STEPS, BLOCK), "Different step counts.")
    require([r["divisor"] for r in runs] == [d for i in range(REPEATS) for d in LEVELS[i:] + LEVELS[:i]],
            "Incomplete CUDA trials.")
    records = []
    for divisor in LEVELS:
        trials = [t for t in runs if t["divisor"] == divisor]
        active, events, whole, elapsed = [], [], [], []
        for trial in trials:
            blocks = trial["blocks"]
            require(len(blocks) == STEPS // BLOCK and all(a > 0 and y >= 0 and g > 0 for a, y, g in blocks),
                    "Missing timing blocks.")
            running = sum(a for a, _, _ in blocks)
            wall = sum(a + y for a, y, _ in blocks)
            require(trial["wallNs"] >= wall >= running * divisor * .99, "Unenforced duty cycle.")
            require(0 < trial["peakBytes"] <= trial["allocatorLimit"] == (4096 // divisor) * (1 << 20),
                    "Allocator measurements out of range.")
            active.append(running / wall)
            events.append(sum(g for _, _, g in blocks) / 1000)
            whole.append(wall / 1e6)
            elapsed.append(trial["wallNs"] / 1e6)
        records.append({"targetDuty": 1 / divisor, "measuredDuty": round(median(active), 5),
                        "allocatorMiB": 4096 // divisor, "peakReserved": max(t["peakBytes"] for t in trials),
                        "eventsMs": round(median(events), 3), "pacedMs": round(median(whole), 3),
                        "totalMs": round(median(elapsed), 3)})
    return {**meta, "rawSha256": digest(path), "records": records,
            "uniqueHeads": len({r["headsSha256"] for r in runs}),
            "uniqueMetrics": len({r["metricsSha256"] for r in runs})}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("out", "engine", "kit", "vectors", "check"):
        parser.add_argument("--" + arg, type=Path)
    args = parser.parse_args()
    if args.check:
        require(not any((args.out, args.engine, args.kit, args.vectors)), "Use only --check FOLDER.")
        require(report(args.check) == read(args.check / "gpu.json"), "CUDA summary mismatch.")
        print("Verified twelve CUDA fits across four duty schedules.")
    else:
        if not args.out or not ((args.vectors and not args.kit and not args.engine)
                               or (not args.vectors and args.kit and args.engine)):
            parser.error("Use --out NEW_DIRECTORY with either --vectors FILE or --kit DIRECTORY --engine FILE.")
        collect(args)
        result = report(args.out)
        save(args.out / "gpu.json", result)
        for record in result["records"]:
            print(record)
