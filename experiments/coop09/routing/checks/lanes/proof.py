"""Check every emitted lane against the fixed command regex grammar. CPython 3.11+."""
from collections import Counter
import json
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import lanes


def check(ok, why):
    if not ok:
        raise ValueError(why)


def choices(text):
    # Skip escapes and whole classes independently of the generator's splitter.
    start = depth = 0
    for m in re.finditer(r"\\.|\[(?:\\.|[^\\\]])*\]|[()|]", text):
        token = m[0]
        if token == "|" and depth == 0:
            yield text[start:m.start()]
            start = m.end()
        depth += int(token == "(") - int(token == ")")
        check(depth >= 0, "unbalanced expression")
    check(depth == 0, "unbalanced expression")
    yield text[start:]


def emitted(text, cs):
    # Read the actual source strings, defaults and packed buckets used by each port.
    marker = "new Regex(" if cs else "RegEx.create_from_string("
    end = "static readonly byte[] Defaults" if cs else "const DEFAULTS :="
    segment, index = text.split(end, 1)
    rows = [json.JSONDecoder().raw_decode(line.split(marker, 1)[1])[0]
            for line in segment.split("BEGIN command_grammar.py", 1)[1].splitlines() if marker in line]
    if cs:
        initial, raw = index.split("static readonly long[] Index =", 1)
        defaults = list(map(int, re.findall(r"\d+", initial)))
        values = list(map(int, re.findall(r"\d+", raw.split("};", 1)[0])))
        buckets = []
        cursor = 0
        while cursor < len(values):
            gram, n = values[cursor:cursor + 2]
            buckets.append((gram, values[cursor + 2:cursor + 2 + n]))
            cursor += 2 + n
        check(cursor == len(values), "truncated C# buckets")
    else:
        defaults = json.loads(index.splitlines()[0])
        raw = index.split("const GRAMS := {", 1)[1].split("}", 1)[0]
        buckets = [(int(k), json.loads(v)) for k, v in re.findall(r"(\d+): (\[[^]]+\])", raw)]
    return rows, defaults, buckets


def transition_checker(terms):
    # State is the longest suffix that could still begin a trigger. A path which
    # already consumed a trigger vanishes. Reaching the end is a proof failure.
    prefixes = {s[:i] for s in terms for i in range(len(s))}

    def consume(states, values):
        out = set()
        for state in states:
            for value in values:
                word = state + chr(value)
                if word in terms or word[-2:] in terms or word[-1:] in terms:
                    continue
                while word not in prefixes:
                    word = word[1:]
                out.add(word)
        return out

    def walk(tokens, states):
        for op, arg in tokens:
            if not states:
                break
            kind = str(op)
            if kind == "LITERAL":
                states = consume(states, (arg,))
            elif kind == "IN" and all(str(code) == "LITERAL" for code, _ in arg):
                states = consume(states, tuple(value for _, value in arg))
            elif kind in ("ANY", "IN", "NOT_LITERAL", "CATEGORY"):
                # Unknown characters may finish in any prefix state. This is a
                # superset even for different engine character and Unicode rules.
                states = prefixes
            elif kind in ("AT", "ASSERT", "ASSERT_NOT"):
                continue  # Discard zero-width conditions, only enlarging the language.
            elif kind == "BRANCH":
                states = set().union(*(walk(branch, states) for branch in arg[1]))
            elif kind in ("MIN_REPEAT", "MAX_REPEAT"):
                minimum, maximum, sub = arg
                for _ in range(minimum):
                    states = walk(sub, states)
                frontier = states
                for _ in range(maximum - minimum):
                    frontier = walk(sub, frontier) - states
                    if not frontier:
                        break
                    states = states | frontier
            else:
                raise ValueError(f"Unsupported expression token {kind}")
        return states

    def proven(pattern):
        parsed = re._parser.parse(pattern)
        check(parsed.state.flags == re.UNICODE and parsed.state.groups == 1, "Unsupported flags or captures")
        return not walk(parsed, {""})

    return proven


def certify(groups, defaults, buckets, packed):
    masks = [[set() for _ in group] for group in groups]
    check(len(groups) == len(defaults), "Default count")
    for gram, entries in buckets:
        units = [(gram >> shift) & 65535 for shift in (32, 16, 0)]
        text = "".join(chr(c) for c in units).lstrip("\x00")
        check(0 < gram < 1 << 48 and "\x00" not in text, "Invalid gram")
        for entry in entries:
            i, bits = divmod(entry, 256) if packed else (entry, 1)
            check(0 <= i < len(groups) and 0 < bits < 1 << len(groups[i]), "Out-of-range bit")
            for j, terms in enumerate(masks[i]):
                if bits & (1 << j):
                    terms.add(text)
    total = 0
    for i, group in enumerate(groups):
        check(1 <= len(group) <= 7 and 0 <= defaults[i] < 1 << len(group), "Sentinel collision")
        for j, regex in enumerate(group):
            if defaults[i] & (1 << j):
                continue
            terms = masks[i][j]
            check(terms and transition_checker(terms)(regex), f"No certificate for group {i}, lane {j}")
            total += 1
    return total


def audit():
    original = [lanes.expand(text) for text in lanes.PATTERNS.values()]
    groups, (defaults, buckets) = lanes.table()
    check(len(original) == len(groups) == 144, "Review changed command grammar")
    check([list(lanes.PATTERNS)[i] for i in (0, 106)] == ["halt", "counted"], "Direct indices moved")
    check(all(groups[i] == [original[i]] for i in (0, 106)), "Direct extraction changed")
    for key, text, group in zip(lanes.PATTERNS, original, groups):
        check(Counter(choices(text)) == Counter(c for lane in group for c in choices(lane)), f"Lost branch: {key}")
    before, after = {}, {}
    for cs, path in ((True, lanes.CS), (False, lanes.GD)):
        before[cs] = path.read_text(encoding="utf-8")
        after[cs] = lanes.render(cs)
        check(emitted(after[cs], cs) == ([p for g in groups for p in g], defaults, buckets), f"Packing {path.name}")
    legacy = emitted(before[True], True)
    check(legacy == emitted(before[False], False) and legacy[0] == original, "Current SDK pattern/index mismatch")
    count = certify(groups, defaults, buckets, True)
    old = certify([[p] for p in original], legacy[1], legacy[2], False)
    check(not transition_checker({"xyz"})("abc|xyz"), "False proof: omitted branch")
    check(not transition_checker({"ab"})("ab?"), "False proof: optional letter")
    print(f"LANES_PROOF_OK patterns={len(groups)} first129_lanes={sum(map(len, groups[:129]))} "
          f"lanes={sum(map(len, groups))} alternatives={sum(len(list(choices(p))) for p in original)} "
          f"guarded={count} legacy_guarded={old} grams={len(buckets)}")
    return before, after, groups


if __name__ == "__main__":
    audit()
