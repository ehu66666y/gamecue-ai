"""Compile additional negative tests and cheaper Godot reader internals.

The input is the original, pinned kit. Only its fixed case-sensitive patterns
are analyzed. Player input, game assets and measured answers never enter this
compiler. A positive bit authorizes exactly the original RegEx call.
"""
from __future__ import annotations

from functools import lru_cache
import json
from pathlib import Path
import re

try:
    from re import _parser as tree
except ImportError:  # Optional on an interpreter without CPython's regex AST.
    tree = None


# Expensive branches profiled in the reader. No thresholds on input language,
# vocabulary, number of items or choice of dialogue mode.
MARKED = """
_directed_cue TurnSuspended EdgeNarrative ChatAttributed _voice_relay _pls_stop
ChatAfterthought ClauseExtraQualifier _review_cite TurnAbort _fra_cancel
_say_report PhraseQuoted ClauseForbidden _role_witness PhraseNegated ChatFactual
ChatDiscourse _fra_deferred _response_wait _incomplete_reported _scope_cancel
_voice_secondactor Reject _rebase_endstop TurnInquire _fra_ironic
_part_performance _intent_deferred ClauseLostTail
""".split()
SURFACE = """
_terminal_veto _terminal_delay _guard_revoke _part_performance EndTurn
_account_quotation ChatQuote ChatLast ChatDiscourse _deictic_hint
""".split()
QUOTED = r'"(?:[^"\\]|\\.)*"'
METHOD = re.compile(r"^(?:static )?func (\w+)\((.*?)\).*?(?=^(?:func|static|const|var|class) |\Z)", re.M | re.S)
SEARCH = re.compile(r'(?<![\w.])(_\w+)\.search\(([\w.]+)\)|_head\.has\("(\w+)",\s*([\w.]+)\)')


def _parse(pattern):
    # Only common syntax. In particular, no modifiers, backreferences, exotic
    # escapes, POSIX classes or alternate matching modes. Both end assertions
    # below are opaque zero-width nodes, irrespective of the final newline.
    if (tree is None or not pattern
            or any(ord(c) < 4 or ord(c) > 65535 for c in pattern)
            or re.search(r'\\(?!x(?:\{(?:e00[0-2]|3400|9fff)\}|[0-9A-Fa-f]{2})|[swWdAZzbt?.\-"*~])'
                         r'|\(\?(?![:=!]|<[=!])|\(\*|\[\[:', pattern)):
        return None
    source = re.sub(r"\\x\{(e00[0-2]|3400|9fff)\}", lambda m: chr(int(m[1], 16)), pattern)
    try:
        nodes = tree.parse(source.replace(r"\z", r"\Z"))
    except (re.error, OverflowError):
        return None
    return nodes if nodes.state.flags == re.UNICODE else None


# Prefer stems over grammatical fragments when a branch has several
# witnesses. Any choice is a necessary condition on the original RegEx.
# This list only changes work done on misses. It has no action vocabulary.
_COMMON = frozenset("""
the and you not for can any one all his her let but how get was thi hat
wit don ave ing are had she its him our has hey her ver
""".split())
_PARTICLES = frozenset("我的你了是他就和人个在有行吗它不还这那要着把给先说来对们一最等下")


@lru_cache(maxsize=8192)
def _fragment(word, surface):
    """Choose one necessary lookup. Ranking affects cost only, never acceptance."""
    options = []
    for width in range(1, min(len(word), 3 if surface else 5) + 1):
        for i in range(len(word) + 1 - width):
            part = word[i:i + width]
            table = max(0, width - 3)
            if table:
                # The existing rolling window maps a-z to 1..26 and all
                # other code points to zero. It can omit the all-zero key.
                key = 0
                for c in part:
                    key = (key << 5) | (ord(c) - 96 if "a" <= c <= "z" else 0)
                if not key:
                    continue
            else:
                key = int.from_bytes(part.encode("utf-16-be"), "big")
            cost = (0, 2000, 500, 90, 25, 7)[width]
            if not table and any(ord(c) > 127 and c not in "\ue000\ue001\ue002" for c in part):
                cost = 12 if width == 1 else 2
            elif not table and (part in ("..", "''", "' ", " '", '"') or
                                any(c not in "abcdefghijklmnopqrstuvwxyz \ue000\ue001\ue002,.?!'" for c in part)):
                cost = 5
            elif not part.strip(" \ue000\ue001\ue002,.?!'"):
                cost = 1200
            if width == 1 and part in _PARTICLES:
                cost = 180
            elif width == 3 and (part[0] == " " or part[-1] == " "):
                cost *= 4
            elif width == 3 and part in _COMMON:
                cost *= 5
            options.append((cost, table, key))
    return min(options)


def _union(groups):
    return set.union(*groups) if all(groups) and sum(map(len, groups)) <= 4096 else None


def _proof(pattern, surface):
    """A disjunction of substrings that covers every successful match.

    At a branch *every* arm needs a proof. In a sequence any mandatory
    subexpression suffices. Only join adjacent finite languages, breaking
    the run at unbounded, unsupported or overly large components.
    """
    def cost(group):
        return sum(w[0] for w in group)

    def atom(op, arg):
        if op is tree.LITERAL:
            return None, {chr(arg)}
        if op is tree.IN:
            chars = set()
            for kind, value in arg:
                if kind is tree.LITERAL:
                    chars.add(chr(value))
                elif kind is tree.RANGE and value[1] - value[0] < 12:
                    chars.update(chr(n) for n in range(value[0], value[1] + 1))
                else:
                    return None, None
            return None, chars
        if op is tree.BRANCH:
            return tuple(_union(col) for col in zip(*(sequence(arm) for arm in arg[1])))
        if op is tree.SUBPATTERN and not arg[1] and not arg[2]:
            return sequence(arg[3])
        if op in (tree.MIN_REPEAT, tree.MAX_REPEAT):
            low, high, body = arg
            proof, full = sequence(body)
            if full and high == 1:
                return (proof, full) if low else (None, full | {""})
            if full and low >= 2 and len(full) <= 8 and "" not in full:
                twice = {_fragment(a + b, surface) for a in full for b in full}
                if not proof or cost(twice) < cost(proof):
                    proof = twice
            return proof if low else None, None
        return None, None

    def sequence(nodes):
        options, run, complete = [], None, True
        for op, arg in nodes:
            if op in (tree.AT, tree.ASSERT, tree.ASSERT_NOT):
                continue
            proof, full = atom(op, arg)
            if proof:
                options.append(proof)
            if run and full and len(run) * len(full) <= 192:
                run = {x + y for x in run for y in full}
            else:
                complete = complete and run is None and bool(full)
                run = full
            if run and "" not in run:
                options.append({_fragment(w, surface) for w in run})
        return min(options, key=cost, default=None), (run or {""}) if complete else None

    nodes = _parse(pattern)
    return sequence(nodes)[0] if nodes else None


def _table(source, name):
    start = source.index(f"const {name} := {{\n")
    old = source[start:source.index("\n}", start) + 2]
    values = {}
    for line in old.splitlines()[1:-1]:
        key, value = line.split(":")
        values[int(key)] = json.loads(value.strip().rstrip(","))
    return old, values


def _filters(files, gd, replace):
    key = gd + "speech_reader.gd"
    source = files[key].decode()
    signals = files[gd + "speech_signals.gd"].decode()
    patterns = {name: json.loads(value) for name, value in re.findall(
        r"^static var (_\w+) := RegEx.create_from_string\(("+QUOTED+r")\)$", source, re.M)}
    patterns.update({name: json.loads(value) for name, value in re.findall(
        r'^\s+"(\w+)": ('+QUOTED+r'),', signals, re.M)})
    masks = {}
    names = ("MASK_WORDS", "LETTERS4", "LETTERS5", "SURFACE_TESTS")
    tables = [_table(source, name) for name in names]
    # Append one lane to the marked scan. The surface scan already has spare
    # bits. Neither pass needs another traversal or an additional hash lookup.
    if (any(v >> 56 >= 20 for _, table in tables[:3] for row in table.values() for v in row)
            or any(row[2] >> 30 for row in tables[-1][1].values())
            or len(MARKED) > 56 or len(SURFACE) > 32):
        raise ValueError("Godot reader discriminator layout changed")
    for surface, selected in ((False, MARKED), (True, SURFACE)):
        for i, name in enumerate(selected):
            proof = _proof(patterns.get(name), surface)
            if not proof:
                continue
            mask = 1 << (i + (30 if surface else 0))
            masks[surface, name] = mask
            for _, table, fragment in proof:
                if surface:
                    tables[-1][1].setdefault(fragment, [0, 0, 0])[2] |= mask
                else:
                    row = tables[table][1].setdefault(fragment, [])
                    if not row or row[-1] >> 56 != 20:
                        row.append(20 << 56)
                    row[-1] |= mask
    if not masks:
        return
    for name, (old, table) in zip(names, tables):
        entries = "".join(f"\t{k}: {json.dumps(v)},\n" for k, v in sorted(table.items()))
        replace(files, key, old, "const "+name+" := {\n"+entries+"}")
    initial = re.search(r"^\tvar result := \[42074216, .*\]$", source, re.M)[0]
    replace(files, key, initial, initial[:-1] + ", 0]")
    replace(files, key, "\tvar decision_bits: int = result.pop_back()", """	var required: int = result.pop_back()
	if turn != null:
		turn._required = required
	var decision_bits: int = result.pop_back()""")
    replace(files, key, "\t\t\tu._masked_proof = u._decision_bits", """			u._masked_proof = u._decision_bits
		else:
			u._required = -1""")
    replace(files, key, "\t\t\tturn._raw_proof = scan._raw_proof", """			turn._raw_proof = scan._raw_proof
			turn._raw_subject = scan.text""")

    def method(m):
        fn, args, body = m[1], m[2], m[0]
        bindings = {}
        if "u: Dictionary" in args:
            bindings["u.line"] = "u", False
            if "text: String" in args:
                bindings["text"] = "u", True
            for var in re.findall(r"^\tvar (line|s): String = u\.line$", body, re.M):
                if not re.search(r"^\t+(?:"+var+r"|u|u\.line)\s*[+:]?=[^=]", body, re.M):
                    bindings[var] = "u", False
        if fn == "_answer":
            bindings["complete"] = "scan", True
            bindings["evidence.line"] = "evidence", False
        elif fn == "_read_line":
            bindings["folded"] = "scan", True
        elif fn == "_hear_result":
            bindings["scan.text"] = "scan", True

        def guard(hit):
            subject = hit[2] or hit[4]
            if subject not in bindings:
                return hit[0]
            holder, surface = bindings[subject]
            mask = masks.get((surface, hit[1] or hit[3]))
            if not mask:
                return hit[0]
            slot = "_raw_proof" if surface else "_required"
            condition = f'(int({holder}.get("{slot}",-1)) & {mask}) != 0'
            if surface and holder == "u":
                condition = f'({condition} or u.get("_raw_subject") != text)'
            if hit[1]:
                return f"({hit[0]} if {condition} else null)"
            return f"({condition} and {hit[0]})"

        return SEARCH.sub(guard, body)

    files[key] = METHOD.sub(method, files[key].decode()).encode()


def scope_filters(files, gd, replace):
    """Use free lanes in the same scan for the later, masked-clause passes.

    Operate on the final patterns. A test on a substring, a raw utterance,
    or an edited slot must never borrow a proof for the original line.
    """
    if tree is None:
        return
    key = gd + "speech_reader.gd"
    source = files[key].decode()
    names = ("MASK_WORDS", "LETTERS4", "LETTERS5")
    if "turn._required = required" not in source:
        return
    tables = [_table(source, name) for name in names]
    initial = len(MARKED)
    selected = """
        narrated retract future reported confusable uncertain title
        interrupted resume corrected supplement part exception declined_edit
        refusal joint_denial retained_op exclude
    """.split()
    if initial + len(selected) > 56 or any(
            n >> 56 == 20 and (n & ((1 << 56)-1)) >> initial
            for _, table in tables for row in table.values() for n in row):
        raise ValueError("Overlapping marked clause filters")
    masks = {}
    for bit, name in enumerate(selected, initial):
        tag = "_cl_" + name
        match = re.search(r"^static var " + tag + r" := RegEx.create_from_string\(("+QUOTED+r")\)$", source, re.M)
        proof = _proof(json.loads(match[1]), False) if match else None
        if not proof:
            continue
        masks[tag] = 1 << bit
        for _, table, code in proof:
            row = tables[table][1].setdefault(code, [])
            if not row or row[-1] >> 56 != 20:
                row.append(20 << 56)
            row[-1] |= 1 << bit
    if not masks:
        return
    for name, (old, table) in zip(names, tables):
        entries = "".join(f"\t{k}: {json.dumps(row)},\n" for k, row in sorted(table.items()))
        replace(files, key, old, "const "+name+" := {\n"+entries+"}")

    def scope(match):
        body = match[0]
        if match[1] not in ("_operand_guard", "_read_scope"):
            return body
        binding = "\tvar line: String = u.line"
        if body.count(binding) != 1 or re.search(r"^\s*(?:line|u|u\.line)\s*[+:]?=[^=]", body, re.M):
            raise ValueError("Recheck clause subject " + match[1])
        body = body.replace(binding, binding + '\n\tvar hints: int = u.get("_required", -1)')

        def guarded(hit):
            mask = masks.get(hit[1])
            return f"({hit[0]} if (hints & {mask}) != 0 else null)" if mask else hit[0]
        return re.sub(r"(_cl_\w+)\.search\(line\)", guarded, body)

    files[key] = METHOD.sub(scope, files[key].decode()).encode()


# The top 11 non-sign bits in the *dialogue* column are spare. Reuse the
# surface traversal. Do not add another pass over raw or entity-masked text.
ANSWER = """
_cl_stance_hint _cl_roles_hint _cl_allocation_hint _cl_background_hint
_cl_reject_cue _cl_reconsider _v1_pivot _form_report_cue _cl_carry_hint
_cl_resume_hint _cl_mode_hint
""".split()


def answer_filters(files, gd, replace):
    if tree is None:
        return
    key = gd + "speech_reader.gd"
    source = files[key].decode()
    method = next(m[0] for m in METHOD.finditer(source) if m[1] == "_answer")
    scan = next(m[0] for m in METHOD.finditer(source) if m[1] == "_surface_tests")
    raw = 'var folded: String = scan.text if scan.has("text") else Language._normalize(text)'
    if (method.count(raw) != 1 or re.search(r"\bfolded\s*[-+*/]?=(?!=)", method)
            or re.search(r"\bline\s*[-+*/]?=(?!=)", scan)):
        raise ValueError("Recheck final answer subject")
    old, table = _table(source, "SURFACE_TESTS")
    shift = 52
    initial = int(re.search(r"\bvar dialogue := (\d+)\n", scan)[1])
    if len(ANSWER) + shift > 63 or initial >> shift or any(row[1] >> shift for row in table.values()):
        raise ValueError("Recheck dialogue column width")
    patterns = {name: json.loads(value) for name, value in re.findall(
        r"^static var (_\w+) := RegEx.create_from_string\(("+QUOTED+r")\)$", source, re.M)}
    body = method
    for i, name in enumerate(ANSWER):
        expr = name + ".search(folded)"
        if expr not in body:
            continue
        proof = _proof(patterns[name], True)
        if not proof:
            continue
        for _, column, fragment in proof:
            if column:
                raise ValueError("Expected a surface proof")
            table.setdefault(fragment, [0, 0, 0])[1] |= 1 << (shift + i)
        body = body.replace(expr, f"({expr} if (answer_bits & {1 << i}) != 0 else null)")
    if body == method:
        return
    entries = "".join(f"\t{k}: {json.dumps(row)},\n" for k, row in sorted(table.items()))
    replace(files, key, old, "const SURFACE_TESTS := {\n"+entries+"}")
    # For subclasses, incomplete scans (including non-BMP input) or a different
    # string, all bits stay set and the authoritative predicates still run.
    updated = scan.replace("scan.surface_mask = -1", 'scan.erase("_answer_line")\n\tscan.surface_mask = -1')
    updated = updated.replace("scan._dialogue = dialogue\n",
                              f"scan._dialogue = dialogue & {(1 << shift) - 1}\n")
    updated = updated.replace("scan._raw_proof = surface",
                              "scan._raw_proof = surface\n\t\tscan._answer_line = line"
                              f"\n\t\tscan._answer_bits = dialogue >> {shift}")
    if "_answer_bits" not in updated or "dialogue &" not in updated or "scan.erase" not in updated:
        raise ValueError("Recheck final answer scan")
    replace(files, key, scan, updated)
    guard = '\n\tvar answer_bits: int = scan._answer_bits if scan.get("_answer_line") == folded else -1'
    replace(files, key, method, body.replace(raw, raw + guard))


def _ledger(files, gd, replace):
    ai = gd.removesuffix("gamecue_reader/") + "gamecue_ai/"
    path = ai + "interaction.gd"
    signature = "func observe(actor: String, tick: int, visible: Array, sounds: Array = [], ttl := 300) -> Dictionary:"
    replace(files, path, signature, signature + """
	return _observe(actor, tick, visible, sounds, ttl, true)


# Identical validation, storage and expiry for both projections. No aliases
# of the ledger's private mutable arrays escape through either return value.
func _observe(actor: String, tick: int, visible: Array, sounds: Array, ttl: int, snapshot: bool) -> Dictionary:""")
    replace(files, path, "\treturn frame.duplicate(true)",
            '\treturn frame.duplicate(true) if snapshot else {"token": frame.token, "epoch": frame.epoch}')
    call = "_ledger.observe(view.actor, tick, [view.items[choice.target]], [], _ttl)"
    replace(files, ai+"live_commands.gd", call,
            "_ledger._observe(view.actor, tick, [view.items[choice.target]], [], _ttl, false) "
            "if is_same(_ledger.get_script(), Ledger) else " + call)


def _weights(files, gd, replace):
    path = gd + "speech_head.gd"
    def snippet(name):
        return Path(__file__).with_name(name+".gd.inc").read_text("utf8").rstrip()
    replace(files, path, "var _packed := PackedInt64Array()",
            "var _packed := PackedInt64Array()\nvar _first := {}\nvar _second := {}")
    replace(files, path, "\t_packed = packed\n\treturn true",
            "\t_packed = packed\n" + snippet("prepare") + "\n\treturn true")
    marker = '\tif same and scratch.has("_base") and scratch._base.size() == output.size():'
    replace(files, path, marker, snippet("score") + "\n" + marker)


def install(files, CS, GD, replace):
    """Update only Godot sources. The outer builder owns both manifests."""
    _filters(files, GD, replace)
    _ledger(files, GD, replace)
    _weights(files, GD, replace)
    path = GD + "speech_reader.gd"
    # Immutable membership tests. Reuse literals without sharing mutable state.
    constants = {}
    def lift(match):
        value = tuple(json.loads(match[1]))
        symbol = constants.setdefault(value, "FIXED_WORDS_"+str(len(constants)))
        return "in " + symbol
    source = re.sub(r'\bin\s+(\[(?:"\w+"\s*,?\s*)+\])', lift, files[path].decode())
    files[path] = (source + "\n" + "".join(f"const {name} := {json.dumps(values)}\n"
                   for values, name in constants.items())).encode()
