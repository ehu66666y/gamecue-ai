"""Validate the game-owned labels and guard the boundary between splits."""
import hashlib
import json
import re
import unicodedata


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save(path, data):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(data, stream, allow_nan=False, ensure_ascii=False, indent=2)
        stream.write("\n")


def check_id(value):
    if not isinstance(value, str) or not re.fullmatch("[A-Za-z0-9_.-]{1,64}", value):
        raise ValueError("Invalid ID")
    return value


def load_spec(path):
    config = read(path)
    if config["version"] != 1 or not 1 <= len(config["tasks"]) <= 32:
        raise ValueError("Expected 1 to 32 tasks in a version 1 recipe.")
    check_id(config["environment"])
    tasks = {}
    for spec in config["tasks"]:
        key, kind = check_id(spec["id"]), spec["kind"]
        fallback = check_id(spec["fallback"])
        if kind not in ("control", "answer") or key in tasks or not spec["sources"]:
            raise ValueError(f"Invalid or duplicate task {key}")
        contexts, keys = {}, []
        for language, source in spec["sources"].items():
            check_id(language)
            blob = read(path.parent / source)
            if kind == "control":
                context = blob
                actions = {opt["id"]: opt["action"] for opt in context["options"]}
                if context["fallback"] != fallback or actions.get(fallback) not in ("idle", "stop"):
                    raise ValueError("Control fallback must be stationary.")
                options = context["options"]
            else:
                context, = [cue for cue in blob["cues"] if cue["id"] == key]
                options = context["routes"]
                if any(x["id"] == fallback for x in options):
                    raise ValueError("Answer fallback must be a separate ID.")
            if context["id"] != key or context.get("language", language) != language:
                raise ValueError("Source ID or language mismatch.")
            context["language"] = language
            ids = [check_id(x["id"]) for x in options]
            current = [fallback] + [v for v in ids if v != fallback]
            if (len(set(ids)) != len(ids) or not 3 <= len(current) <= 9 or len(ids) > 8 or
                    any(len(token) > 16 for token in ids) or (keys and keys != current)):
                raise ValueError("Provide 2–8 distinct targets in the same order in each language.")
            keys = current
            contexts[language] = context
        guards = spec.get("block", {})
        if not isinstance(guards, dict) or (guards and kind != "control"):
            raise ValueError("Block phrases are only for control tasks.")
        for lang, phrases in guards.items():
            if lang not in contexts or not isinstance(phrases, list) or len(phrases) > 64 or any(
                    not isinstance(p, str) or not p.strip() or len(p) > 48 for p in phrases):
                raise ValueError("Invalid control block phrase.")
        task = {"kind": kind, "keys": keys, "contexts": contexts, "splits": {}, "sha256": {}, "guards": guards}
        seen, names = set(), set()
        for split in ("train", "validation", "test"):
            source = path.parent / spec[split]
            rows = read(source)
            if not rows or not isinstance(rows, list):
                raise ValueError(f"Missing {split} rows for {key}")
            for row in rows:
                phrase, name = row["input"], check_id(row["id"])
                if (row["language"] not in contexts or row["expected"] not in keys or not isinstance(phrase, str)
                        or not 1 <= len(phrase.encode("utf-16-le")) <= 512
                        or any(ord(ch) < 32 or ch in "<>" for ch in phrase) or "```" in phrase):
                    raise ValueError(f"Bad {split} case {name}")
                token = "".join(x for x in unicodedata.normalize("NFKC", phrase).casefold() if x.isalnum())
                if not token or token in seen or name in names:
                    raise ValueError(f"Duplicate case or split leakage at {name}")
                seen.add(token)
                names.add(name)
            if split != "test":
                for language in contexts:
                    if {r["expected"] for r in rows if r["language"] == language} != set(keys):
                        raise ValueError(f"Cover every label in {language} {split}")
            task["splits"][split] = rows
            task["sha256"][split] = digest(source)
        tasks[key] = task
    return config["environment"], tasks


def summary(tasks):
    return {key: {"kind": t["kind"], "labels": t["keys"], "sha256": t["sha256"],
                  "counts": {s: len(rows) for s, rows in t["splits"].items()}} for key, t in tasks.items()}
