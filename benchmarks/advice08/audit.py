"""Input projection, immutable method manifest and independent replay of the recorded decisions."""

import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BENCH = HERE.relative_to(ROOT)
RUNTIME = Path("packages/com.lsm.gameai/Runtime")
HOST = Path("src/LSM.GameAI.Review")
METHOD = ("Advice08.csproj", "NativeHost.cs", "Program.cs", "run.py", "audit.py", "scoring.py", "PROTOCOL.md")
LANGS = ("zh", "en")
POLICIES = ("grammar", "bge", "selective", "all")
MODELS = {"zh": "5a88d266870fbd27c6f329df60de80e2d4cf3bbd5e6f080bd5c1b2e5abb12039",
          "en": "b6a17ea36a2961f946861c805c5e94e2726ca3eb943868d79ee3f9cb75eef14a",
          "qwen": "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"}
NATIVE = "51a589fae03de7086cf35d48281c28b012cb2f729bc0974ecd3558d504c08100"
SETTINGS = {"floor": 7200, "margin": 500, "quorum": 1, "threads": 2, "deadlineMs": 10000,
            "perMinute": 60, "families": ["bge"], "aliasOrder": "descending cosine then source index"}
PUBLISHED = tuple("LSM.GameAI.Review" + suffix for suffix in (".dll", ".deps.json", ".runtimeconfig.json"))
BINARIES = set(PUBLISHED) | {"LSM.GameAI.dll", "Advice08.dll", "Advice08.deps.json", "Advice08.runtimeconfig.json"}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def canonical(data):
    return json.dumps(data, allow_nan=False, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sha(file):
    hasher = hashlib.sha256()
    with file.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            hasher.update(block)
    return hasher.hexdigest()


def read_bytes(data):
    def unique(pairs):
        result = dict(pairs)
        require(len(result) == len(pairs), "duplicate JSON key")
        return result

    def invalid(_):
        raise ValueError("non-finite JSON number")

    return json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique, parse_constant=invalid)


def source_hashes(root=ROOT):
    files = [Path("global.json"), Path("Directory.Build.props"), Path("NuGet.Config"),
             Path("src/LSM.GameAI/LSM.GameAI.csproj"), *(BENCH / name for name in METHOD)]
    files.extend(p.relative_to(root) for p in (root / RUNTIME).rglob("*.cs"))
    files.extend(p.relative_to(root) for p in (root / HOST).iterdir() if p.suffix in (".cs", ".csproj", ".txt"))
    return {p.as_posix(): sha(root / p) for p in sorted(files)}


def method_hash(sources):
    return digest(canonical({name: sources[(BENCH / name).as_posix()] for name in METHOD}))


def binaries(root):
    return {name: sha(root / ("host" if name in PUBLISHED else "client") / name) for name in sorted(BINARIES)}


def verify_native(manifest):
    require(len(manifest) == 22, "native file count")
    lines = [f"{name} {size} {checksum.upper()}" for name, size, checksum in manifest]
    require(digest("\n".join(lines).encode()) == NATIVE, "native manifest")


def exact(obj, fields):
    require(type(obj) is dict and set(obj) == set(fields.split()), "unexpected or missing field")


def identifier(value):
    return type(value) is str and re.fullmatch(r"[a-zA-Z0-9_.-]{1,64}", value)


def line(text, limit):
    require(type(text) is str and text.strip() and len(text.encode("utf-16-le")) <= 2 * limit and
            not re.search(r"[\x00-\x1f\x7f-\x9f\u2028-\u202e\u2066-\u2069]", text), "invalid single line")


def inputs(directory):
    # Open two names only. Never discover siblings or pass the original path to a worker.
    files = {key: (directory / key).read_bytes() for key in ("worlds.json", "masked.json")}
    rooms, rows = (read_bytes(blob) for blob in files.values())
    require(type(rooms) is list and len(rooms) == 6, "expected six worlds")
    worlds = {}
    for room in rooms:
        exact(room, "id kind noun items")
        require(identifier(room["id"]) and room["id"] not in worlds and room["kind"] in ("bring", "inspect"),
                "invalid world")
        exact(room["noun"], "zh en")
        items = room["items"]
        require(type(items) is list and 3 <= len(items) <= 5, "expected three to five items")
        for item in items:
            exact(item, "id zh en")
            require(identifier(item["id"]), "invalid item ID")
        require(len({i["id"] for i in items}) == len(items), "duplicate item")
        for lang in LANGS:
            line(room["noun"][lang], 64)
            for item in items:
                line(item[lang], 120)
            require(len({i[lang].strip().casefold() for i in items}) == len(items), "duplicate public label")
        worlds[room["id"]] = room
    require(type(rows) is list and 1 <= len(rows) <= 10000, "invalid masked count")
    seen = set()
    for row in rows:
        require(type(row) is list and len(row) == 3 and row[0] in worlds and row[1] in LANGS, "invalid masked row")
        line(row[2], 256)
        require(tuple(row) not in seen, "duplicate masked input")
        seen.add(tuple(row))
    require(len({tuple(r[:2]) for r in rows}) == len(rooms) * 2, "incomplete world/language coverage")
    batches = {}
    for lang in LANGS:
        projected = [{"id": w["id"], "kind": w["kind"], "noun": w["noun"][lang],
                      "items": [{"id": i["id"], "label": i[lang]} for i in w["items"]]} for w in rooms]
        projected_rows = [{"index": n, "world": row[0], "text": row[2]} for n, row in enumerate(rows) if row[1] == lang]
        batches[lang] = canonical({"lang": lang, "worlds": projected, "rows": projected_rows})
    return worlds, rows, batches, {name: digest(data) for name, data in {**files, **batches}.items()}


def validate_us(*times):
    require(all(type(t) is int and t >= 0 for t in times), "invalid elapsed microseconds")


def outcome(route, target, reason):
    return {"route": route, "target": target, "reason": reason}


def verify_row(row, room, cached):
    exact(row, "index grammar scope localUs review")
    validate_us(row["localUs"])
    grammar, scope, r = row["grammar"], row["scope"], row["review"]
    exact(grammar, "route target reason")
    ids = [i["id"] for i in room["items"]]
    require(type(scope) is list and all(type(i) is int and 0 <= i < len(ids) for i in scope) and
            scope == sorted(set(scope)), "invalid candidate projection")
    require(grammar["route"] in ("preview", "clarify", "none", "cancel", "blocked", "stale") and
            identifier(grammar["reason"]), "unexpected grammar outcome")
    require(grammar["target"] in ids if grammar["route"] == "preview" else grammar["target"] is None,
            "grammar target")
    if grammar["route"] == "preview":
        require(ids.index(grammar["target"]) in scope, "preview outside the eligible set")
    eligible = grammar["route"] == "clarify" and grammar["reason"] in ("ambiguous", "no_target") and len(scope) >= 2
    require(eligible == (r is not None), "eligibility mismatch")
    if not eligible:
        return {name: grammar for name in POLICIES}
    exact(r, "hit dimension scores order gate bge reviewed reply labelsUs queryUs rankUs planUs bgeUs forkUs "
             "throttleUs brokerUs finishUs")
    validate_us(*(r[key] for key in r if key.endswith("Us") and key not in ("bgeUs", "forkUs")))
    require(r["hit"] is (room["id"] in cached), "cache state mismatch")
    cached.add(room["id"])
    scores = r["scores"]
    require(type(scores) is list and len(scores) == len(scope) and
            all(type(i) is int and -10000 <= i <= 10000 for i in scores), "cosine shape or bounds")
    ranked = sorted(zip(scope, scores), key=lambda pair: -pair[1])
    require(canonical(r["order"]) == canonical([i for i, _ in ranked]), "alias order mismatch")
    decisive = ranked[0][1] >= SETTINGS["floor"] and ranked[0][1] - ranked[1][1] >= SETTINGS["margin"]
    require(r["gate"] == ("consensus" if decisive else "uncertain"), "gate mismatch")
    if decisive:
        validate_us(r["bgeUs"], r["forkUs"])
        require(r["bge"] == outcome("preview", ids[ranked[0][0]], "consensus"), "wrong BGE binding")
    else:
        require(r["bge"] is None and r["bgeUs"] is None and r["forkUs"] is None, "spurious local vote")
    reply = r["reply"]
    exact(reply, "source decision choiceId reason")
    source, action, choice, reason = (reply[k] for k in ("source", "decision", "choiceId", "reason"))
    if source == "local":
        require(action == "abstain" and choice is None and reason in
                ("disabled", "timeout", "limit", "replay", "invalid", "unavailable", "cancelled"), "invalid fallback")
        expected = outcome("clarify", None, reason)
    else:
        require(source == "gguf" and reason == "ok", "unexpected model source")
        if action == "preview":
            aliases = {f"c{rank + 1}": ids[i] for rank, (i, _) in enumerate(ranked)}
            require(choice in aliases, "unknown alias")
            expected = outcome("preview", aliases[choice], "reviewed")
        else:
            require(action in ("abstain", "clarify") and choice is None, "unrecognized model decision")
            expected = outcome("clarify", None, action)
    if r["reviewed"] == outcome("clarify", None, "timeout") and expected["reason"] != "timeout":
        require(r["brokerUs"] + r["finishUs"] + (r["forkUs"] or r["planUs"]) >= SETTINGS["deadlineMs"] * 1000 - 1000,
                "unexpected expired decision")
    else:
        require(r["reviewed"] == expected, "coordinator/response mismatch")
    return {"grammar": grammar, "bge": r["bge"] or grammar, "selective": r["bge"] or r["reviewed"],
            "all": r["reviewed"]}


def verify(raw, worlds, rows, hashes, sources):
    exact(raw, "schema mode method sources inputs settings models native binaries sdk brokerStartUs runs")
    require(raw["schema"] == "advice08-v1" and raw["mode"] in ("pilot", "capture"), "unsupported run")
    require(raw["sources"] == sources and raw["method"] == method_hash(sources), "changed sources or method")
    require(raw["inputs"] == hashes and canonical(raw["settings"]) == canonical(SETTINGS), "data or gate mismatch")
    verify_native(raw["native"])
    require(raw["models"] == MODELS and set(raw["binaries"]) == BINARIES and
            all(re.fullmatch("[0-9a-f]{64}", h) for h in raw["binaries"].values()), "invalid file fingerprints")
    require(re.fullmatch(r"10\.\d+\.\d+", raw["sdk"]), "unexpected SDK")
    validate_us(raw["brokerStartUs"])
    require(type(raw["runs"]) is list and [r["lang"] for r in raw["runs"]] == list(LANGS), "language order")
    paired = [None] * len(rows)
    dispatches = 0
    for run in raw["runs"]:
        exact(run, "lang verifyUs openUs rows")
        validate_us(run["verifyUs"], run["openUs"])
        indices = [i for i, entry in enumerate(rows) if entry[1] == run["lang"]]
        require(canonical([r["index"] for r in run["rows"]]) == canonical(indices), "rows missing or reordered")
        cached = set()
        for index, row in zip(indices, run["rows"]):
            room = worlds[rows[index][0]]
            paired[index] = verify_row(row, room, cached)
            if row["review"] is not None:
                dim = row["review"]["dimension"]
                require(type(dim) is int and dim == (512 if run["lang"] == "zh" else 384), "encoder dimension")
                require(dispatches >= SETTINGS["perMinute"] or row["review"]["throttleUs"] == 0,
                        "unexpected early throttle")
                dispatches += 1
    require(all(paired), "unaccounted row")
    return paired
