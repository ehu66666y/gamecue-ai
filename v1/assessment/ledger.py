"""Immutable study inputs and panel commitments. No inference or scoring here."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
import unicodedata

import form
from form import check

HERE = Path(__file__).resolve().parent
PUBLIC = HERE.parents[1] / "next" / "transfer"
PANELS = ("A", "B")
HOSTS = ("dotnet", "godot", "unity")
JOBS = ("reader", "warm", "port")
MODES = ("passive", "all", "before", "after", "denied", "late_deny", "changed", "replace",
         "interrupt_guard", "interrupt_write", "new_input", "roll_back", "timeout", "too_late",
         "edit_frame", "lost_ack")
OPEN = tuple("open/" + f for f in form.OPEN)
FILES = (*OPEN, *("sealed/" + f for f in form.HIDDEN), *("review/" + f for f in form.RATINGS))
CODE = ("assess.py", "ledger.py", "runtime.py", "form.py", "scores.py")
DOCS = ("PROTOCOL.md", "PROTOCOL.zh-CN.md", "ROLES.md", "ROLES.zh-CN.md")
HEX = re.compile("[0-9a-f]{64}")
VERSION = "gamecue.assessment.4.v1"


def encode(value, *, pretty=False):
    return (json.dumps(value, allow_nan=False, ensure_ascii=False, sort_keys=True,
                       indent=2 if pretty else None, separators=None if pretty else (",", ":")) + "\n").encode()


def digest(raw):
    return sha256(raw).hexdigest()


def checked(root, relative):
    key = PurePosixPath(relative)
    check(key.parts and key.as_posix() == relative and not key.is_absolute() and ".." not in key.parts
          and not any(c in relative for c in ("\\", ":", "\r", "\n")), "unsafe file name")
    path = root.joinpath(*key.parts)
    check(path.is_file() and path.resolve(strict=True) == path.absolute(), "missing or linked", relative)
    return path


def read(root, name):
    return checked(root, name).read_bytes()


def load(root, name):
    return json.loads(read(root, name), object_pairs_hook=form.unique)


def hashes(root, names):
    return {name: digest(read(root, name)) for name in names}


def write(path, raw):
    check(path.parent.resolve(strict=True) == path.parent.absolute(), "linked destination")
    with path.open("xb") as stream:
        stream.write(raw)


def save(path, value):
    raw = encode(value, pretty=True)
    write(path, raw)
    return digest(raw)


def manifest(raw):
    entries = {}
    for line in raw.decode().splitlines():
        pin, sep, name = line.partition("  ")
        check(HEX.fullmatch(pin) and sep and name and name not in entries, "invalid manifest entry")
        entries[name] = pin
    check(entries and len({x.casefold() for x in entries}) == len(entries), "empty or colliding manifest")
    return entries


def developer(root):
    """Hash every allowlisted byte once and keep the runtime snapshot, never a live source link."""
    outer = read(root, "SHA256SUMS.txt")
    table = manifest(outer)
    check("DevKit/SHA256SUMS.txt" in table, "supply the full Developer folder")
    actual = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
    check(actual == set(table) | {"SHA256SUMS.txt"}, "extra or missing Developer file")
    runtime = {}
    for path, pin in table.items():
        data = read(root, path)
        check(digest(data) == pin, "changed Developer file", path)
        if path.startswith("DevKit/"):
            runtime[path[7:]] = data
    inner = runtime.pop("SHA256SUMS.txt")
    check(manifest(inner) == {key: digest(value) for key, value in runtime.items()}, "DevKit ledger mismatch")
    return {"developerSHA256": digest(outer), "devkitSHA256": digest(inner), "files": len(table)}, runtime


def fingerprint(text):
    text = "".join(c for c in unicodedata.normalize("NFKC", text).casefold() if c.isalnum())
    return digest(text.encode("utf8"))


def deny_sets(table):
    check(isinstance(table, dict) and set(table) == {"scene", "text"}, "deny schema")
    for values in table.values():
        check(isinstance(values, list) and all(type(x) is str and HEX.fullmatch(x) for x in values),
              "invalid exclusion hash")
    return {key: set(value) for key, value in table.items()}


def exclusions(paths, rehearsal):
    merged = {"scene": set(), "text": set()}
    for path in paths:
        part = deny_sets(json.loads(path.read_bytes(), object_pairs_hook=form.unique))
        for key in merged:
            merged[key].update(part[key])
    check(rehearsal or all(merged.values()), "live freeze needs the development exclusions")
    # Only already-disclosed panels. No directory discovery of private experiments.
    for pair in ("ab", "cd", "ef", "gh", "ij", "kl", "mn", "op"):
        if pair == "op" and rehearsal:
            continue
        for panel in pair.upper():
            root = PUBLIC / ("3" + pair) / panel / "open"
            merged["scene"].update(fingerprint(w["id"]) for w in load(root, "worlds.json"))
            one, two = load(root, "masked.json"), load(root, "follow.json")
            merged["text"].update(fingerprint(row[2]) for row in one + two)
            merged["text"].update(fingerprint(row[4]) for row in two)
    return {key: sorted(values) for key, values in merged.items()}


def freeze(root, folder, paths, *, rehearsal=False):
    check(not root.exists() or root.is_dir() and not any(root.iterdir()), "freeze into a new empty directory")
    package, files = developer(folder)
    from runtime import trusted_probe
    trusted_probe(files)
    deny = exclusions(paths, rehearsal)
    root.mkdir(parents=True, exist_ok=True)
    for name in DOCS:
        write(root / name, read(HERE, name))
    save(root / "deny.json", deny)
    record = {"schema": VERSION, "purpose": "rehearsal-3OP" if rehearsal else "prospective-4AB",
              "package": package, "assessment": hashes(HERE, CODE),
              "rules": hashes(root, (*DOCS, "deny.json")),
              "exclusions": {k: len(v) for k, v in deny.items()},
              "denySources": [digest(p.read_bytes()) for p in paths]}
    print("freeze", save(root / "freeze.json", record), record["purpose"], record["exclusions"], flush=True)


def frozen(root):
    record = load(root, "freeze.json")
    check(record.get("schema") == VERSION and record.get("purpose") in ("rehearsal-3OP", "prospective-4AB"),
          "wrong study type")
    check(hashes(HERE, CODE) == record["assessment"], "assessment source changed after freeze")
    check(hashes(root, (*DOCS, "deny.json")) == record["rules"], "protocol or exclusion list changed")
    check(hashes(HERE, DOCS) == {n: record["rules"][n] for n in DOCS}, "local roles or protocol changed")
    return record


def screen(root, panels=PANELS):
    frozen(root)
    deny = deny_sets(load(root, "deny.json"))
    known = {"scene": set(), "text": set()}
    problems, inputs = {}, {}
    for panel in panels:
        directory = root / panel
        for path in OPEN:
            checked(root, panel + "/" + path)
        worlds, first, follow = inputs[panel] = form.public(directory / "open")
        for field, values in (("scene", [w["id"] for w in worlds]),
                              ("turn", [t[2] for t in first + follow]), ("lead", [t[4] for t in follow])):
            key = "scene" if field == "scene" else "text"
            for i, text in enumerate(values):
                identifier = fingerprint(text)
                if identifier in deny[key] or identifier in known[key] or identifier == fingerprint(""):
                    problems.setdefault(f"{panel}/{field}", []).append(i)
                known[key].add(identifier)
    check(not problems, "duplicate normalized entries, zero-based", encode(problems).decode().strip())
    return inputs


def procedure(root):
    return {"groups": PANELS, "hosts": HOSTS, "jobs": JOBS, "modes": MODES,
            "files": hashes(root, ("freeze.json", "commitments.json"))}


def commit(root):
    # Private answers and reviews are committed as opaque bytes, never parsed here.
    screen(root)
    check(not (root / "procedure.json").exists(), "study already committed")
    table = {panel: hashes(root / panel, FILES) for panel in PANELS}
    save(root / "commitments.json", table)
    pin = save(root / "procedure.json", procedure(root))
    print("committed", sum(map(len, table.values())), "files, procedure", pin, flush=True)


def committed(root):
    doc = read(root, "procedure.json")
    check(doc == encode(procedure(root), pretty=True), "procedure or commitment changed")
    table = load(root, "commitments.json")
    check(set(table) == set(PANELS), "panel mismatch")
    public = screen(root)
    for panel, entries in table.items():
        check(set(entries) == set(FILES) and all(HEX.fullmatch(x) for x in entries.values()), "commitment schema")
        check(hashes(root / panel, OPEN) == {n: entries[n] for n in OPEN}, "public inputs changed", panel)
    return digest(doc), public
