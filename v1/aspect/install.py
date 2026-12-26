"""Compile one bounded Chinese predicate grammar into the two readers.

Only registry entries can supply an action. Captures reassemble its surface
form around a marked, independently resolved item. No input ever becomes
part of a regular expression.
"""
from pathlib import Path
import json
import re

HERE = Path(__file__).resolve().parent
HAN = "[一-鿿]"
UNIT = "[个张枚次份段遍趟件本只条把套层轮圈道颗片块步点局]"
HEAD = f"({HAN}{{1,3}}?)"
PART = f"({HAN}{{1,6}}?)"
ACTION = f"({HAN}{{1,10}}?)"
MOVE = "(上去|上来|下来|下去|起来|出去|出来|进来|进去|回去|回来|过去|过来|走|掉|开|好|上|下)"
START = r"\A(?:~[,! ]{0,2})?"
LEAD = (r"(?:(?:哦对了|那就|好吧?|来|嗯|哎|诶|哦),)?"
        r"(?:(?:我改主意了|改成|改为|换成|换为),?)?"
        r"(?:请你?|麻烦你?|劳驾|替我|帮我|帮忙|给我|现在|再|先|直接|顺手|快|去){0,3}")
END = r"(?:吧|啊|哦|呀|呗|哈|就[成好行])?(?:,?(?:谢谢你?|辛苦了|麻烦了))?[.! ]{0,3}\z"

# A reason is consumed in its entirety. No arbitrary text after a request.
PERCEPTION = (r"我(?:都|已经|也|实在)?(?:听|看|认|拿|估|分|辨|读|找)不"
              r"(?:准|清楚?|见|懂|出来|到)(?:[一-鿿]{1,3}(?:声|声音|字|字迹|颜色|形状))?了?")
REASON = (r"(?:,(?:" + PERCEPTION +
          r"|我(?:来|要|得)?(?:记|看|瞧|听|记下|记录|确认|核对)(?:一下|下|一遍)"
          r"|(?:赶|接|跟|用|排|对|合)得上|(?:字|声音|光线|图|字迹|颜色)太[大小高低暗亮深浅轻重]"
          r"|我(?:的)?[一-鿿]{1,3}[里内上]没多少(?:地方|空间|位置|余地)了)"
          r"|好(?:出发|走|动身|开工|继续|赶路))?")
FINAL = r"(?:吧|啊|哦|呀|呗|哈|就[成好行])?" + REASON + r"(?:,?(?:谢谢你?|辛苦了|麻烦了))?[.! ]{0,3}\z"


def patterns():
    """Each branch names the verb and complement by local capture number."""
    request = START + LEAD
    rules = [
        ("question", START + r"(?:给|把|将)?#" + ACTION + r"\?{1,3}\z", 1, 0),
        # Interruptions can introduce a replacement only with an active
        # topic, a new positive predicate and an explicit replacement cue.
        ("restart", START + r"(?:等等|慢着|等下|等一下|等会儿?),(?:改[为成]|换[为成]|先)(?:给|把|帮)#" +
         ACTION + END, 1, 0),
        ("repair", request + ACTION + r"#,(?:不对|弄错了|说错了|看错了)[啊呀]?,"
         r"(?:(?:[我你]?看(?:花眼|走眼|错)|我?弄错|说错|选错)了,)?(?:应该是|是|我要的是|换成|改成)#" + END, 1, 0),
        ("switch", START + r"(?:哎|诶|啊)?(?:应该|该)" + HEAD + "#的" + PART +
         r",(?:[我你]?(?:弄错|选错|说错|搞错)了)" + END, 1, 2),
        ("edit", START + r"我改主意了,(?:去|换成|改成|请|帮我)" + HEAD + "#的" + PART + END, 1, 2),
        ("reason", request + "#" + ACTION + r",我(?:听|看|拿|估|量|辨|认)不(?:准|清楚?|懂)" + END, 1, 0),
        # The causative must itself be registered with the pronoun.
        ("causative", START + r"(?:能|可以)(?:帮我|请你)?让#" + PART +
         r"(?:一?会儿?|一下|一阵子)?吗\?" + PERCEPTION + r"[.! ]{0,3}\z", 1, 0),
        ("causative", request + "让#" + PART + r"(?:一?会儿?|一下|一阵子)?" + END, 1, 0),
        # In a caution the hazard must be an injury to a body part. A
        # negative operation, an unbound object or a delayed cue cannot fit.
        ("caution", request + r"#(?:你)?(?:记得|记着|记住|务必)" + ACTION +
         r",(?:小心|可|注意)?别[扎划烫碰磕夹扭割刺伤砸撞蹭][着伤到破疼](?:[你我]的?)?"
         r"(?:手|脚|脸|眼睛|手指|胳膊|腿)" + END, 1, 0),
        ("part", request + r"#(?:还)?(?:少|缺)(?:一?" + UNIT + ")?" + PART +
         r",(?:请|你给|给|你|帮我|麻烦你|给我)" + HEAD + r"(?:上|好|起来)" + END, 2, 1),
        ("part", request + r"(?:给|替|帮)#把" + PART + r"(?:的地方|的部分)?" +
         HEAD + r"(?:好|上|起来)" + END, 2, 1),
        ("part", request + "#的" + PART + r"(?:你)?(?:帮我|给它|给我|请你|记得)" +
         HEAD + r"(?:好|上|起来)" + END, 2, 1),
        ("part", request + r"#的?" + PART + r"(?:都|又|已经)?[乱松破脏坏湿干歪散花裂旧]了,"
         r"(?:快去|去|帮我|麻烦你|请|你去)" + HEAD + r"(?:一下|一遍|一回|好)" + END, 2, 1),
        ("query", START + r"我(?:拿不准|不知道|看不出|不清楚)#(?:到底)?有多[深重沉轻宽长大高厚远热冷],"
         r"(?:麻烦你|你去|请你|给我|帮我|替我)" + ACTION + END, 1, 0),
        ("split", request + HEAD + "#的" + PART + FINAL, 1, 2),
        ("motion", request + HEAD + "#" + MOVE + FINAL, 1, 2),
        ("named", request + r"(?:往|向)#(?:上|里)" + ACTION + FINAL, 1, 0),
        ("named", request + r"(?:给|为|把|将|替|帮)?#(?:你给|给我|记得|先|帮我|给|请你|麻烦你)?" + ACTION + FINAL, 1, 0),
        ("named", request + ACTION + "#" + FINAL, 1, 0),
    ]
    cases, positions = [], []
    offset = 0
    for tag, rule, head, tail in rules:
        count = re.compile(rule.replace(r"\z", r"\Z")).groups
        if sorted(x for x in [head, tail] if x) != list(range(1, count+1)):
            raise ValueError(f"Unassigned predicate capture for {tag}")
        cases.append(rule)
        positions.append([offset+head, offset+tail if tail else 0, tag])
        offset += count
    return {
        "clause": "(?:" + "|".join(cases) + ")",
        # Parse a quoted or hypothetical predicate only to veto it.
        "indirect": START + (r"(?:你(?:真|也|怎么|竟然|居然)?敢(?:不敢)?|你凭什么|谁让你"
                             r"|我(?:只是|就是|不过)(?:在)?问(?:问)?"
                             r"|我(?:刚才|就|刚)?问(?:了)?(?:他|她|他们|她们|别人)"
                             r"|我(?:只是)?想知道|(?:别人|他|她|他们|她们)(?:刚才|刚|又)?(?:让你|要你|问你))"
                             r"(?:能不能|能否|可不可以|是否能)?([^.!?]{1,52})[.!?]{0,3}\z"),
        "measure": (r"\A([一-鿿]{1,2}?)(?:一下|一点儿?|下(?=[一-鿿])|一?" + UNIT + r")([一-鿿]{0,6})\z"),
        "repeat": r"\A([一-鿿])一?\1([一-鿿]{0,6})\z",
        "contract": r"\A([一-鿿])(" + UNIT + r")([一-鿿]{0,6})\z",
        "nominal": r"\A(?:做|作)(?:一?[个次遍])([一-鿿]{2,4})\z",
        "risk": r"[不没未莫别勿甭禁若吗么否或等撤缓停问说]|取消|算了|作废|待会|以后|改天|假如|之前|已经|刚才",
    }, positions


def install(files, cs, gd, replace, component):
    expr, layout = patterns()
    specs, regexes = [], []
    for name, rule in expr.items():
        literal = json.dumps(rule.translate(str.maketrans({"#": "\ue001", "~": "\ue002"})), ensure_ascii=False)
        specs.append(f'            internal static readonly LiteralGuard {name.title()} = new LiteralGuard({literal}, 40, "");')
        regexes.append(f"static var _aspect_{name} := RegEx.create_from_string({literal})")
    positions = ",\n".join(f'                ({a}, {b}, "{k}")' for a, b, k in layout)
    source = (HERE/"Aspect.cs").read_text("utf8").replace("// EXPRESSIONS", "\n".join(specs))
    files[cs+"Aspect.cs"] = source.replace("// POSITIONS", positions).encode()
    appendix = (HERE/"aspect.gd.inc").read_text("utf8").replace("# POSITIONS", json.dumps(layout))
    files[gd+"speech_reader.gd"] += ("\n\n" + "\n".join(regexes) + "\n\n" + appendix).encode()
    key = '            if (n == 1 && a == 0 && offered != "")\n            {\n                var subtype'
    replace(files, cs+"ClauseReading.cs", key, """            var aspect = ReadAspect(u, text, frame, tick, offered, subject, reply);
            if (aspect != null) return aspect;
""" + key)
    key = '\tif n == 1 and a == 0 and offered != "":\n\t\tvar subtype'
    replace(files, gd+"speech_reader.gd", key,
            "\tvar aspect := _read_aspect(u, text, frame, tick, offered, subject, reply, scene)\n"
            "\tif not aspect.is_empty():\n\t\treturn aspect\n" + key)
