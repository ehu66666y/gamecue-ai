"""Read-only Fit v1 dependencies. Use the builder's own keys, never a second fitting algorithm."""
from __future__ import annotations

from contextlib import closing, contextmanager
from hashlib import sha256
from pathlib import Path
import sqlite3
from types import SimpleNamespace

import adapt
from catalog import Incompatible, regular, verify
import encoder as fit
from storage import cached, under


class Snapshot(fit.cache.Cache):
    """An absent DB means no hits. Even a future accidental write must fail closed."""
    def get(self, kind, key):
        return super().get(kind, key) if self.db is not None else None

    def put(self, kind, key, data):
        raise Incompatible("unexpected_cache_write")


@contextmanager
def snapshot(root):
    path = under(root, "features/" + fit.cache.DATABASE)

    def stamp():
        # immutable=1 avoids creating even SQLite's transient -shm file. Never
        # ignore a live or uncommitted journal when interpreting those bytes.
        for suffix in ("-wal", "-shm", "-journal"):
            sidecar = path.with_name(path.name + suffix)
            verify(not sidecar.exists() and not sidecar.is_symlink(), "cache_busy")
        if not path.exists():
            return None
        regular(path)
        info = path.stat()
        return info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns

    before = stamp()
    if before is None:
        yield Snapshot(None)
    else:
        uri = path.as_uri() + "?mode=ro&immutable=1"
        with closing(sqlite3.connect(uri, uri=True, timeout=0)) as db:
            db.execute("PRAGMA query_only=ON")
            db.execute("PRAGMA trusted_schema=OFF")
            verify(db.execute("SELECT type FROM sqlite_schema WHERE name='cache'").fetchone() == ("table",),
                   "invalid_cache_schema")
            yield Snapshot(db)
    verify(before == stamp(), "cache_busy")


class Projection(fit.cache.Vectors):
    """No source path, embedding backend or training data is supplied to the dry fitter."""
    def fetch(self, texts, *, required=None):
        # The builder never consumes features on a classifier/policy cache hit.
        # Address capture and HitsOnly below both abort before it can train.
        return {}

    def count(self, texts):
        distinct = set(texts)
        hits = 0
        if self.shape:
            for text in distinct:
                data = self.cache.get("vector", fit.host.fingerprint([self.space, text]))
                if data is None:
                    continue
                verify(len(data) == self.codec.size, "encoder_vector-integrity")
                fit.cache._validate(self.codec.unpack(data), self.shape["dimension"])
                hits += 1
        return {"hits": hits, "missing": len(distinct) - hits}


class Address(Exception):
    """Stop the official producer at its first lookup, before its miss branch."""


class Capture:
    def read(self, kind, key):
        raise Address(kind, key)


def address(expected, producer, *args):
    try:
        producer(Capture(), *args)
    except Address as event:
        kind, key = event.args
        verify(kind == expected, "fit_contract_changed")
        return key
    raise Incompatible("fit_contract_changed")


class HitsOnly:
    def __init__(self, store):
        self.store = store

    def read(self, kind, key):
        value = self.store.read(kind, key)
        verify(value is not None, "fit_contract_changed")
        return value


def options_for(metadata, profile):
    options = fit._options(profile)
    for field in ("dimension", "pooling"):
        if metadata[field]:
            verify(options.get(field, metadata[field]) == metadata[field], "encoder_" + field + "-mismatch")
            options[field] = metadata[field]
    return options


def previous(root, active, pin, options, threads):
    """Compare with a matching sealed head. An old protocol must not prevent a normal rebuild."""
    entry = next((item for item in active if item["source"] == pin), None)
    if not entry:
        return {}, ["different_model"] if active else ["no_active_encoder"]
    artifact = under(root, entry["artifact"])
    if not artifact.exists():
        return {}, ["artifact_missing"]
    try:
        old = fit._open(artifact, entry["artifactSeal"])
    except ValueError as exc:
        if str(exc) == "artifact-protocol":
            return {}, ["protocol_changed"]
        raise Incompatible("changed_active_head") from None
    verify(old["encoder"]["sha256"] == pin, "changed_active_head")
    changes = []
    for field, value in (("prefix", options["prefix"]), ("threads", threads)):
        if old["encoder"][field] != value:
            changes.append(field + "_changed")
    return old, changes


def task_plan(vectors, name, task, old, changes):
    old_task = old.get("profile", {}).get("tasks", {}).get(name)
    key = address("heads", fit._fit, vectors, {name: task}, None, 0)
    heads = vectors.cache.read("heads", key)
    if heads is not None:
        fit.head.validate(heads, len(task["labels"]), vectors.shape["dimension"])
        reason = "head_hit"
    elif not vectors.shape or changes:
        reason = "feature_space_miss"
    elif not old_task:
        reason = "no_matching_task"
    elif any(old_task[k] != task[k] for k in ("kind", "labels")):
        reason = "label_contract_changed"
    elif old["headKeys"][name] != key:
        reason = "training_or_method_changed"
    else:
        reason = "head_missing"
    result = {"head": {"reuse": heads is not None, "reason": reason, "key": key}, "policies": {}}
    for lang in task["bindings"]:
        policy = address("calibration", fit._plan, None, task, lang, None, key, vectors.options["reserveUs"])
        hit = vectors.cache.read("calibration", policy) is not None
        prior = old_task and old_task["plans"].get(lang)
        if hit:
            why = "policy_hit"
        elif not old_task or old["headKeys"][name] != key:
            why = "new_head_key"
        elif not prior:
            why = "new_language"
        elif (prior["block"] != task["block"][lang] or
              prior["binding"].get("haltOn", []) != task["bindings"][lang].get("haltOn", [])):
            why = "guards_changed"
        elif old["calibration"][name][lang]["key"] != policy:
            why = "calibration_changed"
        else:
            why = "policy_missing"
        result["policies"][lang] = {"reuse": hit, "reason": why, "key": policy}
    return result


def seal_plan(root, vectors, tasks, environment, size, old):
    # Only construct a candidate from verified hits. Keep the production order:
    # serialize and seal every policy before opening ANY validation example.
    doc, _ = fit._fit(HitsOnly(vectors.cache), vectors, tasks, environment, size)
    seal = sha256(fit.host.canonical(doc)).hexdigest()
    artifact = under(root, "features/artifacts/" + seal + ".json")
    if artifact.exists():
        fit._open(artifact, seal)
    target = "custom" if vectors.options["prefix"] else "gamecue"
    spec = {"v": 1, "encoder": vectors.digest, "artifact": seal, "target": target,
            "driver": adapt.digest(Path(adapt.roles.__file__)), "exporter": adapt.digest(Path(fit.__file__))}
    _, receipt, exported = cached(root, "indexes", spec, None, dry=True)
    validation = fit.data.held_out(tasks)
    counts = vectors.count(r["input"] for rows in validation.values() for r in rows)
    changes = []
    if old:
        if old["profile"]["environment"] != environment:
            changes.append("environment_changed")
        prior = old["profile"]["tasks"]
        if set(prior) != set(tasks):
            changes.append("task_set_changed")
        for name in prior.keys() & tasks.keys():
            before = prior[name]["plans"]
            for lang, plan in doc["profile"]["tasks"][name]["plans"].items():
                if lang not in before or before[lang]["binding"] != plan["binding"]:
                    changes.append("binding_changed")
                if lang in before and before[lang]["costUs"] != plan["costUs"]:
                    changes.append("reservation_changed")
    return {"projectedSeal": seal, "artifactHit": artifact.exists(), "exportHit": exported,
            "exportSeal": receipt["checksum"] if exported else None,
            "profileChanges": sorted(set(changes)),
            "validation": {"decision": "replay", "cases": fit.host.fingerprint(validation), **counts}}


def inspect(root, store, inputs, meta, profile, threads, active):
    environment, tasks = inputs
    options = options_for(meta, profile)
    pin = meta["sha256"]
    old, changes = previous(root, active, pin, options, threads)
    vectors = Projection(store, SimpleNamespace(identity=fit.host.identity()), None, pin, options, threads)
    observed = vectors.shape is not None
    dev = vectors.count(r["input"] for t in tasks.values() for split in ("train", "calibration") for r in t[split])
    result = {"spaceBase": vectors.base, "changes": changes, "developmentVectors": dev, "requiredVectors": dev,
              "target": "python" if options["prefix"] else "godot", "checkRan": False,
              "validation": {"decision": "after_seal"}}
    if not observed:
        # Shape metadata constrains the native adapter but does not prove it can load this GGUF.
        if not options.get("pooling"):
            return {**result, "decision": "probe_shape", "shape": "unknown", "trainingRequired": None,
                    "pendingTasks": list(tasks)}
        vectors._bind({k: options[k] for k in ("dimension", "pooling")})
    result["shape"] = "observed" if observed else "declared"
    result["featureSpace"] = vectors.space
    if observed:
        # Compare actual producer dependencies, not the presence of incidental training rows.
        method = fit.host.digest(fit.HERE / "encoder_head.py")
        result["requiredVectors"] = vectors.count(fit.required_texts(store, vectors, tasks, method))
    details = {name: task_plan(vectors, name, task, old, changes) for name, task in tasks.items()}
    train = [name for name, info in details.items() if not info["head"]["reuse"]]
    calibrate = {name: [lang for lang, p in info["policies"].items() if not p["reuse"]]
                 for name, info in details.items()}
    calibrate = {k: v for k, v in calibrate.items() if v}
    result.update(tasks=details, wouldTrain=train, wouldCalibrate=calibrate, trainingRequired=bool(train),
                  calibrationRequired=bool(calibrate), decision="fit" if train else "calibrate" if calibrate else "reuse")
    if not observed and not train and not calibrate:
        result.update(decision="probe_shape", reason="missing_shape")
    if not train and not calibrate and observed:
        result.update(seal_plan(root, vectors, tasks, environment, meta["bytes"], old))
        if not result["artifactHit"] or not result["exportHit"]:
            result["decision"] = "repackage"
    return result
