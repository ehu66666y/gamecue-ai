"""Blind captures. This module never opens an author key or an independent rating."""
from __future__ import annotations

from contextlib import contextmanager
import importlib.util
import json
from pathlib import Path
import platform
import subprocess
from tempfile import TemporaryDirectory

import form
from ledger import (PANELS, HOSTS, JOBS, MODES, check, committed, developer, digest, encode,
                    frozen, hashes, load, read, save, write)

# Only these published 0.9.7 consumer/probe files are executable as the harness.
PROBES = {
    "run.py": "3f85280f6f12d5cef324bf381194d6ad83d5b74cf873abbd76af1b2081a4168e",
    "dialogue/follow.py": "789368f5c59484229959b210499f53671bf73989c8fbdd8ec74e7c0525707406",
    "dialogue/follow.cs.inc": "ae0c13fd0d8323d93c9c23bf0d59125611e46779088a1cda943873c329034777",
    "dialogue/follow.gd.inc": "e0d379ab2081d57f1193b7454a7bb6574969c3a4625f0c8e30ca7c03ee84138a",
    "probes/reader.cs": "f135e4a2798b7e102754b9b574e42ba198c7377a484ab17683e25e132d6b8100",
    "probes/reader.gd": "2c03e3341ff4fd4bea2a2774318e3c2b69cfd1c41857ded36c0bfa0b2175a2ce",
    "probes/NuGet.Config": "0ae55be3b469979b7cb68f10ef5e41b4a7f0e48e315e329db2e286d0aa0616e1",
    "probes/Probe.csproj": "85251c22b51ff6bfe9821b71537cb331c1f6a57c95be26944b3b85f590aa5ded",
}
PORT = ("route", "verb", "target", "reason", "hasToken", "canConfirm", "previous", "reserved",
        "stale", "accepted", "settled", "repeated", "writes", "writtenVerb", "writtenTarget",
        "priorVerb", "priorTarget", "ticks")
BASIC = (*PORT[:6], "ticks")
SIZE = {"reader": 1888, "warm": 256, "port": 352 * len(MODES)}
TRACES = tuple(job + ".jsonl" for job in JOBS)


def trusted_probe(files):
    for name, pin in PROBES.items():
        check(name in files and digest(files[name]) == pin, "unrecognized test harness", name)


@contextmanager
def harness(root, folder):
    package, files = developer(folder)
    check(package == frozen(root)["package"], "not the frozen Developer package")
    trusted_probe(files)
    snapshot = {k: v for k, v in files.items() if k in PROBES or k.startswith(
        ("CSharp/Runtime/", "Godot/addons/")) or k == "CSharp/Resources/GameCueLab.bytes"}
    with TemporaryDirectory(prefix="gamecue-eval-") as temp:
        folder = Path(temp)
        for name in ("follow.py", "follow.cs.inc", "follow.gd.inc"):
            write(folder / name, files["dialogue/" + name])
        spec = importlib.util.spec_from_file_location("assessment_follow", folder / "follow.py")
        follow = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(follow)
        check(follow.MODES == MODES and follow.COLUMNS == PORT, "incompatible lifecycle harness")
        yield follow, snapshot


def scenario(public, job):
    """Projection reproduced from next/verify.py, including public names on vanished objects."""
    worlds, one, two = public
    views = [{**w, "items": [{**o, "tags": []} for o in w["items"]],
              "public_nouns": sorted({s for item in w["items"] for s in [item["label"], *item["names"]]})}
             for w in worlds]
    if job == "port":
        lines = [[*r, ""] for r in one] + two
        return {"worlds": views, "turns": [[*r, mode] for mode in MODES for r in lines]}
    result = {"worlds": [], "turns": [], "prewarm": job == "warm"}
    for slot in (range(-1, 6) if job == "reader" else (-1,)):
        prefix = "" if slot == -1 else f"drop{slot}."
        result["worlds"].extend({**w, "id": prefix + w["id"],
                                 "items": [item for i, item in enumerate(w["items"]) if i != slot]}
                                for w in views)
        result["turns"].extend([prefix + row[0], *row[1:]] for row in one)
    if job == "reader":
        result["turns"].extend(row[:4] for row in two)
    return result


def environment(host, engine, editor):
    def version(exe):
        return subprocess.check_output([exe, "--version"], text=True, timeout=30).splitlines()[0].strip()

    env = {"system": platform.system(), "machine": platform.machine(), "python": platform.python_version()}
    if host == "dotnet":
        env["sdk"] = version("dotnet")
        check(env["sdk"].startswith("10."), "requires .NET SDK 10")
    elif host == "godot":
        check(engine and engine.is_file(), "--engine must point to the Godot console executable")
        env["godot"] = version(engine.resolve(strict=True))
        check(env["godot"].startswith("4.8."), "requires Godot 4.8")
    else:
        check(editor and editor.is_file(), "--editor must point to the Unity 2022.3 editor executable")
        data = editor.resolve(strict=True).parent / "Data"
        env["mono"] = version(data / "MonoBleedingEdge/bin/mono.exe")
        env["unityCompiler"] = digest((data / "DotNetSdkRoslyn/csc.dll").read_bytes())
    return env


def validate(info, rows, lock, panel, host, job, batch):
    fields = PORT if job == "port" else BASIC
    check(set(info) == {"host", "panel", "job", "lock", "payload", "columns", "frequency", "setupTicks",
                        "warmTicks", "n", "environment"}, "unexpected header")
    check((info["host"], info["panel"], info["job"], info["lock"]) == (host, panel, job, lock),
          "trace identity mismatch")
    check(info["columns"] == list(fields) and info["payload"] == digest(encode(batch)), "changed projection")
    check(info["n"] == len(rows) == SIZE[job] == len(batch["turns"]), "incomplete job")
    check(all(type(info[k]) is int and info[k] >= 0 for k in ("frequency", "setupTicks", "warmTicks"))
          and info["frequency"] > 0 and (info["warmTicks"] > 0) == (job == "warm"), "invalid timing")
    allowed = {w["id"]: {(v, o["id"]) for o in w["items"] for v in o["verbs"]} for w in batch["worlds"]}
    for i, (r, turn) in enumerate(zip(rows, batch["turns"], strict=True)):
        check(type(r) is list and len(r) == len(fields) and type(r[-1]) is int and r[-1] >= 0, "row", job, i)
        check(all(type(x) is str for x in r[:4]) and r[3] and
              r[0] in ("preview", "clarify", "none", "cancel", "stale", "expired"), "decision", job, i)
        active = r[0] == "preview"
        check(r[4] is active and r[5] is active, "invalid receipt", job, i)
        permit = allowed[turn[0]]
        check(tuple(r[1:3]) in permit if active else r[1:3] == ["", ""], "impermissible pair", job, i)
        if job == "port":
            check(all(type(x) is bool for x in r[6:12]) and type(r[12]) is int and r[12] >= 0 and
                  all(type(x) is str for x in r[13:17]), "authority fields", i)
            check(tuple(r[13:15]) in permit if r[12] else r[13:15] == ["", ""], "write fields", i)
            check(tuple(r[15:17]) in permit if r[6] else r[15:17] == ["", ""], "prior fields", i)


def capture_job(path, follow, files, lock, panel, host, public, engine, editor):
    env = environment(host, engine, editor)
    for job in JOBS:
        batch = scenario(public, job)
        fields = PORT if job == "port" else BASIC
        with follow.runner(files, dialogue=job == "port") as run:
            if job == "port":
                projected = follow.payload(run, batch["worlds"], [r[:5] for r in batch["turns"][:352]])
            else:
                projected, hidden = run.dataset({"worlds": batch["worlds"], "cases": batch["turns"]})
                check(not any(hidden), "unexpected key")
                projected["prewarm"] = job == "warm"
            check(encode(batch) == encode(projected), "projection disagrees with consumer")
            result = run.launch(host, projected, engine, editor)
        raw = result.pop("rows")
        check(all(set(row) == set(fields) | {"tick"} for row in raw), "unexpected probe field")
        rows = [[r[k] for k in fields] for r in raw]
        head = {**result, "panel": panel, "job": job, "lock": lock, "payload": digest(encode(batch)),
                "n": len(rows), "columns": list(fields), "environment": env}
        validate(head, rows, lock, panel, host, job, batch)
        write(path / (job + ".jsonl"), encode(head) + b"".join(encode(r) for r in rows))
        print(panel, host, job, len(rows), "rows", flush=True)
    return save(path / "seal.json", hashes(path, ("attempt.json", *TRACES)))


def attempts(folder):
    if not folder.exists():
        return []
    check(folder.resolve(strict=True) == folder.absolute(), "linked attempt folder")
    names = sorted(p.name for p in folder.iterdir())
    check(names == [f"{i:04}" for i in range(1, len(names) + 1)], "unexpected attempt path")
    return [folder / name for name in names]


def capture(root, developer_folder, panel, host, engine, editor, *, retry=None):
    check(not (root / "evidence.json").exists(), "study already sealed")
    lock, public = committed(root)
    folder = root / "predictions" / panel / host
    older = attempts(folder)
    check(not any((path / "seal.json").exists() for path in older), "capture already complete")
    check(bool(older) == bool(retry), "incomplete attempt requires --retry-reason; never retry a sealed capture")
    if older:
        check(retry.strip() and len(retry) <= 240 and retry.isprintable(), "short infrastructure reason required")
        check(not all((older[-1] / name).is_file() for name in TRACES), "complete traces must not be rerun")
    with harness(root, developer_folder) as (follow, files):
        path = folder / f"{len(older) + 1:04}"
        path.mkdir(exist_ok=False, parents=True)
        save(path / "attempt.json", {"panel": panel, "host": host, "lock": lock, "retryReason": retry})
        try:
            pin = capture_job(path, follow, files, lock, panel, host, public[panel], engine, editor)
        except BaseException as exc:
            save(path / "failure.json", {"error": type(exc).__name__, "retained": [n for n in TRACES if (path / n).exists()]})
            raise
    print("job seal", panel, host, pin, flush=True)


def inspect_job(path, lock, panel, host, public):
    check(load(path, "seal.json") == hashes(path, ("attempt.json", *TRACES)), "job seal mismatch", panel, host)
    traces = {}
    for job in JOBS:
        lines = read(path, job + ".jsonl").splitlines()
        header, *rows = (json.loads(x, object_pairs_hook=form.unique) for x in lines)
        validate(header, rows, lock, panel, host, job, scenario(public, job))
        traces[job] = (header, rows)
    return traces


def inventory(root):
    """Resolve the six jobs and revalidate every row before any answer may be opened."""
    lock, public = committed(root)
    jobs, reports = {}, {}
    for panel in PANELS:
        for host in HOSTS:
            paths = attempts(root / "predictions" / panel / host)
            check(paths, "missing capture", panel, host)
            history = []
            for i, path in enumerate(paths):
                names = sorted(p.name for p in path.iterdir())
                check(set(names) <= {*TRACES, "attempt.json", "seal.json", "failure.json"}, "unexpected evidence")
                attempt = load(path, "attempt.json")
                check((attempt["panel"], attempt["host"], attempt["lock"]) == (panel, host, lock)
                      and bool(attempt["retryReason"]) == bool(i), "incorrect attempt metadata")
                if i < len(paths) - 1:
                    check("seal.json" not in names and not set(TRACES) <= set(names), "replaced successful attempt")
                else:
                    check("failure.json" not in names and "seal.json" in names, "unsealed job", panel, host)
                history.append({"path": path.relative_to(root).as_posix(), "files": hashes(path, names)})
            reports[f"{panel}/{host}"] = history
            jobs[panel, host] = inspect_job(paths[-1], lock, panel, host, public[panel])
    return {"lock": lock, "jobs": reports}, jobs


def seal(root):
    record, _ = inventory(root)
    print("six jobs sealed", save(root / "evidence.json", record), flush=True)


def sealed(root):
    raw = read(root, "evidence.json")
    record, jobs = inventory(root)
    check(encode(record, pretty=True) == raw, "sealed evidence changed")
    return jobs
