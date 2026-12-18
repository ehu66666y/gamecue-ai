"""Fit v1 data checks. Runtime choices are authored IDs and a stationary fallback."""
from __future__ import annotations

from collections import defaultdict
import json
import math
import os
from pathlib import Path
import re
import stat
import unicodedata

if __package__:
    from .encoder_host import fingerprint, plain_path
else:
    from encoder_host import fingerprint, plain_path


SEED = "gamecue.edge10.fit.v1"


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate-field")
        result[key] = value
    return result


def _metadata(root, path):
    """Inspect components beneath the caller's chosen root without following redirects."""
    current = root
    parts = path.relative_to(root).parts
    if not parts or ".." in parts:
        raise ValueError("expected-relative-json")
    # Recheck the selected directory too. Validation may be read much later.
    for part in ("", *parts):
        current /= part
        try:
            info = current.lstat()
        except FileNotFoundError:
            return None  # A reserved path need not exist.
        if (stat.S_ISLNK(info.st_mode) or
                getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
            raise ValueError("linked-file")
        if current != path:
            if not stat.S_ISDIR(info.st_mode):
                raise ValueError("expected-directory")
        elif not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError("linked-file")
    return info


def read(path, *, root=None):
    limit = 16 * 1024 * 1024
    if root is None:
        path = plain_path(path)
        root = path.parent.resolve(strict=True)
        path = root / path.name
    info = _metadata(root, path)
    if info is None or info.st_size > limit:
        raise ValueError("missing-or-large-recipe-input")
    with path.open("rb") as stream:
        opened = os.fstat(stream.fileno())
        if not os.path.samestat(info, opened) or opened.st_nlink != 1:
            raise ValueError("recipe-input-changed")
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("missing-or-large-recipe-input")
    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=_unique)


def _file(root, name, *, reserved=False):
    if not isinstance(name, str) or not name or "\0" in name:
        raise ValueError("expected-relative-json")
    relative = Path(name.replace("\\", "/"))
    path = Path(os.path.normpath(root / relative))
    if not path.is_relative_to(root):
        if reserved:
            return path  # An external test is only a name. Do not inspect its filesystem.
        raise ValueError("expected-relative-json")
    if (":" in name or relative.anchor or path == root
            or (not reserved and relative.suffix.lower() != ".json")
            or any(part != ".." and (part.endswith((" ", ".")) or
                   (os.name == "nt" and Path(part).is_reserved())) for part in relative.parts)):
        raise ValueError("expected-relative-json")
    return path


def _id(value, limit=64):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", value) or len(value) > limit:
        raise ValueError("invalid-id")
    return value


def plain(text, limit):
    if (not isinstance(text, str) or not text.strip() or len(text.encode("utf-16-le")) > 2 * limit
            or any(x in text for x in ("<", ">", "\x60\x60\x60"))
            or any(ord(c) < 32 or 127 <= ord(c) <= 159 or 0x2028 <= ord(c) <= 0x202E
                   or 0x2066 <= ord(c) <= 0x2069 for c in text)):
        raise ValueError("invalid-text")
    return text


def token(text):
    key = "".join(c for c in unicodedata.normalize("NFKC", plain(text, 256)).casefold()
                  if c.isalnum())
    if not key:
        raise ValueError("empty-token")
    return key


def _guards(values, limit):
    if not isinstance(values, list) or len(values) > limit:
        raise ValueError("invalid-guards")
    return [plain(v, 48) for v in values]


def _control(option):
    if set(option) - {"id", "label", "action", "targetId", "pace"}:
        raise ValueError("invalid-control-field")
    action = option["action"]
    moving = action in ("walk", "run", "follow")
    stopped = action in ("idle", "stop")
    if not moving and not stopped and action not in ("face", "interact"):
        raise ValueError("unsupported-action")
    pace = option.get("pace", 0)
    if (type(pace) not in (int, float) or not math.isfinite(pace)
            or (moving and not 0 < pace <= 1) or (not moving and pace != 0)):
        raise ValueError("invalid-pace")
    if not stopped:
        _id(option["targetId"])
    elif option.get("targetId") is not None:
        raise ValueError("stationary-target")


def _context(task, language, source):
    fallback = _id(task["fallback"])
    if task["kind"] == "control":
        options = source["options"]
        for option in options:
            _control(option)
        if (source["fallback"] != fallback or
                {o["id"]: o["action"] for o in options}.get(fallback) not in ("idle", "stop")):
            raise ValueError("stationary-fallback-required")
        binding = {"actorId": _id(source["actorId"]), "options": options,
                   "haltOn": _guards(source.get("haltOn", []), 32)}
    elif task["kind"] == "answer":
        source, = [cue for cue in source["cues"] if cue["id"] == task["id"]]
        options = source["routes"]
        if source["kind"] != "dialogue" or any(o["id"] == fallback for o in options):
            raise ValueError("answer-fallback-required")
        for option in options:
            plain(option["text"], 384)
        binding = {"routes": options, "fallback": plain(source["fallback"], 384)}
    else:
        raise ValueError("invalid-kind")
    if (source["id"] != task["id"] or source.get("language", language) != language
            or not isinstance(options, list) or not 2 <= len(options) <= 8):
        raise ValueError("context-mismatch")
    ids = [_id(option["id"], 16) for option in options]
    for option in options:
        plain(option["label"], 80)
    labels = [fallback, *(key for key in ids if key != fallback)]
    minimum = 2 if task["kind"] == "control" else 3
    if len(set(ids)) != len(ids) or not minimum <= len(labels) <= 9:
        raise ValueError("invalid-labels")
    return labels, binding


def blocked(binding, guards, text):
    value = text.casefold()
    return any(phrase.casefold() in value for phrase in binding.get("haltOn", []) + guards)


def _split(name, rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["language"], row["expected"]].append(row)
    train, calibration = [], []
    for group in sorted(groups):
        batch = sorted(groups[group], key=lambda r: fingerprint([SEED, name, r["id"]]))
        if len(batch) < 2:
            raise ValueError("need-two-per-label-and-language")
        count = max(1, (len(batch) + 2) // 4)
        calibration.extend(batch[:count])
        train.extend(batch[count:])
    return train, calibration


def _cases(path, task, names, texts):
    cases = read(path, root=task["recipeRoot"])
    if not isinstance(cases, list) or not 1 <= len(cases) <= 4096:
        raise ValueError("invalid-split-size")
    wanted = {(lang, label) for lang in task["bindings"] for label in task["labels"]}
    rows, observed = [], set()
    for case in cases:
        key, name = token(case["input"]), _id(case["id"])
        if name in names or key in texts:
            raise ValueError("duplicate-or-overlapping-splits")
        texts.add(key)
        names.add(name)
        observed.add((case["language"], case["expected"]))
        rows.append({k: case[k] for k in ("id", "language", "input", "expected")})
    if observed != wanted:
        raise ValueError("cover-each-label-and-language")
    return sorted(rows, key=lambda row: row["id"])


def _references(root, specs):
    """Reserve held-out paths across the whole recipe before reading any task."""
    def key(path):
        # Metadata only. File identity catches short names and case aliases as well.
        info = _metadata(root, path) if path.is_relative_to(root) else None
        if info is not None and info.st_ino:
            return info.st_dev, info.st_ino
        return os.path.normcase(str(path))

    tasks, development, validation, tests = [], set(), set(), set()
    for spec in specs:
        if not isinstance(spec["sources"], dict) or not spec["sources"]:
            raise ValueError("invalid-task")
        sources = {lang: _file(root, name) for lang, name in spec["sources"].items()}
        files = {part: _file(root, spec[part]) for part in ("train", "validation", "calibration")
                 if part in spec}
        if "calibration" in files and key(files["train"]) == key(files["calibration"]):
            raise ValueError("overlapping-files")
        development.update(key(file) for file in sources.values())
        development.update(key(file) for part, file in files.items() if part != "validation")
        validation.add(key(files["validation"]))
        if spec.get("test") is not None:
            tests.add(key(_file(root, spec["test"], reserved=True)))
        tasks.append((spec, sources, files))
    if not development.isdisjoint(validation) or not tests.isdisjoint(development | validation):
        raise ValueError("overlapping-files")
    return tasks


def load(path):
    """Read the contexts and development rows only. Test paths are never opened."""
    # Resolve only the explicitly selected directory (e.g. macOS /var/folders).
    # All files read on behalf of the recipe must stay beneath that directory.
    config = read(path)
    root = path.parent.resolve(strict=True)
    if (type(config["version"]) is not int or config["version"] != 1
            or not isinstance(config["tasks"], list) or not 1 <= len(config["tasks"]) <= 32):
        raise ValueError("expected-fit-v1")
    tasks = {}
    for spec, sources, files in _references(root, config["tasks"]):
        name = _id(spec["id"])
        if name in tasks:
            raise ValueError("invalid-task")
        block = spec.get("block", {})
        if (not isinstance(block, dict) or set(block) - set(sources)
                or (block and spec["kind"] != "control")):
            raise ValueError("invalid-block")
        task = {"kind": spec["kind"], "bindings": {}, "block": {}, "recipeRoot": root}
        for language in sorted(sources):
            if len(language) > 35 or not re.fullmatch(r"[A-Za-z0-9]{1,8}(-[A-Za-z0-9]{1,8})*", language):
                raise ValueError("invalid-language")
            context = read(sources[language], root=root)
            labels, binding = _context(spec, language, context)
            if task.get("labels", labels) != labels:
                raise ValueError("language-label-order")
            task["labels"] = labels
            task["bindings"][language] = binding
            task["block"][language] = _guards(block.get(language, []), 64)

        ids, texts = set(), set()
        rows = _cases(files["train"], task, ids, texts)
        if "calibration" in files:
            task["train"] = rows
            task["calibration"] = _cases(files["calibration"], task, ids, texts)
        else:
            task["train"], task["calibration"] = _split(name, rows)
        if len(task["train"]) > 512:
            raise ValueError("too-many-training-rows")
        task.update(validation=files["validation"], ids=ids, texts=texts)
        tasks[name] = task
    return _id(config["environment"]), dict(sorted(tasks.items()))


def held_out(tasks):
    """Only called after hashing the final profile, including all thresholds."""
    development = set().union(*(task["texts"] for task in tasks.values()))
    return {name: _cases(task["validation"], task, set(task["ids"]), development.copy())
            for name, task in tasks.items()}
