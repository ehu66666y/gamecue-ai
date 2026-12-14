"""Public projection and optional frozen comparison. No case keys, model calls or directory discovery."""

from dataclasses import dataclass
from hashlib import sha256
import json
import re


VERBS = {"bring": {"zh": ["拿来", "递给我"], "en": ["bring"]},
         "inspect": {"zh": ["检查"], "en": ["inspect"]}}
LANGS = ("zh", "en")
ROUTES = ("none", "cancel", "preview", "clarify")
VARIANTS = ("labels", "grid", "aliases", "scene")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def exact(obj, fields):
    check(type(obj) is dict and set(obj) == set(fields.split()), "Unexpected JSON fields")


def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, allow_nan=False,
                       separators=(",", ":")) + "\n").encode("utf-8")


def digest(data):
    return sha256(data).hexdigest().upper()


def load(data):
    def unique(pairs):
        result = dict(pairs)
        check(len(result) == len(pairs), "Duplicate JSON field")
        return result

    def invalid(_):
        raise ValueError("Non-finite number")

    return json.loads(data, object_pairs_hook=unique, parse_constant=invalid)


def line(value, limit):
    return type(value) is str and bool(value.strip()) and len(value.encode("utf-16-le")) <= 2 * limit and \
        not re.search(r"[\x00-\x1f\x7f-\x9f\u2028-\u202e\u2066-\u2069]", value)


def read_worlds(data):
    worlds = {}
    rows = load(data)
    check(type(rows) is list and len(rows) == 6, "Expected six worlds")
    for world in rows:
        exact(world, "id kind noun items")
        key, items = world["id"], world["items"]
        check(line(key, 64) and key not in worlds and world["kind"] in VERBS, "Invalid world")
        exact(world["noun"], "zh en")
        check(type(items) is list and 3 <= len(items) <= 5, "Expected three to five items")
        for item in items:
            exact(item, "id zh en")
            check(line(item["id"], 64), "Invalid item")
        check(len({item["id"] for item in items}) == len(items), "Duplicate item")
        for lang in LANGS:
            check(line(world["noun"][lang], 64) and all(line(i[lang], 120) for i in items), "Invalid public term")
            check(len({i[lang].strip().casefold() for i in items}) == len(items), "Duplicate public label")
        worlds[key] = world
    return worlds


def valid_cell(item):
    return all(type(item.get(k)) is int and -32767 <= item[k] <= 32767 for k in ("x", "y"))


def valid_groups(groups):
    return type(groups) is list and 1 <= len(groups) <= 8 and all(
        type(g) is list and 1 <= len(g) <= 8 and all(line(s, 48) for s in g) for g in groups)


def read_layout(worlds, data):
    """Identity and order are structural. Missing feature values only disable affected trials."""
    layouts = load(data)
    check(type(layouts) is list and len(layouts) == len(worlds), "Layout world coverage")
    result = {}
    for layout, world in zip(layouts, worlds.values()):
        exact(layout, "id items")
        check(layout["id"] == world["id"] and type(layout["items"]) is list and
              len(layout["items"]) == len(world["items"]), "Layout world order or item coverage")
        for info, item in zip(layout["items"], world["items"]):
            check(type(info) is dict and info.get("id") == item["id"] and set(info) <= {"id", "x", "y", *LANGS},
                  "Layout item order or fields")
        result[world["id"]] = layout["items"]
    return result


def layout_pin(world_data, layout_data):
    layouts = read_layout(read_worlds(world_data), layout_data)
    cells = [c for items in layouts.values() for c in items]
    return dict(schema="spatial08-layout-v1", worldsSha256=digest(world_data), layoutSha256=digest(layout_data),
                items=len(cells), invalidCells=sum(not valid_cell(cell) for cell in cells),
                invalidFeatures={lang: sum(not valid_groups(c.get(lang)) for c in cells) for lang in LANGS})


@dataclass
class Panel:
    worlds: dict
    turns: list
    routes: list
    scopes: list
    variants: tuple
    mapping: list
    tasks: list
    hashes: dict
    archived: dict


def task(world, lang, text, scope, layout, variant):
    aliases = variant in ("aliases", "scene")
    geometry = variant in ("grid", "scene")
    items = []
    valid = True
    for slot in scope:
        label = world["items"][slot][lang]
        cell = layout[slot] if layout is not None else {}
        groups = cell.get(lang) if aliases else [[label]]
        if aliases and not valid_groups(groups):
            valid, groups = False, []
        item = dict(label=label, features=groups, x=None, y=None)
        if geometry:
            if valid_cell(cell):
                item.update(x=cell["x"], y=cell["y"])
            else:
                valid = False
        items.append(item)
    return dict(text=text, kind=world["kind"], lang=lang, noun=world["noun"][lang],
                prefixes=VERBS[world["kind"]][lang], valid=valid, items=items)


def read_panel(folder, layout=None, receipt=None, advice=None):
    blobs = {f: (folder / f).read_bytes() for f in ("worlds.json", "masked.json", "routes.json")}
    worlds = read_worlds(blobs["worlds.json"])
    layouts = {}
    if layout is not None:
        blobs["layout.json"] = layout.read_bytes()
        layouts = read_layout(worlds, blobs["layout.json"])
    if receipt is not None:
        check(layout is not None, "Receipt needs a layout")
        blobs["receipt.json"] = receipt.read_bytes()
        check(encode(load(blobs["receipt.json"])) == encode(layout_pin(blobs["worlds.json"], blobs["layout.json"])),
              "Worlds or layout changed after pinning")

    turns = load(blobs["masked.json"])
    routes = load(blobs["routes.json"])
    check(type(turns) is type(routes) is list and len(turns) == len(routes) == 192, "Expected 192 projected turns")
    variants = VARIANTS if layouts else ("labels",)
    seen, scopes, mapping, tasks = set(), [], [], []
    for index, (turn, row) in enumerate(zip(turns, routes)):
        check(type(turn) is list and len(turn) == 3, "Masked fields")
        world, lang, text = turn
        # The projection can hold 512 units. Let the SDK abstain on a phrase over its 256-character limit.
        check(world in worlds and lang in LANGS and line(text, 512) and tuple(turn) not in seen, "Invalid masked turn")
        seen.add(tuple(turn))
        exact(row, "index grammar scope")
        check(type(row["index"]) is int and row["index"] == index, "Projection row order")
        scope, host = row["scope"], row["grammar"]
        exact(host, "route reason target")
        ids = [i["id"] for i in worlds[world]["items"]]
        check(host["route"] in ROUTES and line(host["reason"], 80) and
              (host["target"] in ids if host["route"] == "preview" else host["target"] is None), "Host outcome")
        check(type(scope) is list and all(type(i) is int and 0 <= i < len(ids) for i in scope)
              and len(scope) == len(set(scope)), "Invalid scope")
        scopes.append(tuple(ids[i] for i in scope))
        if not scope:
            continue
        check(host["route"] == "clarify" and host["reason"] in ("ambiguous", "no_target") and len(scope) >= 2,
              "Scope on ineligible turn")
        # Rotate arm order deterministically. Workers see no original row index, world, item ID or host decision.
        offset = index % len(variants)
        for variant in variants[offset:] + variants[:offset]:
            mapping.append((index, variant))
            tasks.append(task(worlds[world], lang, text, scope, layouts.get(world), variant))
    check(len({tuple(t[:2]) for t in turns}) == 12, "Incomplete bilingual world coverage")
    panel = Panel(worlds, turns, routes, scopes, variants, mapping, tasks,
                  {name: digest(data) for name, data in blobs.items()}, {})
    if advice is not None:
        projection = (folder / "projection.json").read_bytes()
        source = advice.read_bytes()
        panel.hashes.update({"projection.json": digest(projection), "predictions.json": digest(source)})
        panel.archived = read_advice(panel, load(projection), load(source))
    return panel


def read_advice(panel, projection, source):
    """Bind optional prior decisions to the broker projection. No scores enter a worker."""
    check(source["schema"] == "advice08-v1" and source["mode"] == "capture"
          and projection["adviceMethod"] == source["method"], "Unexpected anonymous capture")
    for name in ("worlds.json", "masked.json", "predictions.json"):
        check(projection["anonymous"][name].upper() == panel.hashes[name], "Projection archive digest mismatch")
        if name != "predictions.json":
            check(source["inputs"][name].upper() == panel.hashes[name], "Archive belongs to another panel")
    recipe = dict(floor=7200, margin=500, threads=2, quorum=1, families=["bge"])
    check(all(source["settings"][k] == v for k, v in recipe.items()), "BGE recipe mismatch")
    seen, archived = set(), {}
    for batch in source["runs"]:
        for row in batch["rows"]:
            idx = row["index"]
            check(type(idx) is int and 0 <= idx < len(panel.turns) and idx not in seen, "Duplicate archive index")
            seen.add(idx)
            turn, projected = panel.turns[idx], panel.routes[idx]
            check(turn[1] == batch["lang"] and row["grammar"] == projected["grammar"], "Archive host mismatch")
            review = row["review"]
            scope = row["scope"]
            size = len(panel.worlds[turn[0]]["items"])
            check(type(scope) is list and all(type(i) is int and 0 <= i < size for i in scope) and
                  len(set(scope)) == len(scope), "Archive scope")
            allowed = row["grammar"]["route"] == "clarify" and \
                row["grammar"]["reason"] in ("ambiguous", "no_target") and len(scope) >= 2
            check(allowed == (review is not None) and (scope if allowed else []) == projected["scope"],
                  "Archive eligibility mismatch")
            if review is None:
                continue
            scores = review["scores"]
            check(type(scores) is list and len(scores) == len(scope) and all(
                type(s) is int and -10000 <= s <= 10000 for s in scores), "Archive vector")
            order = sorted(range(len(scores)), key=lambda i: -scores[i])
            first, second = order[:2]
            decisive = scores[first] >= 7200 and scores[first] - scores[second] >= 500
            check(review["order"] == [scope[i] for i in order] and
                  review["gate"] == ("consensus" if decisive else "uncertain"), "BGE gate mismatch")
            offer = panel.scopes[idx]
            expected = dict(route="preview", target=offer[first], reason="consensus") if decisive else None
            check(review["bge"] == expected, "BGE binding mismatch")
            received = review["reviewed"]
            check(received["route"] in ("preview", "clarify") and
                  (received["target"] in offer if received["route"] == "preview" else received["target"] is None),
                  "Archive review left scope")
            reviewed = offer.index(received["target"]) if received["route"] == "preview" else -1
            archived[idx] = (first if decisive else -1, reviewed)
    check(len(seen) == len(panel.turns), "Archive coverage")
    return archived
