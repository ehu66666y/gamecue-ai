"""Build equivalent, narrower Boolean checks from the trusted v0.8 bilingual grammar.

Only the OR at depth zero is split. A cheap literal test can discard impossible
branches. All other branches still go through the engine's ordinary regex.
The original pattern is retained for ordered match extraction and cancellation.
"""
import argparse
from collections import defaultdict
from functools import lru_cache
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT/"tools/gamecue_fit"))
sys.path.insert(0, str(HERE))
from command_grammar import PATTERNS, CS, GD, expand
from scene_prefilter import _Frequency, literals, code, cs_index, gd_index
from fit import CORPORA, mark

WARM = 128
LANES = 7


def statements():
    # Only unlabeled, delexicalized developer utterances choose costs. They
    # cannot add terms to a pattern or bypass any matching alternative.
    for corpus in CORPORA:
        path = ROOT/"benchmarks"/corpus
        world = {w["id"]:w for w in json.loads((path/"worlds.json").read_text("utf8"))}
        for c in json.loads((path/"cases.json").read_text("utf8")):
            line = mark(world[c[0]],c[2])[0]
            yield line
            parts = re.split("[,;.!?…—]+",line)
            if len(parts)>1:
                for s in parts:
                    if s.strip():
                        yield s.strip()


def branches(expression):
    if re.compile(expression).groups:
        raise ValueError("Capture cannot be reordered")
    start = depth = 0
    inside = quoted = False
    parts = []
    for i,c in enumerate(expression):
        if quoted:
            quoted = False
        elif c == "\\":
            quoted = True
        elif inside:
            if c == "]":
                inside = False
        elif c == "[":
            if expression[i+1:].startswith(("]","^]")):
                return [expression]
            inside = True
        elif c == "(":
            if expression[i:i+3] not in ("(?:","(?=","(?!","(?<"):
                return [expression]
            depth += 1
        elif c == ")":
            depth -= 1
        elif not depth and c == "|":
            parts.append(expression[start:i])
            start = i+1
    if quoted or depth or inside:
        return [expression]
    parts.append(expression[start:])
    return parts


def cluster(expr,rank,all_bits):
    # Each item is the exact OR of its member branches. Its trigger mask is
    # the union of their mandatory alternatives. Zero evidence means always run.
    parts = []
    for branch in branches(expr):
        anchors = literals(branch,rank,command=True)
        bits = 0 if anchors else all_bits
        for key in anchors:
            bits |= rank.documents.get(key,0)
        parts.append((branch,bits,anchors))
    if len(parts) == 1:
        return [(expr,parts[0][2])]
    # Start with the most expensive branches, then choose the smallest extra
    # number of regex bytes estimated to run. An estimate cannot elide a test.
    parts.sort(key=lambda row: -len(row[0])*(row[1].bit_count()+1))
    bins = []
    for text,bits,anchors in parts:
        choices = []
        for i,(body,used,_) in enumerate(bins):
            cost = ((used|bits).bit_count()+1)*(len(body)+len(text)+56) - (used.bit_count()+1)*(len(body)+55)
            choices.append((cost,i))
        if len(bins)<LANES:
            choices.append(((bits.bit_count()+1)*(len(text)+55),len(bins)))
        _,i=min(choices)
        if i == len(bins):
            bins.append((text,bits,anchors))
        else:
            body,used,terms=bins[i]
            bins[i]=(body+"|"+text,used|bits,terms|anchors if terms and anchors else set())
    return [(body,terms) for body,_,terms in bins]


@lru_cache(maxsize=1)
def table():
    lines = list(statements())
    rank = _Frequency(lines)
    buckets = defaultdict(lambda: defaultdict(int))
    defaults, groups = [], []
    for i,(key,source) in enumerate(PATTERNS.items()):
        expr = expand(source)
        if i in (0,106):
            # v0.8 uses these two directly, including exact Match positions.
            rows = [(expr, literals(expr,rank,command=True))]
        else:
            rows = cluster(expr, rank, (1<<len(lines))-1)
        defaults.append(0)
        for j,(pattern,terms) in enumerate(rows):
            if not terms:
                defaults[i] |= 1<<j
            for s in terms:
                buckets[code(s)][i] |= 1<<j
        groups.append([row[0] for row in rows])
    if len(groups)>255 or list(PATTERNS)[0]!="halt" or len(groups[106])!=1:
        raise ValueError("Reader ABI changed")
    # Prepack (group, bitmask). Every dispatch remains a single integer OR.
    return groups, (defaults,[(gram,[(i<<8)|mask for i,mask in sorted(d.items())])
        for gram,d in sorted(buckets.items())])


def quote(pattern):
    s=json.dumps(pattern,ensure_ascii=False)
    for i in range(3):
        s=s.replace(chr(0xe000+i),"\\ue00"+str(i))
    return s


def render(cs):
    groups,index = table()
    source=(CS if cs else GD).read_text("utf8")
    if cs:
        start = source.index("        static readonly Regex[] Patterns =")
        end = source.index("        static bool Topic(")
        lines=["        static readonly Regex[][] Patterns =", "        {"]
        for name,choices in zip(PATTERNS,groups):
            lines.append("            new Regex[] { // "+name)
            for s in choices:
                lines.append("                new Regex("+quote(s)+", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(40)),")
            lines.append("            },")
        lines.append("        };")
        table_code="\n".join(cs_index(index)).replace("while (p < end) gate[(int)Index[++p]] = 1;",
            "while (p < end) { int x = (int)Index[++p]; gate[x >> 8] |= (byte)(x & 255); }")
        if "gate[x >> 8]" not in table_code:
            raise ValueError("C# index changed")
        lines += [table_code,"""
        static bool Hit(int i, byte[] gate, string text)
        {
            int bits = gate[i];
            if (bits == 128) return true;
            for (int j = 0; bits != 0; ++j, bits >>= 1)
                if ((bits & 1) != 0 && Patterns[i][j].IsMatch(text))
                {
                    gate[i] = 128;
                    return true;
                }
            gate[i] = 0;
            return false;
        }
"""]
        source=source.replace("Patterns[106].Match(", "Patterns[106][0].Match(").replace(
            "Patterns[0].IsMatch(", "Patterns[0][0].IsMatch(")
    else:
        start=source.index("static var _patterns := [")
        end=source.index("static func _topic(")
        lines=["static var _patterns := ["]
        for name,choices in zip(PATTERNS,groups):
            lines.append("\t[ # "+name)
            for s in choices:
                lines.append("\t\tRegEx.create_from_string("+quote(s)+"),")
            lines.append("\t],")
        lines.append("]")
        table_code="\n".join(gd_index(index)).replace("gate[i] = 1","gate[i >> 8] |= i & 255")
        if "gate[i >> 8]" not in table_code:
            raise ValueError("Godot index changed")
        lines += [table_code,"""

static func _hit(i: int, gate: PackedByteArray, text: String) -> bool:
\tvar bits := gate[i]
\tif bits == 128:
\t\treturn true
\twhile bits:
\t\tvar bit := bits & -bits
\t\tif _patterns[i][BIT_INDEX[bit]].search(text) != null:
\t\t\tgate[i] = 128
\t\t\treturn true
\t\tbits ^= bit
\tgate[i] = 0
\treturn false


const BIT_INDEX := {1:0,2:1,4:2,8:3,16:4,32:5,64:6}
"""]
        source=source.replace("_patterns[106].search_all(", "_patterns[106][0].search_all(").replace(
            "_patterns[0].search(", "_patterns[0][0].search(")
    return source[:start]+"\n".join(lines)+"\n\n"+source[end:]


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True,help="New directory for the two generated source files")
    output=p.parse_args().out
    output.mkdir(parents=True,exist_ok=False)
    for cs,path in ((True,CS),(False,GD)):
        (output/path.name).write_bytes(render(cs).encode())
    print("Generated",sum(map(len,table()[0])),"alternative groups")
