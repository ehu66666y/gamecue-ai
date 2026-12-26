"""Negative-only candidate screens compiled from fixed regexes, never player data."""
from __future__ import annotations

from base64 import b64encode
from collections import defaultdict, deque
from functools import lru_cache
import re
import struct
try:
    from re import _parser as ast
except ImportError:
    ast = None


class Unsupported(Exception):
    pass


def _nodes(pattern):
    # Admit only the shared, case-sensitive syntax. Categories, assertions,
    # and captures never enable acceptance by the screen.
    if ast is None or any(ord(c) > 65535 for c in pattern) or re.search(
            r'\\(?!x[0-9A-Fa-f]{2}|u[0-9A-Fa-f]{4}|[swdWAZzbt?.\-"*~])'
            r'|\(\?(?![:=!]|<[=!])|\(\*|-\[|\[\[:', pattern):
        raise Unsupported
    try:
        nodes = ast.parse(pattern.replace(r"\z", r"\Z"))
    except (re.error, OverflowError) as exc:
        raise Unsupported from exc
    if nodes.state.flags != re.UNICODE:
        raise Unsupported
    return list(nodes)


class _Graph:
    def __init__(self, plain_space=True):
        self.plain_space = plain_space
        self.edges = []
        self.skip = []

    def node(self):
        self.edges.append([])
        self.skip.append([])
        return len(self.edges) - 1

    def edge(self, a, b, chars=(), exclude=True):
        self.edges[a].append((frozenset(chars), exclude, b))

    def build(self, a, b, nodes):
        if not nodes:
            self.skip[a].append(b)
        for i, (op, arg) in enumerate(nodes):
            z = b if i + 1 == len(nodes) else self.node()
            if op is ast.LITERAL:
                self.edge(a, z, (arg,), False)
            elif op is ast.NOT_LITERAL:
                self.edge(a, z, (arg,))
            elif op is ast.IN:
                self.charset(a, z, arg)
            elif op is ast.ANY:
                self.edge(a, z)
            elif op is ast.BRANCH:
                for arm in arg[1]:
                    self.build(a, z, arm)
            elif op is ast.SUBPATTERN and not arg[1] and not arg[2]:
                self.build(a, z, arg[3])
            elif op in (ast.AT, ast.ASSERT, ast.ASSERT_NOT):
                self.skip[a].append(z)
            elif op in (ast.MIN_REPEAT, ast.MAX_REPEAT):
                low, high, body = arg
                if low == 0:
                    self.skip[a].append(z)
                if high:
                    if high == 1:
                        self.build(a, z, body)
                    else:
                        # Widen all positive repeat counts to one or more.
                        start, end = self.node(), self.node()
                        self.skip[a].append(start)
                        self.build(start, end, body)
                        self.skip[end].extend((start, z))
            else:
                raise Unsupported
            a = z

    def charset(self, a, b, members):
        negative = members[0][0] is ast.NEGATE
        chars = set()

        for op, arg in members[int(negative):]:
            if op is ast.LITERAL:
                chars.add(arg)
            elif op is ast.RANGE and arg[1] - arg[0] <= 128:
                chars.update(range(arg[0], arg[1]+1))
            elif self.plain_space and not negative and op is ast.CATEGORY and arg is ast.CATEGORY_SPACE:
                chars.add(32)
            else:
                self.edge(a, b)
                return
        # At run time, all non-space whitespace falls back to the regex.
        self.edge(a, b, chars, negative)

    def reverse(self):
        old_edges, old_skip = self.edges, self.skip
        self.edges = [[] for _ in old_edges]
        self.skip = [[] for _ in old_skip]
        for a, edges in enumerate(old_edges):
            for chars, exclude, b in edges:
                self.edge(b, a, chars, exclude)
            for b in old_skip[a]:
                self.skip[b].append(a)

    def compile(self, root, end):
        @lru_cache(maxsize=None)
        def close(n):
            seen = {n}
            todo = [n]
            while todo:
                for successor in self.skip[todo.pop()]:
                    if successor not in seen:
                        seen.add(successor)
                        todo.append(successor)
            return frozenset(i for i in seen if i == end or self.edges[i])

        def target(group):
            if not group:
                return ()
            return frozenset().union(*(close(i) for i in group))

        def transit(group):
            excluded = {}
            signs = defaultdict(set)
            blocked = defaultdict(set)
            for state in group:
                for chars, exclude, dst in self.edges[state]:
                    if exclude:
                        excluded[dst] = excluded[dst] & chars if dst in excluded else chars
                    else:
                        for code in chars:
                            signs[code].add(dst)
            for dst, chars in excluded.items():
                for code in chars:
                    blocked[code].add(dst)
            default = set(excluded)
            fallback = target(default)
            moves = {}
            for code in sorted(blocked.keys() | signs.keys()):
                into = target(default - blocked[code] | signs[code])
                if into != fallback:
                    moves[code] = into
            return fallback, moves

        ids = {(): 0}
        rows = []
        queue = deque()
        size = 1

        def number(group):
            if group not in ids:
                ids[group] = len(ids)
                queue.append(group)
            return ids[group]
        number(close(root))
        while queue:
            group = queue.popleft()
            fallback, moves = transit(group)
            rows.append((end in group, number(fallback), [(k, number(g)) for k,g in moves.items()]))
            size += 2 + 2 * len(moves)
            if size >= 160000 or len(rows) > 3000:
                raise Unsupported
        return rows


def compile_rule(pattern):
    body = _nodes(pattern)
    flip = body[-1] in [(ast.AT, ast.AT_END), (ast.AT, ast.AT_END_STRING)]
    front = body[0] in [(ast.AT, ast.AT_BEGINNING), (ast.AT, ast.AT_BEGINNING_STRING)]
    if flip:
        body.pop()
    elif front:
        body.pop(0)
    g = _Graph()
    a, b = g.node(), g.node()
    g.build(a, b, body)
    if flip:
        g.reverse()
        a, b = b, a
    if not flip and not front:
        g.edge(a, a)
    rows = g.compile(a,b)
    # Minimize equivalent states before packing offsets into ushort cells.
    partition = [0] + [1] * len(rows)
    while True:
        compact = {}
        group = [0]
        for accept, default, moves in rows:
            base = partition[default]
            signature = accept, base, tuple((k, partition[n]) for k, n in moves if partition[n] != base)
            group.append(compact.setdefault(signature, len(compact) + 1))
        if partition == group:
            break
        partition = group
    rows = list(compact)
    offsets, size = [0], 1
    for _, _, moves in rows:
        offsets.append(size)
        size += 2 + 2 * len(moves)
    if size >= 65535:
        raise Unsupported
    code = [int(flip)]
    for accept, default, moves in rows:
        code.extend([len(moves) * 2 + int(accept), offsets[default]])
        for c, n in moves:
            code.extend([c, offsets[n]])
    return code


def packed(pattern):
    code = compile_rule(pattern)
    return b64encode(struct.pack("<%dH" % len(code), *code)).decode("ascii")

def _prefixes(pattern, width):
    """Find short literal starts, allowing up to two arbitrary leading units."""
    body = _nodes(pattern)
    if body[0] in [(ast.AT, ast.AT_BEGINNING), (ast.AT, ast.AT_BEGINNING_STRING)]:
        raise Unsupported
    g = _Graph(False)
    a, b = g.node(), g.node()
    g.build(a, b, body)
    front = [(a, (), 0)]
    seen, words = set(), set()
    delay = 0

    def record(sequence):
        if not sequence:
            raise Unsupported
        words.add(sequence)
        if len(words) > 352:
            raise Unsupported

    while front:
        state = front.pop()
        if state in seen:
            continue
        seen.add(state)
        node, sequence, skip = state
        if skip > 2 or len(seen) > 6400:
            raise Unsupported
        delay = max(delay, skip)
        if node == b or len(sequence) == width:
            record(sequence)
            continue
        front.extend((n, sequence, skip) for n in g.skip[node])
        for chars, outside, target in g.edges[node]:
            if outside or len(chars) > 48:
                if sequence:
                    record(sequence)
                else:
                    front.append((target, (), skip+1))
            else:
                front.extend((target, sequence + (unit,), skip) for unit in chars)
    return delay, words


def prefix(pattern):
    for width in (6, 3):
        try:
            delay, words = _prefixes(pattern, width)
        except Unsupported:
            continue
        return _table(2 + delay, words)
    raise Unsupported


def _table(mode, words):
    # Single units and longer words have separate buckets. Collisions
    # require the same full, ordinal comparison as every other candidate.
    code = [mode] + [0] * (128 + 256)
    for seq in sorted(words, key=lambda word: (-len(word), word)):
        if any(seq[:n] in words for n in range(1, len(seq))):
            continue
        bucket = 1 + (seq[0] & 127) if len(seq) == 1 else 129 + ((seq[0]*197 + seq[1]) & 255)
        code[bucket], old = len(code), code[bucket]
        code.extend((old, len(seq), *seq))
    return b64encode(struct.pack("<%dH" % len(code), *code)).decode("ascii")


def tail(pattern):
    r"""A bounded expression ending at $ or \z can skip earlier starts."""
    def ends(nodes):
        if not nodes:
            return False
        op, arg = nodes[-1]
        if op is ast.AT:
            return arg in (ast.AT_END, ast.AT_END_STRING)
        return op is ast.BRANCH and all(ends(arm) for arm in arg[1])

    if not ends(_nodes(pattern)):
        raise Unsupported
    maximum = ast.parse(pattern.replace(r"\z", r"\Z")).getwidth()[1]
    if maximum > 64:
        raise Unsupported
    # The optional final newline counts as one additional UTF-16 unit.
    return b64encode(struct.pack("<HH", 5, maximum + 1)).decode("ascii")


def witness(pattern):
    """Cover every successful arm with at least one mandatory substring."""
    def cost(words):
        return sum((900, 110, 22, 7, 4, 3)[min(len(w), 6)-1]
                   if w.isascii() else 5 if len(w) == 1 else 1 for w in words)

    def combine(groups):
        if not all(groups) or sum(map(len, groups)) > 512:
            return None
        return set.union(*groups)

    def atom(op, arg):
        if op is ast.LITERAL:
            return None, {chr(arg)}
        if op is ast.IN and all(o is ast.LITERAL for o, _ in arg):
            return None, {chr(unit) for _, unit in arg}
        if op is ast.BRANCH:
            return tuple(combine(group) for group in zip(*(sequence(arm) for arm in arg[1])))
        if op is ast.SUBPATTERN and not arg[1] and not arg[2]:
            return sequence(arg[3])
        if op in (ast.MIN_REPEAT, ast.MAX_REPEAT):
            low, high, body = arg
            mandatory, exact = sequence(body)
            if high == 1 and exact:
                return (mandatory, exact) if low else (None, exact | {""})
            return mandatory if low else None, None
        return None, None

    def sequence(body):
        options, run, complete = [], {""}, True
        for op, arg in body:
            if op in (ast.AT, ast.ASSERT, ast.ASSERT_NOT):
                continue
            mandatory, exact = atom(op, arg)
            if mandatory:
                options.append(mandatory)
            if exact and len(run) * len(exact) <= 192:
                run = {a+b for a in run for b in exact}
            else:
                complete = False
                run = exact or {""}
            if "" not in run:
                options.append(run)
        return min(options, key=cost, default=None), run if complete else None

    words, _ = sequence(_nodes(pattern))
    if not words or len(words) > 512:
        raise Unsupported
    return _table(6, {tuple(map(ord, word[:12])) for word in words})
