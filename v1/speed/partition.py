"""Partition unanchored boundary searches without changing their meaning.

The split is only at a complete alternation inside an unquantified, plain
non-capturing group. PCRE will still decide the match. Interleaving rewrites,
flags, captures and assertions around a candidate group are not supported.
"""
import json


def split(pattern, compiler, *, inner=False):
    data = compiler._parse(pattern)
    if data is None or data.state.groups != 1:
        return [pattern]
    start = None
    bars = []
    depth, bracket, escape = 0, False, False
    choices = []
    for i, c in enumerate(pattern):
        if escape:
            escape = False
            continue
        if c == "\\":
            escape = True
        elif bracket:
            bracket = c != "]"
        elif c == "[":
            bracket = True
        elif c == "(":
            if depth == 0 and pattern.startswith("(?:", i):
                start, bars = i, []
            depth += 1
        elif c == "|" and depth == 1:
            bars.append(i)
        elif c == ")":
            depth -= 1
            if depth == 0 and start is not None:
                if bars and (i+1 == len(pattern) or pattern[i+1] not in "?*+{"):
                    least = 160 if inner else 0
                    if i - start >= least:
                        choices.append((i-start, start, bars, i))
                start = None
    if not choices or bracket or depth or escape:
        return [pattern]
    _, start, bars, stop = max(choices)
    arms = [pattern[a+1:b] for a, b in zip([start+2]+bars, bars+[stop])]
    if not all(arms) or "|".join(arms) != pattern[start+3:stop]:
        return [pattern]
    # Processing only the longest immediate group preserves priority. A
    # leading alternative can also consume characters, hence the wrapper.
    selected = []
    for arm in arms:
        selected.append(pattern[:start] + "(?:" + arm + ")" + pattern[stop+1:])
    return selected


def partition(pattern, limit, compiler):
    arms = split(pattern, compiler)
    if len(arms) <= 2 and len(arms) < limit:
        expanded = []
        for arm in arms:
            # Drop exactly the redundant wrapper of a top-level arm when
            # its original alternatives contain no top-level '|'.
            if arm.startswith("(?:") and arm.endswith(")"):
                inner = arm[3:-1]
                if compiler._parse(inner) is not None:
                    expanded.extend(split(inner, compiler, inner=True))
                    continue
            expanded.append(arm)
        arms = expanded
    if len(arms) <= 1:
        return [pattern]
    # Join adjacent arms only, retaining the first successful alternative
    # for an equal match position. Never substitute one arm's search index
    # for another's, even if they share necessary literals.
    while len(arms) > limit:
        pos = min(range(len(arms)-1), key=lambda i: len(arms[i])+len(arms[i+1]))
        arms[pos:pos+2] = ["(?:" + arms[pos] + "|" + arms[pos+1] + ")"]
    if any(not compiler._proof(arm, True) for arm in arms):
        return [pattern]
    return arms


def render(files, name, rules, replace, compiler, table, first):
    script = []
    shift = first
    for key, limit in (("interrupt", 4), ("partial", 3), ("deferred", 8), ("detached", 5), ("veto", 2)):
        original = rules[key]
        arms = partition(original, limit, compiler)
        if shift + len(arms) > 63:
            raise ValueError("No room for boundary masks")
        masks = []
        for arm in arms:
            proof = compiler._proof(arm, True)
            if not proof:
                break
            mask = 1 << shift
            for _, _, part in proof:
                table.setdefault(part, [0,0,0])[2] |= mask
            masks.append(mask)
            shift += 1
        if len(masks) != len(arms):
            continue
        search = f"_v1_{key}.search(folded)"
        shortcut = search
        if len(arms) > 1:
            var = f"_v1_{key}"
            check = f"_boundary_{key}"
            shortcut = check + "(folded, proof)"
            initialized = []
            for i, arm in enumerate(arms):
                value = json.dumps(arm, ensure_ascii=False)
                initialized.append(f"static var {var}_{i} := RegEx.create_from_string({value})")
            full = f"static var {var} := RegEx.create_from_string({json.dumps(original, ensure_ascii=False)})"
            replace(files, name, full, "\n".join(initialized))
            script.append(f"static func {check}(text: String, proof: int) -> RegExMatch:")
            need_start = key in ("veto", "interrupt")
            if need_start:
                script.append("\tvar best: RegExMatch")
            script.append("\tvar found: RegExMatch")
            for i, mask in enumerate(masks):
                script.append(f"\tif (proof & {mask}) != 0:")
                script.append(f"\t\tfound = {var}_{i}.search(text)")
                if need_start:
                    script.append("\t\tif found != null and (best == null or found.get_start() < best.get_start()):")
                    script.append("\t\t\tbest = found")
                else:
                    script.append("\t\tif found != null:")
                    script.append("\t\t\treturn found")
            script.extend(["\treturn best" if need_start else "\treturn null", "", ""])
        replace(files, name, search, f"({shortcut} if (proof & {sum(masks)}) != 0 else null)")
    if script:
        files[name] += ("\n\n" + "\n".join(script)).encode()
