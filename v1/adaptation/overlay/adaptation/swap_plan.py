"""Extended offline plan over the existing multi-role adapter. Never run a backend in this module."""
from __future__ import annotations

from contextlib import contextmanager
import os
from pathlib import Path
import re

import adapt
from catalog import Incompatible, regular, verify
import encoder
import prepare
from storage import active, key, read
import swap_fit


@contextmanager
def reader(root):
    """Cooperate with storage.exclusive without making even a lock file on a cold run."""
    lock = root / ".lock"
    if not lock.exists() and not lock.is_symlink():
        yield
        verify(not lock.exists() and not lock.is_symlink(), "build_busy")
        return
    regular(lock)
    with lock.open("rb") as stream:
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBRLCK, 1)
            else:
                import fcntl
                fcntl.flock(stream, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except OSError:
            raise Incompatible("build_busy") from None
        yield


def inspect_encoders(report, opts, state, active_set):
    entries = report["decisions"].get("encoder")
    if not entries:
        return
    recipe = opts.get("recipe") or adapt.HOME / ("autofit/example.json" if report["exampleRecipe"]
                                                 else "Project/recipe.json")
    inputs = encoder.data.load(adapt.local(recipe))
    profile_path = opts.get("profiles") or adapt.HOME / "Project/profiles.json"
    profiles = adapt.load_profiles(adapt.local(profile_path)) if profile_path.exists() else {}
    records = {item["sha256"]: item for item in report["inputs"]}
    threads = opts.get("threads", 2)
    with swap_fit.snapshot(state) as store:
        for entry in entries:
            pin = entry["input"]
            verify((pin in profiles) == (entry["profile"] != "default"), "profiles_changed")
            profile = profiles.get(pin, {})
            meta = records[pin]
            if entry["decision"] == "duplicate_conversion":
                continue
            if entry["decision"] == "inspect_after_quantization":
                options = swap_fit.options_for(meta, profile)
                entry.update(reason="converted_digest_unknown", trainingRequired=None,
                             pendingTasks=list(inputs[1]), validation={"decision": "after_seal"},
                             target="python" if options["prefix"] else "godot", checkRan=False)
                continue
            if entry["selected"] != pin:
                # Reuse the producer's receipt checks, including the actual selected byte count.
                _, meta, _ = prepare.quantize(None, meta, state, {}, report["precisionPolicy"], threads, dry=True)
                verify(meta and meta["sha256"] == entry["selected"], "changed_converted_model")
            entry.update(swap_fit.inspect(state, store, inputs, meta, profile, threads, active_set.get("encoder", [])))


def delivery(report, state, current, kit):
    """Only claim a complete active overlay hit when every ordered role and receipt still matches."""
    for role, entries in report["decisions"].items():
        if role == "encoder":
            if any(e.get("artifactHit") is False for e in entries):
                return {"decision": "check_at_build", "reason": "artifact_missing"}
            proposed = [(e.get("selected"), e.get("projectedSeal"), e.get("exportSeal"))
                        for e in entries if e["decision"] != "duplicate_conversion"]
            installed = [(e["source"], e["artifactSeal"], e["seal"]) for e in current.get(role, [])]
            if proposed != installed:
                return {"decision": "check_at_build"}
        else:
            if not entries[0].get("seal") or entries[0]["seal"] != current.get(role, {}).get("seal"):
                return {"decision": "check_at_build"}
    item = read(state / "active.json").get("ready")
    if not item:
        return {"decision": "check_at_build"}
    verify(isinstance(item, dict) and isinstance(item.get("root"), str) and
           re.fullmatch(r"Ready/[0-9a-f]{64}/files", item["root"]), "invalid_entry")
    verify(item.get("configuration") == key(current), "wrong_ready_build")
    # Only a completely absent generation can be safely reconstructed.
    # Keep an existing, partially written or altered directory blocked.
    if not adapt.under(state, item["root"]).parent.exists():
        return {"decision": "check_at_build", "reason": "delivery_missing"}
    try:
        files = adapt.verify_entry(state, "Ready", item, kit=kit)
    except Incompatible as exc:
        if str(exc) == "stale_encoder_runtime":
            return {"decision": "check_at_build", "reason": "runtime_changed"}
        raise
    if read(files.parent / "receipt.json")["spec"]["builder"] != adapt.digest(Path(adapt.ready.__file__)):
        return {"decision": "check_at_build", "reason": "builder_changed"}
    return {"decision": "verified_active", "root": item["root"]}


def prerequisites(report, opts, current):
    """Mirror producer tool selection without PATH search or starting any process."""
    tools = adapt.local(opts.get("tools") or adapt.HOME / "Tools")
    dirs = prepare.environment(tools)
    checks = report["prerequisites"] = {}

    def check_once(name, check):
        if name in checks:
            return
        try:
            check()
        except (ValueError, OSError) as error:
            reason = str(error) if re.fullmatch(r"[a-z0-9_\-]{1,80}", str(error)) else "unavailable"
            checks[name] = {"status": "unavailable", "reason": reason}
        else:
            checks[name] = {"status": "pinned"}

    def inventory(group):
        adapt.local(dirs[group])
        list(prepare.contents(dirs, group))

    def engine():
        exe = adapt.local(dirs["engine"] / next(iter(prepare.PINS["engine"])))
        runtime = adapt.local(dirs["native"])
        encoder.host._approved(exe, runtime)

    for role, entries in report["decisions"].items():
        for item in entries:
            if item["conversion"]["decision"] == "quantize":
                check_once("quantizer", lambda: inventory("quant"))
            if role in ("motion", "reader") and item["decision"] == "check_and_export":
                checks["dotnet10"] = {"status": "required"}
            elif role == "story" and item["decision"].startswith("prepare_"):
                check_once("story", lambda: inventory("story"))
                if item["decision"] == "prepare_adapt":
                    import autostory
                    check_once("storyAdapter", lambda: autostory.checked_adapter(
                        adapt.local(opts.get("adapter") or adapt.HOME / "autostory/StoryAdapter.exe")))
            elif role == "encoder":
                if item["decision"] == "duplicate_conversion":
                    continue
                provided = ((dirs["engine"] / next(iter(prepare.PINS["engine"]))).exists()
                            and dirs["native"].exists())
                if provided or item.get("requiredVectors", {}).get("missing") or item.get("validation", {}).get("missing"):
                    check_once("cpuEncoder", engine)
    encoders = report["decisions"].get("encoder", current.get("encoder", []))
    if report["delivery"]["decision"] == "check_at_build" and any(e.get("target") == "godot" for e in encoders):
        checks["godotOverlay"] = {"status": "if_assembly_needed"}


def annotate(report, active_set):
    for role, items in report["decisions"].items():
        if role == "encoder":
            continue
        for item in items:
            if item["decision"] == "reuse":
                reason = "verified_receipt"
            elif item["decision"] == "inspect_after_quantization":
                reason = "converted_digest_unknown"
            elif item.get("retainedInput") or active_set.get(role, {}).get("source") == item.get("selected"):
                reason = "probe_contract_changed"
            else:
                reason = "uncached_input"
            item.update(reason=reason, trainingRequired=False)


def plan(**options):
    report = {"activeChanged": False, "decisions": {}, "network": False, "fullTraining": False,
              "qualifiedForRelease": False}
    try:
        state = adapt.local(options["state"])
        with reader(state):
            report = adapt.adapt(**options, plan=True)
            if report["status"] == "planned":
                current = active(state)
                verify((key(current) if current else None) == report.get("previous"), "build_busy")
                annotate(report, current)
                report["step"] = "dependencies"
                inspect_encoders(report, options, state, current)
                kit = adapt.local(options.get("kit") or adapt.HOME / "DevKit")
                report["delivery"] = delivery(report, state, current, kit)
                prerequisites(report, options, current)
                report.pop("step", None)
    except encoder.ERRORS as error:
        if isinstance(error, Incompatible) and re.fullmatch(r"[a-z0-9_\-]{1,100}", str(error)):
            code = str(error)
        else:
            code = "encoder_" + encoder._error(error)
        report.update(status="blocked", error=code)
    report.pop("elapsedMs", None)
    report.update(format="gamecue.swap.1", operation="plan", readOnly=True)
    return report
