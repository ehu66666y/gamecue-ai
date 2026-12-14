"""Use a proven necessary literal to skip whole-line boolean guard searches."""
from collections import defaultdict
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"routing/checks/lanes"))
import proof
from scene_prefilter import _Frequency, code, literals


def table(signals):
    if len(signals)>63:
        raise ValueError("too many signal bits")
    rank = _Frequency(list(proof.lanes.statements()))
    buckets = defaultdict(int)
    always = 0
    masks = {}
    for i,(name,pattern) in enumerate(signals.items()):
        # Width is fixed. Never rewrite character classes with arbitrary escapes.
        unescaped = re.sub(r"\\u(e00[012])",lambda m:chr(int(m[1],16)),pattern)
        anchors = literals(unescaped,rank,command=True)
        if anchors:
            if not proof.transition_checker(anchors)(pattern):
                raise ValueError("optional signal anchor in "+name)
            for word in anchors:
                buckets[code(word)] |= 1<<i
            masks[name] = 1<<i
        else:
            always |= 1<<i
    return always, sorted(buckets.items()), masks


def method(always, buckets, cs):
    if cs:
        pairs = "\n".join(f"            {{ {k}L, {v}L }}," for k,v in buckets)
        return ("""        static readonly Dictionary<long,long> Anchors = new Dictionary<long,long>
        {
""" + pairs + """
        };

        // A mask only skips impossible searches. Search the original expression on a hit.
        static long Candidates(string line)
        {
            long window = 0, bits = """ + str(always) + """L;
            foreach (char unit in line)
            {
                if (Char.IsSurrogate(unit)) return -1;
                window = ((window & 0xffffffffL) << 16) | (long)(uint)unit;
                if (Anchors.TryGetValue(unit, out long a)) bits |= a;
                if (Anchors.TryGetValue(window & 0xffffffffL, out long b)) bits |= b;
                if (Anchors.TryGetValue(window, out long c)) bits |= c;
            }
            return bits;
        }
""")
    pairs = "\n".join(f"\t{k}: {v}," for k,v in buckets)
    return """const ANCHORS := {
""" + pairs + """
}


static func _candidates(line: String) -> int:
\tvar window := 0
\tvar bits := """ + str(always) + """
\tfor i in line.length():
\t\tvar unit := line.unicode_at(i)
\t\tif unit > 65535:
\t\t\treturn -1
\t\twindow = ((window & 0xffffffff) << 16) | unit
\t\tbits |= ANCHORS.get(unit, 0)
\t\tbits |= ANCHORS.get(window & 0xffffffff, 0)
\t\tbits |= ANCHORS.get(window, 0)
\treturn bits
"""


def generate(readers, signals):
    always,buckets,masks = table(signals)
    for cs,name in ((True,"SpeechReader.cs"),(False,"speech_reader.gd")):
        source = readers[name]
        anchor = "            var line = u.Line;\n" if cs else "\tvar line: String = u.line\n"
        definition = "            long gate = Candidates(line);\n" if cs else "\tvar gate := _candidates(line)\n"
        if source.count(anchor)!=1:
            raise ValueError("reader shape")
        prefix,body = source.split(anchor)
        pattern = r"Said\(S\.(\w+)\)" if cs else r'_head\.has\("(\w+)",line\)'
        def wrap(match):
            bit = masks.get(match[1])
            if not bit:
                return match[0]
            suffix = "L" if cs else ""
            conjunction = " && " if cs else " and "
            return f"((gate & {bit}{suffix}) != 0{conjunction}{match[0]})"
        body = re.sub(pattern,wrap,body)
        method_text = method(always,buckets,cs)
        if cs:
            insert = "        const char Verb ="
            prefix = prefix.replace(insert,method_text+"\n"+insert)
        else:
            # Keep all constants before the instance variables.
            intro,code_text = method_text.split("static func",1)
            prefix = prefix.replace("var _live :=",intro+"var _live :=")
            prefix = prefix.replace("func _init(","static func"+code_text+"\n\nfunc _init(")
        readers[name] = prefix+anchor+definition+body
