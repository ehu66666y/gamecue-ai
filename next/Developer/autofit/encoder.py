"""Incremental offline specialization for GGUF encoders and GameCue Fit v1 recipes."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sqlite3
import sys

HERE = Path(__file__).resolve().parent
if __package__:
    from . import encoder_cache as cache, encoder_head as head, encoder_host as host, encoder_recipe as data
else:
    sys.path.insert(0, str(HERE))
    import encoder_cache as cache
    import encoder_head as head
    import encoder_host as host
    import encoder_recipe as data


CODE = ("encoder.py", "encoder_cache.py", "encoder_head.py", "encoder_host.py",
        "encoder_recipe.py", "encoder_driver.gd")
EXAMPLE = ("example.json", "example/desk.json", "example/desk.en.json",
           "example/train.json", "example/validation.json",
           "gate/recipe.json", "gate/gate.zh.json", "gate/gate.en.json",
           "gate/train.json", "gate/calibration.json", "gate/validation.json")
ERRORS = (ValueError, KeyError, TypeError, IndexError, RuntimeError, OSError, ArithmeticError,
          sqlite3.Error, AttributeError)


SPECIALISTS = "addons/gamecue_ai/specialists.gd"
SPECIALISTS_SHA = "42e8a975f79cf1c1ed0dcda250c2983ffc095451fbf034df01897b95a0caf734"
LEGACY_PROTOCOL = "38f07448749ac78959dcf5eaceedae9f34e8eba150c1dbfec3bcd19a2008d685"
LEGACY_HEAD = "94e224d27aff1d80a0e9f5263dfe8a9c112c151bbbea51352e4c4c5d2b0e51ea"
DIRECT_HEAD = "744748524e722ece5872d17bceb1fe64eb4f70e080346bf7d25b00ef4c96d273"


def bundle_files() -> dict[str, bytes]:
    """Explicit, relocatable sources and example. Never enumerate the user's model or cache tree."""
    files = {name: (HERE / name).read_bytes()
             for name in CODE + EXAMPLE + ("ENCODER.md", "ENCODER.zh-CN.md", "encoder_build.json", SPECIALISTS)}
    files["encoder_catalog.py"] = host.CATALOG.read_bytes()
    return files


def _binary(profile):
    return any(len(t["labels"]) == 2 for t in profile["tasks"].values())


def _protocol(profile=None):
    current = host.fingerprint({name: host.digest(HERE / name) for name in CODE})
    # The published multi-option algorithm, feature space and wire contract
    # are unchanged. Only this exact audited source build may reuse its seal.
    if profile is None or not _binary(profile):
        if current == json.loads((HERE / "encoder_build.json").read_bytes())["protocol"]:
            return LEGACY_PROTOCOL
    return current


def _options(profile):
    if not isinstance(profile, dict) or set(profile) - {"prefix", "dimension", "pooling", "reserveUs"}:
        raise ValueError("invalid-profile")
    options = {"prefix": "", "reserveUs": 4000, **profile}
    if options["prefix"] != "":
        data.plain(options["prefix"], 128)
    if "pooling" in options:
        mode = options["pooling"]
        options["pooling"] = {"mean": 1, "cls": 2, "last": 3}.get(mode, mode)
    for key, limit in (("dimension", host.WIDTH_LIMIT), ("pooling", 3), ("reserveUs", 2_000_000)):
        if key in options and (type(options[key]) is not int or not 1 <= options[key] <= limit):
            raise ValueError("invalid-" + key)
    return options


def _blocked(plan, text):
    return data.blocked(plan["binding"], plan["block"], text)


def _plan(store, features, task, lang, heads, head_key, reserve):
    examples = [r for r in task["calibration"] if r["language"] == lang]
    binding, guards = task["bindings"][lang], task["block"][lang]
    key = host.fingerprint([head_key, lang, examples, binding.get("haltOn", []), guards])
    score = store.read("calibration", key)
    fresh = score is None
    if fresh:
        samples = [(features[r["input"]], task["labels"].index(r["expected"]),
                    data.blocked(binding, guards, r["input"])) for r in examples]
        score = head.calibrate(heads, task["kind"], samples)
        store.write("calibration", key, score)
    plan = {"order": "0", "eligible": 1, "costUs": [reserve], "policy": score["policy"],
            "margins": [score["margin"]], "binding": binding, "block": guards}
    return plan, fresh, {"key": key, **score}


def _fit(store, vectors, tasks, environment, size):
    features = vectors.fetch(r["input"] for t in tasks.values() for part in ("train", "calibration")
                             for r in t[part])
    profile = {"version": 1, "models": [vectors.digest], "environment": environment, "tasks": {}}
    keys, scores, trained, calibrated, reused = {}, {}, [], [], []
    method = host.digest(HERE / "encoder_head.py")
    for name, task in tasks.items():
        labels, rows = task["labels"], task["train"]
        # Retain old multi-option rows only for the reviewed additive change.
        algorithm = LEGACY_HEAD if len(labels) > 2 and method == DIRECT_HEAD else method
        key = host.fingerprint([algorithm, vectors.space, name, task["kind"], labels, rows])
        keys[name] = key
        heads = store.read("heads", key)
        if heads is None:
            heads = head.train([features[r["input"]] for r in rows],
                               [labels.index(r["expected"]) for r in rows], len(labels))
            store.write("heads", key, heads)
            trained.append(name)
        head.validate(heads, len(labels), vectors.shape["dimension"])
        plans, scores[name] = {}, {}
        for lang in task["bindings"]:
            plans[lang], fresh, scores[name][lang] = _plan(
                store, features, task, lang, heads, key, vectors.options["reserveUs"])
            if fresh and name not in calibrated:
                calibrated.append(name)
        if name not in trained and name not in calibrated:
            reused.append(name)
        profile["tasks"][name] = {"kind": task["kind"], "labels": labels,
                                  "heads": [heads], "plans": plans}
    encoder = {"sha256": vectors.digest, "bytes": size, "backend": vectors.backend.identity,
               "threads": vectors.threads, "prefix": vectors.options["prefix"], **vectors.shape}
    artifact = {"version": 1, "protocol": _protocol(profile), "encoder": encoder, "profile": profile,
                "headKeys": keys, "calibration": scores}
    activity = {"trained": trained, "calibrated": calibrated, "reused": reused}
    return artifact, activity


def _choice(task, plan, vector):
    result = head.signal(task["heads"][0], vector)
    return head.decide(result, plan["margins"][0], plan["policy"])


def _replay(vectors, profile, cases):
    features = vectors.fetch(row["input"] for batch in cases.values() for row in batch)
    groups, all_pairs = {}, []
    for name, rows in cases.items():
        task = profile["tasks"][name]
        groups[name] = {}
        for lang, plan in task["plans"].items():
            pairs = []
            for row in rows:
                if row["language"] != lang:
                    continue
                text = row["input"]
                index = 0 if _blocked(plan, text) else _choice(task, plan, features[text])
                pairs.append((index, task["labels"].index(row["expected"])))
            groups[name][lang] = head.metrics(pairs)
            all_pairs.extend(pairs)
    return {**head.metrics(all_pairs), "tasks": groups, "cases": host.fingerprint(cases),
            "choices": host.fingerprint([index for index, _ in all_pairs])}


def _build(source, snapshot, digest, state, backend, tasks, environment, options, threads):
    if not backend.approved and not (state / cache.DATABASE).is_file():
        raise host.Blocked("missing-tools")
    with cache.transaction(state) as store:
        vectors = cache.Vectors(store, backend, source, digest, options, threads)
        artifact, activity = _fit(store, vectors, tasks, environment, snapshot.st_size)
        # No validation path is opened before every head and policy has been serialized and sealed.
        payload = host.canonical(artifact)
        seal = sha256(payload).hexdigest()
        validation = _replay(vectors, artifact["profile"], data.held_out(tasks))
        current = source.stat()
        if ((snapshot.st_size, snapshot.st_mtime_ns, snapshot.st_ino)
                != (current.st_size, current.st_mtime_ns, current.st_ino)):
            raise ValueError("source-changed")
        path, created = cache.publish(state, seal, payload)
    status = "built" if created or activity["trained"] or activity["calibrated"] else "reused"
    return {"source": digest, "status": status, "artifact": path, "seal": seal, **activity,
            "encoded": vectors.encoded, "vectorHits": vectors.hits, **vectors.shape,
            "prefix": options["prefix"], "calibration": artifact["calibration"],
            "validation": validation}


def _error(exc):
    if isinstance(exc, ValueError) and re.fullmatch(r"[a-zA-Z0-9-]{1,64}", str(exc)):
        return str(exc)
    if isinstance(exc, sqlite3.Error):
        return "cache-database"
    if isinstance(exc, OSError):
        return "local-io"
    if isinstance(exc, RuntimeError) and str(exc) in (
            "encoder-timeout", "engine-failed", "incompatible-model", "embedding-failed",
            "unsupported-pooling"):
        return str(exc)
    return "invalid-input"


def run(sources: list[Path], state: Path, recipe: Path, *, engine: Path | None = None,
        runtime: Path | None = None, threads: int = 2, profiles: dict | None = None) -> dict:
    """Process in caller order. Each model commits independently. Missing tools allow cache hits."""
    results = []
    backend = tasks = None
    for source in sources:
        digest = None
        try:
            source = host.plain_path(source)
            snapshot = source.stat()
            model = host.inspect_model(source, metadata=True)
            digest = model["sha256"]
            if type(threads) is not int or not 1 <= threads <= 8:
                raise ValueError("invalid-threads")
            if profiles is not None and (not isinstance(profiles, dict) or
                    any(not re.fullmatch("[0-9a-f]{64}", k) for k in profiles)):
                raise ValueError("expected-sha256-keys")
            options = _options((profiles or {}).get(digest, {}))
            for key in ("dimension", "pooling"):
                if model[key]:
                    if key in options and options[key] != model[key]:
                        raise ValueError(key + "-mismatch")
                    options[key] = model[key]
            root = host.plain_path(state).resolve()
            if tasks is None:
                environment, tasks = data.load(Path(recipe))
            if backend is None:
                backend = host.Host(engine, runtime, root)
            result = _build(source.resolve(), snapshot, digest, root, backend, tasks, environment,
                            options, threads)
        except ERRORS as exc:
            result = {"source": digest, "status": "blocked" if isinstance(exc, host.Blocked) else "failed",
                      "error": _error(exc)}
        results.append(result)
    return {"version": 1, "models": results}


def _open(artifact, seal):
    blob = host.plain_path(artifact).read_bytes()
    if sha256(blob).hexdigest() != seal:
        raise ValueError("artifact-integrity")
    document = json.loads(blob)
    encoder = document["encoder"]
    if (document["version"] != 1 or document["protocol"] != _protocol(document["profile"])
            or encoder["backend"] != host.identity()
            or document["profile"]["models"] != [encoder["sha256"]]):
        raise ValueError("artifact-protocol")
    return document


def predict(artifact: Path, source: Path, task: str, language: str, text: str, *,
            engine: Path, runtime: Path, seal: str) -> dict:
    """Advisory ID only. Never dispatch an action, load a user script or persist a query."""
    document = _open(artifact, seal)
    target = document["profile"]["tasks"][task]
    labels, plan = target["labels"], target["plans"][language]
    data.token(text)
    if _blocked(plan, text):
        return {"suggestion": labels[0], "reason": "halted"}
    encoder = document["encoder"]
    if host.inspect_model(source) != encoder["sha256"]:
        raise ValueError("source-changed")
    backend = host.Host(engine, runtime, Path(artifact).resolve().parent)
    shape, rows = backend.encode(Path(source).resolve(), encoder["sha256"],
                                 [encoder["prefix"] + text], encoder["threads"])
    if shape != {k: encoder[k] for k in ("dimension", "pooling")}:
        raise ValueError("encoder-shape-changed")
    head.validate(target["heads"][0], len(labels), encoder["dimension"])
    index = _choice(target, plan, rows[0])
    return {"suggestion": labels[index], "reason": "ok" if index else "lowConfidence"}


def godot_files(artifact: Path, seal: str) -> dict[str, bytes]:
    """Return profile, manifest and any required dispatcher. The host supplies intent.gguf."""
    document = _open(artifact, seal)
    encoder = document["encoder"]
    if encoder["prefix"]:
        raise ValueError("prefix-requires-host-encoder")
    profile = host.canonical(document["profile"])
    if len(profile) > 16 * 1024 * 1024:
        raise ValueError("godot-profile-too-large")
    manifest = {"version": 1, "runtime": "llama.cpp", "storage": "packed",
                "intent": {"file": "intent.gguf", "sha256": encoder["sha256"],
                           "bytes": encoder["bytes"]}, "threads": encoder["threads"],
                "profile": {"bytes": len(profile), "sha256": sha256(profile).hexdigest(), "peers": []}}
    files = {"gamecue/profile.json": profile, "gamecue/bundle.json": host.canonical(manifest)}
    if _binary(document["profile"]):
        script = host.plain_path(HERE / SPECIALISTS).read_bytes()
        if sha256(script).hexdigest() != SPECIALISTS_SHA:
            raise ValueError("changed-binary-dispatcher")
        files[SPECIALISTS] = script
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    fit = commands.add_parser("fit")
    fit.add_argument("--source", type=Path, required=True, action="append")
    fit.add_argument("--state", type=Path, required=True)
    fit.add_argument("--recipe", type=Path, default=HERE / "example.json")
    fit.add_argument("--threads", type=int, default=2)
    fit.add_argument("--profiles", type=Path)
    query = commands.add_parser("predict")
    for name in ("source", "artifact"):
        query.add_argument("--" + name, required=True, type=Path)
    for name in ("task", "language", "text", "seal"):
        query.add_argument("--" + name, required=True)
    export = commands.add_parser("export-godot")
    export.add_argument("--artifact", type=Path, required=True)
    export.add_argument("--seal", required=True)
    export.add_argument("--out", type=Path, required=True)
    for command in (fit, query):
        for name in ("engine", "runtime"):
            command.add_argument("--" + name, type=Path, required=command is query)
    args = vars(parser.parse_args())
    try:
        command = args.pop("command")
        if command == "fit":
            args["sources"] = args.pop("source")
            if args["profiles"]:
                args["profiles"] = data.read(args["profiles"])
            result = run(**args)
            failed = any(row["status"] not in ("built", "reused") for row in result["models"])
        elif command == "export-godot":
            out = host.plain_path(args.pop("out"))
            files = godot_files(**args)
            out.mkdir(parents=True, exist_ok=False)
            for name, payload in files.items():
                (out / name).parent.mkdir(parents=True, exist_ok=True)
                with (out / name).open("xb") as stream:
                    stream.write(payload)
            result, failed = {"files": sorted(files)}, False
        else:
            result, failed = predict(**args), False
    except ERRORS as exc:
        result, failed = {"error": _error(exc)}, True
    print(json.dumps(result, allow_nan=False))
    sys.exit(int(failed))


if __name__ == "__main__":
    main()
