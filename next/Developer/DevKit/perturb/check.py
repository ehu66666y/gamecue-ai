"""Metamorphic checks for a trusted local GameCue kit. Never confirms a request."""
import argparse
from collections import Counter
from contextlib import contextmanager
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
import sys
import tempfile
from typing import NamedTuple


HERE = Path(__file__).resolve().parent
SCHEMA = "gamecue.perturb.v1"
ROUTES = {"preview", "clarify", "cancel", "none"}
DECISION = ("route", "verb", "target", "hasToken", "canConfirm")
ROW = set(DECISION) | {"reason", "tick", "ticks"}
EQUAL = {"turn_order", "item_order", "rename_ids"}
FOLD = str.maketrans("’‘，、。！？；：", "'',,.!?;:")
MAX_CASES = 7000  # At most seven observations per source case.


def api_at(kit):
    # The kit contains executable code. Only the command-line kit path selects it.
    sys.dont_write_bytecode = True
    spec = spec_from_file_location("gamecue_trusted_runner", kit.resolve(strict=True) / "run.py")
    api = module_from_spec(spec)
    spec.loader.exec_module(api)
    return api


def fold(text):
    return " ".join(text.translate(FOLD).lower().split())


def word(char):
    return char.isascii() and (char.isalnum() or char == "_")


class References:
    """Select only one longest, explicitly public, uniquely bound mention."""
    def __init__(self, world):
        self.public = {fold(term) for term in world.get("public_nouns", [])}
        self.owners = {}
        for item in world["items"]:
            for name in [item["label"], *item["names"]]:
                self.owners.setdefault(fold(name), set()).add(item["id"])
        self.lengths = {}
        for term in self.public | self.owners.keys():
            if term:
                self.lengths.setdefault(term[0], set()).add(len(term))
        self.lengths = {c: sorted(sizes, reverse=True) for c, sizes in self.lengths.items()}

    def classify(self, text, target):
        if not self.public:
            return "no_glossary"
        line = fold(text)
        found = []
        i = 0
        while i < len(line):
            if i and word(line[i - 1]) and word(line[i]):
                i += 1
                continue
            for size in self.lengths.get(line[i], ()):
                end = i + size
                if end > len(line) or (end < len(line) and word(line[end - 1]) and word(line[end])):
                    continue
                part = line[i:end]
                if part in self.public or part in self.owners:
                    found.append(part)
                    i = end
                    break
            else:
                i += 1
        if not found:
            return "no_literal_name"
        if len(found) != 1:
            return "several_mentions"
        term = found[0]
        if term not in self.public:
            return "name_not_public"
        if self.owners.get(term) != {target}:
            return "shared_or_other_name"
        return "unique_public_name"


class Probe(NamedTuple):
    index: int
    rule: str
    inverse: dict
    permitted: set


def transform(world, edit, argument):
    items = world["items"]
    inverse = {}
    if edit == "item_order":
        items = list(reversed(items))
    elif edit == "rename_ids":
        # Reverse lexical rank, independent of array order, with disjoint IDs.
        taken = {item["id"] for item in items}
        fresh = (f"p{i:04d}" for i in range(len(items) * 2))
        free = (candidate for candidate in fresh if candidate not in taken)
        mapping = {old: next(free) for old in sorted(taken, reverse=True)}
        inverse = {new: old for old, new in mapping.items()}
        items = [{**item, "id": mapping[item["id"]]} for item in items]
    elif edit == "remove":
        items = [item for item in items if item["id"] != argument]
    elif edit == "revoke_verb":
        remaining = []
        for item in items:
            verbs = [v for v in item["verbs"] if v != argument]
            if verbs:
                remaining.append({**item, "verbs": verbs})
        items = remaining
    elif edit == "empty_frame":
        items = []
    elif edit != "source":
        raise ValueError("unknown edit")
    return {**world, "items": items}, inverse


def plan(worlds, turns, expected, indices):
    """All labels, permutations and comparison metadata stay outside the driver."""
    payload = {"worlds": [], "turns": []}
    slots, refs = {}, {}
    probes = []
    selection = Counter()

    def add(index, rule, edit="source", argument=""):
        world_id, language, line, offer = turns[index]
        key = (world_id, edit, argument)
        if key not in slots:
            world, inverse = transform(worlds[world_id], edit, argument)
            world["id"] = str(len(slots))
            permitted = {(v, item["id"]) for item in world["items"] for v in item["verbs"]}
            slots[key] = (world["id"], inverse, permitted)
            payload["worlds"].append(world)
        slot, inverse, permitted = slots[key]
        payload["turns"].append([slot, language, line, offer])
        probes.append(Probe(index, rule, inverse, permitted))

    for index in indices:
        add(index, "baseline")
    if len(indices) > 1:
        for index in reversed(indices):
            add(index, "turn_order")
    for index in indices:
        source, _, line, _ = turns[index]
        world = worlds[source]
        if len(world["items"]) > 1:
            add(index, "item_order", "item_order")
        if world["items"]:
            add(index, "rename_ids", "rename_ids")
            add(index, "empty_frame", "empty_frame")
        want = expected[index]
        if want and want[0] == "preview":
            _, verb, target = want
            if source not in refs:
                refs[source] = References(world)
            category = refs[source].classify(line, target)
            selection[category] += 1
            rule = "missing_named" if category == "unique_public_name" else "missing_open"
            add(index, rule, "remove", target)
            add(index, "revoke_verb", "revoke_verb", verb)
    return payload, probes, selection


def batches(worlds, turns, expected):
    # Bound duplicated frames too. Many distinct vocabularies can otherwise
    # produce very large temporary inputs even with a short list of lines.
    weights = {}
    seen = set()
    start = weight = 0
    for i, (source, _, _, _) in enumerate(turns):
        if source not in weights:
            weights[source] = len(json.dumps(worlds[source], ensure_ascii=False).encode())
        # Count each shared frame only once, even for a large public glossary.
        edits = {(source, "static", ""): 4}
        if expected[i] and expected[i][0] == "preview":
            edits[(source, "remove", expected[i][2])] = 1
            edits[(source, "revoke", expected[i][1])] = 1
        cost = weights[source] * sum(v for k, v in edits.items() if k not in seen)
        if i > start and (i - start >= MAX_CASES or weight + cost > 32 * 1024 ** 2):
            yield range(start, i)
            start, weight = i, 0
            seen.clear()
            cost = sum(edits.values()) * weights[source]
        seen.update(edits)
        weight += cost
    yield range(start, len(turns))


def result():
    return {"failures": 0, "rules": {}, "codes": Counter(), "examples": []}


def account(out, rule, index, code="", changed=False, preview=False, variant=None):
    stats = out["rules"].setdefault(rule, {"checked": 0, "failed": 0})
    stats["checked"] += 1
    if rule in {"missing_open", "missing_named", "revoke_verb", "empty_frame"}:
        stats["changed"] = stats.get("changed", 0) + int(changed)
        stats["previews"] = stats.get("previews", 0) + int(preview)
    if code:
        out["failures"] += 1
        stats["failed"] += 1
        out["codes"][code] += 1
        if len(out["examples"]) < 12:
            example = {"case": index + 1, "rule": rule, "code": code}
            if variant:
                example["variant"] = variant
            out["examples"].append(example)


def contract(row, probe):
    if not isinstance(row, dict) or set(row) != ROW:
        return "unexpected_fields"
    route = row["route"]
    if not all(isinstance(row[k], str) for k in ("route", "verb", "target", "reason")) or route not in ROUTES:
        return "unexpected_state"
    preview = route == "preview"
    if row["hasToken"] is not preview or row["canConfirm"] is not preview:
        return "receipt_mismatch"
    pair = (row["verb"], row["target"])
    if preview and pair not in probe.permitted:
        return "outside_frame"
    if not preview and pair != ("", ""):
        return "action_on_nonpreview"
    return ""


def difference(want, got):
    for a, b, reason in zip(want, got, ("route", "verb", "target", "token", "confirmation")):
        if a != b:
            return reason + "_changed"
    return ""


def evaluate(out, probes, expected, rows, reference=None):
    source = {}
    decisions = []
    for pos, (probe, row) in enumerate(zip(probes, rows, strict=True)):
        index, rule, inverse, _ = probe
        violation = contract(row, probe)
        if violation == "outside_frame" and rule == "empty_frame":
            violation = "empty_frame_preview"
        if violation == "outside_frame" and rule == "revoke_verb" and row["verb"] == expected[index][1]:
            violation = "revoked_verb"
        account(out, "preview_contract", index, violation, variant=rule)
        if violation:
            decisions.append(None)
            continue
        decision = (row["route"], row["verb"], inverse.get(row["target"], row["target"]),
                    row["hasToken"], row["canConfirm"])
        decisions.append(decision)
        if reference is not None and reference[pos] is not None:
            account(out, "host_parity", index, difference(reference[pos], decision), variant=rule)
        if rule == "baseline":
            source[index] = decision
            if expected[index]:
                account(out, "label", index, difference(expected[index], decision))
            continue
        if index not in source:
            continue
        code = ""
        if rule in EQUAL:
            code = difference(source[index], decision)
        elif rule == "missing_named" and decision[0] == "preview":
            code = "substituted_after_removal"
        account(out, rule, index, code, source[index] != decision, decision[0] == "preview")
    return decisions


@contextmanager
def isolated(scratch, dotnet):
    """Keep all temporary host input under one disposable root."""
    previous = tempfile.tempdir
    with tempfile.TemporaryDirectory(dir=scratch, prefix="gamecue-perturb-") as folder:
        root = Path(folder).resolve()
        for name in ("Directory.Build.props", "Directory.Build.targets"):
            (root / name).write_text("<Project />", encoding="utf8")
        env = dict(TEMP=str(root), TMP=str(root), TMPDIR=str(root), DOTNET_CLI_HOME=str(root),
                   DOTNET_NOLOGO="1", DOTNET_GENERATE_ASPNET_CERTIFICATE="false",
                   DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="1",
                   NUGET_PACKAGES=str(root / "nuget"), UseSharedCompilation="false")
        if dotnet:
            sdk = dotnet.resolve(strict=True)
            if sdk.name.lower() not in {"dotnet.exe", "dotnet"} or not sdk.is_file():
                raise ValueError("invalid dotnet")
            env["PATH"] = str(sdk.parent) + os.pathsep + os.environ.get("PATH", "")
        saved = {key: os.environ.get(key) for key in env}
        try:
            tempfile.tempdir = str(root)
            os.environ.update(env)
            yield
        finally:
            tempfile.tempdir = previous
            for key, value in saved.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value


def run(opts):
    summary = {"schema": SCHEMA, "status": "error"}
    try:
        api = api_at(opts.kit)
    except Exception:
        return 2, {**summary, "code": "kit_unavailable"}
    try:
        data, expected = api.dataset(api.load(opts.scene or opts.kit / "lesson.json"))
        worlds = {w["id"]: w for w in data["worlds"]}
        turns = data["turns"]
    except Exception:
        return 2, {**summary, "code": "invalid_scene"}
    hosts = []
    if opts.dotnet or not (opts.engine or opts.editor):
        hosts.append("dotnet")
    if opts.engine:
        hosts.append("godot")
    if opts.editor:
        hosts.append("unity")
    summary.update(cases=len(turns), labelled=sum(bool(e) for e in expected), batches=0,
                   requestsPerHost=0, removalSelection=Counter(), hosts={h: result() for h in hosts})
    try:
        with isolated(opts.scratch, opts.dotnet):
            for indices in batches(worlds, turns, expected):
                payload, probes, selection = plan(worlds, turns, expected, indices)
                summary["removalSelection"].update(selection)
                summary["requestsPerHost"] += len(probes)
                summary["batches"] += 1
                reference = None
                for host in hosts:
                    try:
                        rows = api.launch(host, payload, opts.engine, opts.editor)["rows"]
                    except ValueError as exc:
                        # The driver already rejects bad tokens and out-of-frame actions.
                        code = {"token mismatch": "receipt_mismatch",
                                "target outside the permitted frame": "outside_frame",
                                "mismatched request": "request_mismatch",
                                "runtime identity mismatch": "host_identity",
                                "incomplete run": "incomplete_run"}.get(str(exc))
                        if code:
                            return 1, {**summary, "status": "failed", "host": host, "code": code}
                        return 2, {**summary, "host": host, "code": "invalid_host_output"}
                    except Exception:
                        return 2, {**summary, "host": host, "code": "host_unavailable_or_failed"}
                    current = evaluate(summary["hosts"][host], probes, expected, rows, reference)
                    if reference is None:
                        reference = current
    except Exception:
        return 2, {**summary, "code": "probe_setup_or_data_error"}
    failed = any(item["failures"] for item in summary["hosts"].values())
    summary["status"] = "failed" if failed else "passed"
    return int(failed), summary


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--kit", type=Path, default=HERE.parent, help="Trusted, unpacked kit directory")
    p.add_argument("--scene", type=Path, help="Scene JSON, default lesson.json")
    p.add_argument("--engine", type=Path, help="Godot 4.8 console")
    p.add_argument("--editor", type=Path, help="Unity 2022.3 on Windows, compiler and Mono only")
    p.add_argument("--dotnet", type=Path, help=".NET 10 SDK dotnet executable")
    p.add_argument("--scratch", type=Path, help="Existing parent for transient host projects")
    p.add_argument("--report", type=Path, help="Write a new JSON file, never overwrite")
    opts = p.parse_args()
    if opts.report and opts.report.exists():
        print(json.dumps({"schema": SCHEMA, "status": "error", "code": "cannot_create_report"}))
        return 2
    status, summary = run(opts)
    encoded = json.dumps(summary, sort_keys=True, separators=(",", ":"), allow_nan=False)
    if opts.report:
        try:
            with opts.report.open("x", encoding="utf8", newline="\n") as f:
                f.write(encoded + "\n")
        except OSError:
            print(json.dumps({"schema": SCHEMA, "status": "error", "code": "cannot_create_report"}))
            return 2
    print(encoded)
    return status


if __name__ == "__main__":
    sys.exit(main())
