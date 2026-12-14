"""Generate test inputs from the grammar and invented utterances. Never store a route or label."""
import re

from proof import choices, lanes

V, N, A = map(chr, (0xE000, 0xE001, 0xE002))


def sample(tokens, seed):
    parts = []
    for op, arg in tokens:
        kind = str(op)
        if kind == "LITERAL":
            parts.append(chr(arg))
        elif kind in ("AT", "ASSERT", "ASSERT_NOT"):
            continue
        elif kind in ("ANY", "NOT_LITERAL"):
            parts.append("x 中1"[seed % 4])
        elif kind == "BRANCH":
            parts.append(sample(arg[1][seed % len(arg[1])], seed))
        elif kind in ("MAX_REPEAT", "MIN_REPEAT"):
            low, high, child = arg
            parts.append(sample(child, seed) * (low + int(low < high and seed % 2 == 1)))
        elif kind == "IN":
            if str(arg[0][0]) == "NEGATE":
                parts.append("x 中1"[seed % 4])
            else:
                typ, value = arg[seed % len(arg)]
                parts.append(chr(value[0] if str(typ) == "RANGE" else value))
        else:
            raise ValueError(kind)
    return "".join(parts)


def example(pattern):
    tree, regex = re._parser.parse(pattern), re.compile(pattern)
    for seed in range(12):
        body = sample(tree, seed)
        for prefix, suffix in (("", ""), ("", "."), ("", " "), ("", " a"), ("", V), ("a", ""), ("中", "a")):
            text = prefix + body + suffix
            if regex.search(text):
                return text
    raise ValueError(f"Need a synthetic input for {pattern[:90]!a}")


def inputs():
    branches = [example(p) for raw in lanes.PATTERNS.values() for p in choices(lanes.expand(raw))]
    public = ["", "stop", "STOP NOW!", "先别动", "停", "等一下", "the second one", "第二个", "说明",
              "help", "ok", "好", "just a question", "why?", "哪一个", "不是这个", "yes", "不不",
              "别拿了，换个话题", "history: please lift the box", "i said 'lift the box', not now",
              "#V# #N#", "#A#？", "lift the box" + "!" * 244, "!" * 257,
              # Keep a Han particle after a Latin keyword when aliases are masked.
              "stop一下", "wait一下", "我说stop啊", "don't给我拿红盒", "no先拿红盒", "say先拿红盒",
              "ivy says先拿红盒", "no 先拿红盒", "no,先拿红盒", "no_先拿红盒", "no2先拿红盒",
              "no拿红盒", "不要拿红盒", "为什么要拿红盒"]
    marked = []
    for token in (V, N, A):
        public += [token, "stop" + token, token + "拿红盒", "please lift " + token, "why " + token + "?"]
    for sep in ("", " ", ".", ",", "；", "、", "，", "。", "！", "？", ";", "'",
                "’", "…", "—", "——", "！？…", "「」", "“”", "　", "\u00a0", "\u200b", "⋯",
                "🤔", "\U0001e000", "\U0001e001", "\U0001e002", "\U00010061"):
        marked += [A + sep + V + N, f"{V}{N}{sep}no{sep}{N}", f"请{V}{sep}the {N}",
                   f"第2{sep}个{N}", f"{A} says{sep}不要{V}这个{N}", f"{V}{sep}{N}{sep}算了"]
        public += [f"阿羽{sep}lift the box", f"ivy{sep}请拿red box", f"举起{sep}blue lamp",
                   f"先别拿{sep}no{sep}lift the lamp", f"why{sep}放好蓝灯", f"stop{sep}now",
                   f"第二个{sep}the third one", f"lift box{sep}actually 放好蓝灯", f"yes{sep}好"]
    return {"guard": sorted(set(branches + marked)), "public": sorted(set(public))}
