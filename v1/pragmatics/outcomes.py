"""Resolve the requested result of a repeated sequence or a listening choice.

An interval traversed once, a single restart, and an indefinite cycle are
different operations. The strings below are public aliases, never verb IDs.
A positive requires two independent forms owned by the same operation.
"""
import json
from pathlib import Path


# The two halves of each pair are distinct pieces of evidence. A controller
# called "reverse" alone may only change gears. "Repeat" alone may play once.
WITNESSES = {
    "cycle": (
        "loop|play in a loop|keep looping|set to loop|循环|循环播放|循环播|设成循环|一直循环",
        "repeat|play over and over|play on repeat|put on repeat|反复播|反复播放|重复播放|反复运行",
    ),
    "back": (
        "reverse|play in reverse|run in reverse|倒放|倒播|反放|倒序|倒序播放",
        "play backwards|run backwards|play backward|run backward|read backwards|go backwards"
        "|倒着放|倒着播|反向播放|反向播|反向运行|反向读取",
    ),
    "quiet": (
        "mute|silence|静音|消音",
        "cut the audio|cut the sound|kill the sound|turn the sound off|switch off the sound"
        "|关声|关声音|关掉声音|关闭声音|关闭音频|关掉音频",
    ),
    "alone": (
        "solo|listen in isolation|独听|独奏|单听|单轨试听",
        "play only|let me hear only|let me hear just|audition alone|只听|单独听|单独播|单独播放",
    ),
}


def patterns(g):
    # Full-turn grammars. An addressee can precede a request, an arbitrary
    # subject, condition, quotation or second object cannot.
    obj = g.EN_ART + r"(?:little )?#"
    cn = r"#(?:的#)?(?:[这那](?:段|条|轨|个|组|套))?"
    ask = r"(?:(?:麻烦你?|请你?|你|帮我|给我|就|先){0,3})"
    zh = g.START + ask
    cn_end = r"(?:吧|一下|一遍|一次|就好|就行)?(?:,?(?:行吗|好吗|可以吗|好不好))?[.?! ]{0,3}\z"
    en = g.START + r"(?:(?:please|just|can you|could you|would you|will you|let's|go ahead and) ){0,2}"
    en_end = r"(?:,? (?:please|thanks|for me|now|instead)){0,2}(?:,? (?:would you|will you|ok|okay))?[.?! ]{0,3}\z"
    done = r"(?:every time|each time|whenever) (?:it|they) (?:ends?|finishes|finish|runs? out|reaches? the end)"
    again = (r"(?:(?:start|begin) (?:itself |themselves )?over|(?:start|begin|pick up) again|"
             r"go back to the (?:beginning|start)|restart(?: itself| themselves)?)")
    cycle = (r"(?:keep " + obj + r" (?:going|running|playing) (?:round and round|around and around|over and over)"
             r"|(?:make |have |get )" + obj + " (?:to )?" + again + " " + done +
             r"|" + obj + r" should " + again + " " + done + r"[.!;,] (?:set that up|do that|make that happen)(?: now)?)")
    motion = r"(?:播(?:放)?|放|演|跑|走|读|念|过|执行|运行)"
    rotate = (
        r"(?:(?:接|连|串|绕)成(?:一个|个|一)?圈,?(?:" + motion + r")?到(?:最?后|尾|结尾|最后一步|终点)就?再?(?:自动)?从头(?:再)?(?:来|开始|继续|重来)"
        r"|每(?:次|回|一遍|遍)" + motion + r"(?:完|到头|到底|到最后|到终点),?就?(?:自动)?(?:从头|从起点)(?:再|重新)?(?:来|开始|" + motion + r")"
        r"|(?:从头到尾)?一遍接(?:着)?一遍地?" + motion + r"(?:下去|起来))"
    )
    reverse = (
        r"(?:from (?:the )?(?:end|finish|last|ending|last step) (?:back )?to (?:the )?"
        r"(?:start|beginning|first|first step)|(?:in )?last to first)"
    )
    start = r"(?:最后(?:一个|一)?(?:音|步|格|帧|行|节|段|句|个|点)|末尾|结尾|尾巴|终点|尾|最后)"
    backward = (r"从" + start + r"(?:往|向|朝)(?:(?:最?开头|起点|开始|第一步|第一帧|头)" + motion +
                r"|前" + motion + r"(?:到头|到开头|到起点))")
    quiet = r"(?:(?:一点|一点儿)?声(?:音)?(?:也|都)(?:没有|不出|别出)|(?:不发|不出)一点声(?:音)?)"
    only = r"(?:其他|别|其余)(?:的|声|声音|的声音)(?:都|全)?(?:不要|别)(?:带进来|出声|让(?:我)?听到|放出来)"
    return {
        "outcome_hint": g.Presence(
            "往|每次|每回|一遍|接成|连成|串成|绕成|声|单听|向|朝|每遍| to first| to the first| to start| to the start"
            "| to the beginning| to beginning|round and round|around and around|over and over|every time|each time|whenever"
            "| silent| quiet| mix|nothing else"
        ),
        "outcome_cycle": (
            "(?:" + en + cycle + en_end + "|" + zh + r"(?:把|让)?" + cn + r"[, ]?" + ask +
            r"(?:别(?:光|只)(?:响|" + motion + r")一遍," + ask + r")?" + rotate + cn_end + ")"
        ),
        # This describes a duration starting now. All other deferred phrases
        # remain subject to the original waiting rule.
        "outcome_duration": en + r"keep " + obj + r" (?:going|running|playing) (?:round and round|around and around|over and over)"
                            r" until i (?:say otherwise|tell you otherwise|tell you to stop)" + en_end,
        "outcome_back": (
            "(?:" + en + r"(?:run|take|play|read|follow|trace|go through|step through|walk|walk through|show|perform) " +
            obj + " " + reverse + en_end + "|" + zh + r"(?:把|让|将)?" + cn + r"[, ]?" + ask + backward + cn_end + ")"
        ),
        "outcome_quiet": (
            "(?:" + en + r"(?:make|leave|keep) " + obj + r" (?:completely|totally|entirely|absolutely) (?:silent|quiet)"
            r"(?: in the mix)?" + en_end + "|" + zh + r"(?:让" + cn + "|" + cn +
            r"(?:得|要)?留着,(?:不过|但|但是|只要)" + ask + r"让它)" + quiet + cn_end + ")"
        ),
        "outcome_oppose": g.START + r"(?:don't|do not|never) @ " + obj + r"[.!;,] i want it (?:completely|totally|absolutely) (?:quiet|silent) in the mix" + en_end,
        "outcome_alone": (
            "(?:" + en + r"(?:let me hear (?:just|only) " + obj + r" and nothing else"
            r"|give " + obj + r" the whole mix to (?:itself|themselves)(?: for a (?:second|moment|minute))?)" + en_end +
            "|" + zh + r"(?:让我只听到|只给我听|(?:耳机里|耳机中|音箱里|音响里)只留)" + cn + r"[, ]?" + only + cn_end + ")"
        ),
    }


def sources():
    rows = {}
    for index, pair in enumerate(WITNESSES.values()):
        for side, aliases in enumerate(pair):
            for term in aliases.split("|"):
                if not term or term in rows:
                    raise ValueError("Overlapping effect aliases")
                rows[term] = 1 << (2 * index + side)
    root = Path(__file__).resolve().parent
    cs = (root / "Outcome.cs.inc").read_text("utf8")
    gd = (root / "outcome.gd.inc").read_text("utf8")
    cs = cs.replace("// ALIASES", "\n".join(
        '                { ' + json.dumps(k,ensure_ascii=False) + f', {bit} }},' for k, bit in rows.items()))
    gd = gd.replace("# ALIASES", json.dumps(rows,ensure_ascii=False,indent="\t"))
    for i, name in enumerate(WITNESSES):
        cs = cs.replace("$" + name, str(3 << (2 * i)))
        gd = gd.replace("$" + name, str(3 << (2 * i)))
    return cs, gd
