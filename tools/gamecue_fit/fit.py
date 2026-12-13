"""Local GameCue specialization workflow. One JSON response on stdout per command."""
import argparse
import json
from pathlib import Path
import shutil
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # Also support isolated and embedded Python distributions.
from data import digest, load_spec, read, save, summary
from measure import evaluate, p95
from quantize import candidates
from runner import ROOT, copy_addon, run
from train import calibrate, normalized, score, train


def prepare(engine, kit, model, tasks, threads, device, work):
    texts = list(dict.fromkeys(row["input"] for t in tasks.values()
                               for split in ("train", "validation") for row in t["splits"][split]))
    raw = run(engine, kit, {"inputs": texts, "threads": threads, "model": str(model)}, work)
    vectors = {s: normalized(x) for s, (_, x) in zip(texts, raw, strict=True)}
    cost = max(1, p95([v[0] for v in raw]))
    heads, results = {}, {}
    for key, t in tasks.items():
        def rows(split, language=None):
            return [(vectors[r["input"]], r["expected"]) for r in t["splits"][split]
                    if not language or r["language"] == language]
        heads[key], curve = train(rows("train"), t["keys"], device)
        validation = {lang: calibrate(heads[key], t["keys"], rows("validation", lang))
                      for lang in t["contexts"]}
        results[key] = {"loss": curve, "validation": validation}
    return heads, results, cost


def select(args, kit, work, tasks, source, slot, device):
    combinations = []
    for precision, model, warnings in candidates(source, args.quantizer, work, args.threads):
        heads, results, cost = prepare(args.engine, kit, model, tasks, args.threads, device, work)
        # Prioritize languages where this model can actually be a useful specialist.
        priority = sum(min(0.5, score(group)[0] / group["n"])
                       for task in results.values() for group in task["validation"].values())
        size = model.stat().st_size
        report = {"precision": precision, "bytes": size, "sha256": digest(model), "tasks": results,
                  "nativeP95Us": cost, "penalty": priority, "warnings": warnings}
        combinations.append(((priority, size, cost), heads, model, report))
    _, heads, model, report = min(combinations, key=lambda item: item[0])
    return {"sourceSha256": digest(source), "slot": slot, "selected": report["precision"],
            "candidates": [c[-1] for c in combinations]}, heads, model, report


def make_profile(tasks, environment, selected):
    doc = {"version": 1, "environment": environment, "tasks": {}, "models": [m[-1]["sha256"] for m in selected]}
    if len(set(doc["models"])) != len(doc["models"]):
        raise ValueError("Selected encoders must be distinct.")
    for key, t in tasks.items():
        plans = {}
        for lang, ctx in t["contexts"].items():
            val = [m[-1]["tasks"][key]["validation"][lang] for m in selected]
            costs = [m[-1]["nativeP95Us"] for m in selected]
            order = sorted(range(len(val)), key=lambda i: (score(val[i]), i))
            leader = score(val[order[0]])[0]
            eligible = [i for i in order if score(val[i])[0] <= leader + max(1, val[i]["n"] // 10)]
            if t["kind"] == "control":
                binding = {"actorId": ctx["actorId"], "options": ctx["options"], "haltOn": ctx.get("haltOn", [])}
            else:
                binding = {"routes": ctx["routes"], "fallback": ctx["fallback"]}
            plans[lang] = {"order": "".join(map(str, order)), "eligible": len(eligible),
                           "policy": val[order[0]]["policy"],
                           "block": t["guards"].get(lang, []), "costUs": costs,
                           "margins": [v["margin"] for v in val], "binding": binding}
        doc["tasks"][key] = {"kind": t["kind"], "labels": t["keys"], "plans": plans,
                             "heads": [m[1][key] for m in selected]}
    return doc


def build(args, tasks, environment, work):
    import torch
    started = time.perf_counter()
    torch.manual_seed(42)
    torch.set_num_threads(args.threads)
    device = args.device
    if device == "auto":
        device = "cuda" if torch.cuda.is_available() else "cpu"
    if device == "cuda":
        if not torch.cuda.is_available():
            raise ValueError("CUDA was requested but is unavailable.")
        torch.backends.cuda.matmul.allow_tf32 = False
        torch.cuda.reset_peak_memory_stats()
    kit = work / "kit"
    copy_addon(args.runtime, kit)
    selected = []
    for i, source in enumerate(args.model):
        folder = work / str(i)
        folder.mkdir()
        selected.append(select(args, kit, folder, tasks, source, i, device))
    profile = make_profile(tasks, environment, selected)
    dest = kit / "gamecue"
    dest.mkdir()
    entries = []
    for i, (_, _, model, info) in enumerate(selected):
        filename = f"peer{i}.gguf" if i else "intent.gguf"
        shutil.copyfile(model, dest / filename)
        entries.append({"file": filename, "sha256": info["sha256"], "bytes": info["bytes"]})
    path = dest / "profile.json"
    save(path, profile)
    manifest = {"version": 1, "runtime": "llama.cpp", "storage": "packed", "intent": entries[0],
                "threads": args.threads, "profile": {"bytes": path.stat().st_size, "sha256": digest(path),
                                                    "peers": entries[1:]}}
    save(dest / "bundle.json", manifest)
    for name in ["LICENSE", "NOTICE"]:
        shutil.copyfile(ROOT / name, kit / name)
    report = {"schema": 1, "environment": environment, "tasks": summary(tasks),
              "torch": str(torch.__version__), "device": device, "threadsPerEncoder": args.threads,
              "gpu": torch.cuda.get_device_name(0) if device == "cuda" else None,
              "peakTensorBytes": torch.cuda.max_memory_allocated() if device == "cuda" else None,
              "training": {"epochs": 80, "optimizer": "AdamW", "lr": 0.055, "seed": 42,
                           "weightDecay": 0.015, "lossAtSteps": [1, 20, 40, 60, 80]},
              "models": [m[0] for m in selected], "profile": manifest["profile"],
              "routing": {k: {lang: {p: x for p, x in plan.items() if p != "binding"}
                              for lang, plan in t["plans"].items()} for k, t in profile["tasks"].items()},
              "fitSeconds": round(time.perf_counter() - started, 3)}
    save(work / "training.json", report)
    return kit


def options():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for action in ("inspect", "fit", "evaluate", "query"):
        p = sub.add_parser(action)
        if action != "query":
            p.add_argument("--spec", type=Path, required=True)
        if action == "inspect":
            continue
        p.add_argument("--engine", type=Path, required=True)
        p.add_argument("--budget-ms", type=int, default=16)
        if action == "fit":
            p.add_argument("--model", type=Path, action="append", required=True)
            p.add_argument("--quantizer", type=Path)
            p.add_argument("--runtime", type=Path, default=ROOT / ".artifacts/native/runtime")
            p.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
            p.add_argument("--threads", type=int, choices=range(1, 9), default=2)
        else:
            p.add_argument("--kit", type=Path, required=True)
        if action == "query":
            p.add_argument("--input", type=Path, required=True)
        else:
            p.add_argument("--out", type=Path, required=True)
            p.add_argument("--split", choices=["test", "validation"], default="test")
            p.add_argument("--repeat", type=int, choices=range(1, 11), default=1)
    return parser.parse_args()


def execute(args):
    if args.command != "query":
        environment, tasks = load_spec(args.spec.resolve())
        if args.command == "inspect":
            return {"ok": True, "environment": environment, "tasks": summary(tasks)}
    args.engine = args.engine.resolve(strict=True)
    if not 1 <= args.budget_ms <= 2000:
        raise ValueError("Budget must be 1–2000 ms.")
    if args.command == "query":
        inputs = read(args.input)
        if not isinstance(inputs, list) or not 1 <= len(inputs) <= 512:
            raise ValueError("Expected a batch of 1–512 input requests.")
        for item in inputs:
            if item.get("mode") not in ("fast", "auto", "review", "parallel") or not isinstance(item.get("request"), dict):
                raise ValueError("Invalid query.")
        with tempfile.TemporaryDirectory() as scratch:
            replies = run(args.engine, args.kit, {"inputs": inputs, "budgetMs": args.budget_ms}, scratch)
        if any(not r.get("reason") for r in replies):
            raise ValueError("Invalid request for this kit.")
        return {"ok": True, "results": replies}
    if args.command == "fit":
        args.model = [p.resolve(strict=True) for p in args.model]
        if not 1 <= len(args.model) <= 5 or len(set(map(digest, args.model))) != len(args.model):
            raise ValueError("Provide 1–5 distinct encoders.")
        if args.quantizer:
            args.quantizer = args.quantizer.resolve(strict=True)
    out = args.out.resolve()
    if out.exists():
        raise FileExistsError("Choose a fresh output directory.")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        work = Path(tmp)
        kit = build(args, tasks, environment, work) if args.command == "fit" else args.kit.resolve(strict=True)
        if read(kit / "gamecue/profile.json")["environment"] != environment:
            raise ValueError("Wrong environment.")
        report = {"schema": 1, "environment": environment, "split": args.split, "budgetMs": args.budget_ms,
                  "tasks": summary(tasks), "profileSha256": digest(kit / "gamecue/profile.json"),
                  "metrics": evaluate(args.engine, kit, tasks, work, args.split, args.budget_ms, args.repeat)}
        save(work / "evaluation.json", report)
        stage = work / "result"
        stage.mkdir()
        for name in ["decisions.csv", "evaluation.json"] + (["training.json", "kit"] if args.command == "fit" else []):
            (work / name).rename(stage / name)
        stage.rename(out)
    return {"ok": True, "out": str(out), "split": args.split, "metrics": report["metrics"]}


if __name__ == "__main__":
    try:
        print(json.dumps(execute(options()), ensure_ascii=True))
    except Exception as error:
        print(json.dumps({"ok": False, "error": str(error)}, ensure_ascii=True))
        sys.exit(1)
