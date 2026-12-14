"""Conservative literal index for trusted, checked-in recognition patterns.

A hit in this index *only* permits an ordinary regex search. A miss can skip
it iff every accepting branch consumes one of the indexed literals. Empty
means "always search". Unknown syntax falls back for the entire expression.
No parser from a particular Python implementation is required at runtime.
"""
from collections import defaultdict
import json
import re


class _Frequency:
    """Minimize expected regex calls on the fit text, without using labels.

    Each bit names one training line. Union counts distinct documents even
    when several literal alternatives occur in the same utterance. Changing
    the corpus can change the size and selectivity of the generated index,
    never whether a matching regex can be reached.
    """

    def __init__(self, lines):
        self.documents = defaultdict(int)
        for index, line in enumerate(lines):
            line = line.lower()
            bit = 1 << index
            for start in range(len(line)):
                for end in range(start + 1, min(start + 3, len(line)) + 1):
                    self.documents[line[start:end]] |= bit

    def cost(self, group):
        mask = 0
        for literal in group:
            mask |= self.documents.get(literal, 0)
        return mask.bit_count() + len(group), len(group), -sum(map(len, group))

    def choose(self, groups):
        return min((g for g in groups if g), key=self.cost, default=set())

    def anchor(self, run):
        if len(run) <= 3:
            return run
        grams = (run[i:i + 3] for i in range(len(run) - 2))
        return min(grams, key=lambda g: self.documents.get(g, 0).bit_count())


def _choices(branches):
    if not all(branches):
        return set()
    return set().union(*branches)


class _Pattern:
    """Extract evidence from a restricted, case-sensitive regex grammar."""

    def __init__(self, raw, rank, command=False):
        self.command = command
        self.rank = rank
        self.raw = raw
        self.index = 0

    def _take(self, token):
        if not self.raw.startswith(token, self.index):
            return False
        self.index += len(token)
        return True

    def _next(self):
        c = self.raw[self.index]
        self.index += 1
        return c

    def _optional(self):
        start = self.index
        optional = self._quantifier()
        # Lazy vs greedy changes which match is returned, never whether
        # the preceding atom was mandatory. Preserve older indexes by opt-in.
        if self.command and self.index != start:
            self._take("?")
        return optional

    def _quantifier(self):
        if self._take("?") or self._take("*"):
            return True
        if self._take("+"):
            return False
        if self._take("{"):
            end = self.raw.index("}", self.index)
            quantifier = self.raw[self.index:end]
            if not re.fullmatch(r"[0-9]+(?:,[0-9]*)?", quantifier):
                raise ValueError("Unrecognized repeat")
            self.index = end + 1
            return int(quantifier.split(",")[0]) == 0
        return False

    def _group(self):
        assertion = False
        if not self._take("?:"):
            for symbol in ("?=", "?!", "?<=", "?<!"):
                if self._take(symbol):
                    assertion = True
                    break
            else:
                raise ValueError("Only non-capturing groups and assertions")
        found = self.parse()
        if not self._take(")"):
            raise ValueError("Unclosed group")
        return set() if assertion else found

    def _class(self):
        negative = self._take("^")
        choices = set()
        if self._take("]"):
            choices.add("]")
        while not self._take("]"):
            c = self._next()
            if c == "\\":
                self._next()
                negative = True
            elif c in "[-&":
                negative = True
            else:
                choices.add(c)
        return set() if negative else choices

    def parse(self):
        branches = []
        parts = []
        run = ""

        def flush():
            nonlocal run
            if run:
                # Consecutive literals are mandatory in the given order.
                parts.append({self.rank.anchor(run)})
                run = ""

        while self.index < len(self.raw) and self.raw[self.index] != ")":
            c = self._next()
            if c == "|":
                flush()
                branches.append(self.rank.choose(parts))
                parts = []
                continue
            if c == "(":
                found = self._group()
            elif c == "[":
                found = self._class()
            elif c == "\\":
                escape = self._next()
                if self.command and escape in "AZ":
                    found = set()
                elif self.command and escape in "?.!":
                    found = {escape}
                elif escape in 'bwsdDWSB"':
                    found = set()
                else:
                    raise ValueError("Unrecognized escape")
            elif c in "^$.":
                found = set()
            elif c in "{}?*+":
                raise ValueError("Unsupported repeat")
            elif self.index == len(self.raw) or self.raw[self.index] not in "?*+{":
                run += c
                continue
            else:
                # Do not join a repeated atom to either neighboring run.
                found = {c}
            flush()
            if not self._optional() and found:
                parts.append(found)
        flush()
        branches.append(self.rank.choose(parts))
        return _choices(branches)


def literals(raw, rank=None, *, command=False):
    if any(not (0 < ord(c) < 0x10000) for c in raw):
        return set()
    parser = _Pattern(raw, rank or _Frequency(()), command)
    try:
        group = parser.parse()
    except (IndexError, ValueError, RecursionError):
        return set()
    return group if parser.index == len(raw) else set()


def code(text):
    """A one to three UTF-16 unit literal encoded exactly in a positive int64."""
    result = 0
    for c in text:
        result = (result << 16) | ord(c)
    return result


def build(guards, lines=(), *, command=False):
    rank = _Frequency(lines)
    buckets = defaultdict(list)
    defaults = []
    for i, raw in enumerate(guards.values()):
        group = literals(raw, rank, command=command)
        defaults.append(0 if group else 1)
        for literal in sorted(group):
            buckets[code(literal)].append(i)
    return defaults, sorted(buckets.items())


def _quote(numbers):
    return json.dumps(numbers, separators=(",", ":"))


def gd_index(index):
    defaults, grams = index
    lines = []
    lines.extend(["const DEFAULTS := " + _quote(defaults), "const GRAMS := {"])
    lines.extend(f"\t{key}: {_quote(indices)}," for key, indices in grams)
    lines.extend(["}", "", "", """static func _mark(key: int, gate: PackedByteArray) -> void:
\tif GRAMS.has(key):
\t\tfor i: int in GRAMS[key]:
\t\t\tgate[i] = 1


static func candidates(text: String) -> PackedByteArray:
\tvar gate := PackedByteArray(DEFAULTS)
\tvar prev := 0
\tvar pair := 0
\tfor i in text.length():
\t\tvar c := text.unicode_at(i) & 65535
\t\t_mark(c, gate)
\t\tif i > 0:
\t\t\t_mark((prev << 16) | c, gate)
\t\tif i > 1:
\t\t\t_mark((pair << 16) | c, gate)
\t\tpair = (prev << 16) | c
\t\tprev = c
\treturn gate"""])
    return lines


def cs_index(index):
    defaults, grams = index
    lines = []
    values = [str(i) for key, ids in grams for i in (key, len(ids), *ids)]
    lines.extend(["        static readonly byte[] Defaults = { " + ", ".join(map(str, defaults)) + " };",
                  "        static readonly long[] Index =", "        {"])
    lines.extend("            " + ", ".join(values[i:i + 24]) + "," for i in range(0, len(values), 24))
    lines.extend(["        };", """        static readonly Dictionary<long, int> Grams = BuildGrams();

        static Dictionary<long, int> BuildGrams()
        {
            var map = new Dictionary<long, int>();
            for (int p = 0; p < Index.Length;)
            {
                map.Add(Index[p], p + 1);
                p += (int)Index[p + 1] + 2;
            }
            return map;
        }

        static void Mark(long key, byte[] gate)
        {
            if (!Grams.TryGetValue(key, out int p)) return;
            int end = p + (int)Index[p];
            while (p < end) gate[(int)Index[++p]] = 1;
        }

        internal static byte[] Candidates(string text)
        {
            var gate = (byte[])Defaults.Clone();
            for (int i = 0; i < text.Length; ++i)
            {
                long bits = text[i];
                Mark(bits, gate);
                if (i > 0) Mark(bits |= (long)text[i - 1] << 16, gate);
                if (i > 1) Mark(bits | ((long)text[i - 2] << 32), gate);
            }
            return gate;
        }"""])
    return lines
