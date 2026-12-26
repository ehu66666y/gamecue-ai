"""Whole-turn readings in which a second clause modifies the first.

All lexical authority still comes from the game's live observations. The
grammar consumes *entire* turns, including discourse after the final noun.
An arbitrary suffix is never sufficient to discard a stop or a condition.
"""

UNIT = "[幅箱瓶册包筐缸局团辆根架个盏盘份卷本辆件只桶头张把棵袋块艘台件盅位盆盏杯支束对双排片条间朵套座]"
PREF = r"(?:(?:好吧?|嗯|哦|那就|好嘞|诶|对|行|麻烦你?|那|喂)[, ]?){0,2}"
PERFORM = r"(?:(?:帮我|帮忙|先|给我|现在|赶快|替我|请你?|麻烦你?|劳驾|快|顺便|还得|只要|那就|你|直接|再)){0,3}"
END = r"(?:,?(?:谢谢你?|拜托了?|~|辛苦了|麻烦了))?[ .!…]{0,4}\z"
MEASURE = f"(?:这|那|同一){UNIT}"
COURTESY = r"(?:吧|啊|哦|嘛|呀|哈|呢)?"
CAUTION = (
    r"[,;.!] *(?:千万|当心|小心|尽量|可|注意|要小心|记得)?(?:别|不要)"
    r"(?:(?:碰|吓|惊|伤|摔|撞|踢|烫|划|弄|捏|夹|扯|压|勾|放|抓|蹭|打|沾|洒|滑|踩)"
    r"(?:着|倒|到|坏|破|歪|脏|湿|花|烂|翻|弯|碎|疼|丢|乱|灰|水|油|土|漏|断|扁|落|掉)"
    r"(?:它们?|他|她|我|别人|孩子|手|人)?"
    r"|(?:把|让)(?:它们?|他|她|这|那|[\u3400-\u9fff]{1,2})(?:弄|放|撞|摔|碰|吓|划|磨|拉|挤|压|打)"
    r"(?:碎|跑|坏|裂|伤|疼|丢|乱|翻|开|歪|漏|掉|弯)"
    r"|(?:走|跑|飞|离|绕)(?:得)?太?远|(?:留|剩)(?:壳|渣|底|印|缝|尾巴|痕迹|残渣)"
    r"|(?:放|搁|扔|丢|留)在?(?:地上|路上|门口|水里|那儿|外面|外头|这儿|这里|那里))"
    r"(?:了|啦|啊|哦|呀)?"
)
# Narrative context may justify an immediately requested action. An
# unresolved condition ("if she asks") or delayed cue never matches.
ZH_REASON = (
    r"[,;.!] *(?:(?:开头|刚才|前面|最早|开场|中间|开始|最后)(?:的)?(?:那段|那一段|那点|那里|那会儿)?"
    r"我(?:又|都|才|还|刚|可)?没(?:听懂|看懂|听清|赶上|跟上|看见|看清|听见|注意到)"
    r"|我(?:还)?(?:担心|怕)(?:回头|待会儿|过会儿|以后|晚点|再也)?(?:找不到|看不到|看不清|弄丢|记不住|认不出|忘了|忘记|丢了)(?:它|它们)?"
    r"|(?:等会儿|以后|待会儿|一会儿|回头|晚点)(?:我们|我)?还(?:要|得|会)(?:回来|用|看|找|需要用|过来|再来)"
    r"|我(?:已经|刚|刚刚|好不容易)?(?:拿到|找到|抢到|买到)(?:了)?(?:前排|位置|好位置|票|座位|机会))"
    r"(?:了|呢|啊|嘛)?"
)
EN_UNCLEAR = (
    r"[.!?;,] *(?:i )?(?:can't|cannot|couldn't|can barely|can hardly|don't know how to)"
    r" (?:make out|see|read|tell|remember|recognize|distinguish) (?:the |which |what |its |their )?"
    r"(?:[a-z]+ ){0,3}(?:name|label|lettering|kind|number|color|colour|one|version|writing|tag|side|type|marking)"
    r"(?: (?:that|it|this) is)?"
)
# Keep punctuation out of variable spans. Only references inside a
# title count as noun wrappers. Quotes around an action stay inert.
TITLE = r"(?:《#》|〈#〉)"
ADDED = r"(?:一下|一遍|一次|一场|一份|下|好|去|出来|起来|掉|到头|一回|点)?"
EN_PREFIX = r"(?:(?:please|now|just|go ahead and|let's|could you|would you|could we|can we|can you|will you|time to) ){0,2}"
EN_END = r"(?:,? (?:please|thanks|thank you|~))?[ .!…]{0,5}\z"


def patterns(g):
    en = EN_PREFIX + r"@ (?:of |up |on |out )?" + g.EN_ART + r"#(?: for me)?"
    zn = r"(?:那|这)?" + UNIT + "?"
    pair = r"(?:(?:把|将|给)?" + zn + r"#(?:整" + UNIT + r"都?|那" + UNIT + r"|都|先|帮我|给我|麻烦你?|就|一下|,){0,3}@" + ADDED + r"|@" + ADDED + zn + "#)"
    title_pair = (r"(?:(?:把|给|将)?" + TITLE + r"(?:帮我|给我|麻烦你?|先|就|,){0,2}@@?" + ADDED +
                  r"|(?:点|先|试着|再)?@" + ADDED + TITLE + ")")
    part = r"(?:[a-z]{2,18} )?"
    # Suppress unresolved title fragments, even where a short homonym
    # happens to be present. Nothing inside quotes becomes an action.
    fuzzy = (r"(?:@(?:一下)?(?:书名|题目|片名|名字|标题|名称|牌子)(?:里|上|中)?(?:有|写着|带)"
             r"[“「‘][^@,.!?;”」’]{1,20}[”」’]的(?:那|这)" + UNIT +
             r"|" + EN_PREFIX + r"@ (?:the |that )?" + part + r"[a-z]{2,18} (?:with|containing) "
             r"[“‘][^@,.!?;”’]{1,32}[”’] (?:in|on) (?:its|the) (?:title|name|label|cover|tag)"
             r"(?:[.!] (?:that's|that is|it's) all i (?:remember|know|have))?)")
    zh_base = g.START + PREF + PERFORM
    en_lead = g.START + r"(?:(?:hey|also|oh|okay|ok|well|and|oh, and|oh and|right)[,.! ]{1,3})?"
    pair_reason = (
        r"(?:" + zh_base + pair + COURTESY + "(?:" + CAUTION + "|" + ZH_REASON + ")" + END +
        r"|" + zh_base + r"(?:走|出发|离开|回去|我们走|你走|我走)(?:之)?前(?:记得|记着|麻烦|顺手|顺便)" + pair + COURTESY + END +
        r"|" + en_lead + en +
        r"(?: (?:in case (?:the |this |it |that |our )?(?:[a-z]{2,14} )?(?:breaks|goes|gets|snaps|fails|falls|comes|runs|wears|blows|starts|turns|happens|rains)"
        r"(?: (?:again|out|down|off|over|away|bad|cold|back)){0,2}"
        r"|before (?:the |our |my |your )?[a-z]{2,18} (?:starts?|opens?|close[sd]?|ends?|arrives?|comes?|turns?|leaves?))"
        r"|[.!?] (?:my |our |your )?[a-z]{2,14}(?:'s| has| have| had) never (?:seen|heard|tried|done|used|had|touched|tasted|read) (?:it|this|that)(?: before)?)"
        + EN_END + ")"
    )
    repair = (
        r"(?:" + g.START + r"(?:(?:刚刚?|刚才|前面|之前)(?:我)?(?:说|指|选|要|挑)的)#(?:不对|错了)[,!.]"
        r"(?:我(?:说|选|指|要|挑)的|(?:掉|裂|脏|没了|破|坏|湿|丢|碎|断|坏掉|歪|倒|漏|开|散|落|掉下去|没电)了?的)(?:才)?是#[,.!]"
        r"(?:帮我|先|就|快|给我)?@(?:它|它们|那个|这个|那" + UNIT + r")" + ADDED + COURTESY + END +
        r"|" + g.START + r"#(?:先)?(?:别|不要|不用)@(?:了)?[,!.](?:我|你|他|她|[\u3400-\u9fff]{2,3})(?:选|指|说|要|挑)的是#[,.!]"
        r"(?:请|就|给我|先)?@(?:它|那个|这个|那" + UNIT + r")" + ADDED + COURTESY + END +
        r"|" + g.START + en + g.SEP + g.EN_REPAIR + g.SEP + r"(?:the |that |this |my )?[a-z]{2,20} (?:is|was) (?:on|in|at|from|coming from|with|under|by) "
        + g.EN_ART + r"#[.,!] (?:please |just )?@ (?:that|this|that one|it)(?: instead)?" + EN_END + ")"
    )
    reference = (
        r"(?:" + g.START + r"(?:纠正|更正|改正|澄清|改|换)(?:一下|下|个)[,.!](?:我是指|我指|我说的是|我想说|我要的是|应该是|换成)(?:的是|的)?#"
        + COURTESY + END + r"|" + g.START + r"(?:(?:wrong|incorrect) [a-z]{2,18}|my bad|my mistake|sorry|whoops|oops|correction|no)" +
        g.SEP + r"i (?:mean|meant|wanted|was referring to|was talking about) " + g.EN_ART + r"#(?: instead)?" + EN_END + ")"
    )
    same = (
        r"(?:" + g.START + r"(?:还是)?(?:同一|同样那|刚才那|上面那|刚刚那)" + UNIT + r"[, ]?(?:改成|换成|这次|改为|还是|重新|改|先|只要)@"
        + ADDED + COURTESY + "(?:" + CAUTION + ")?" + END +
        r"|" + g.START + r"(?:距离|现在|感觉|看起来|有点)?(?:太远|太近|太高|太重|太大|太小|太危险|太麻烦|不够近|够不着|碰不着|来不及)了?[,;.!]"
        r"(?:那|还是|不如|干脆|就|只|先|只要){1,3}(?:给|把|对)?(?:它|它们|那个|这个)@" + ADDED + COURTESY + END +
        r"|" + g.START + EN_PREFIX + r"@ (?:it|them|that one)(?: (?:up|down|off|on|back|out|away|over))?"
        r"(?: for now| this time| first| instead)" + EN_END + ")"
    )
    return {
        "uncertain": "(?:" + g.START + fuzzy + r"[.! ]{0,3}\z|" + g.START + en + EN_UNCLEAR + EN_END + ")",
        "title": zh_base + r"(?:今天|今晚|现在|这次|这一回|这一场)?(?:就|先|再)?" + title_pair +
                 COURTESY + "(?:" + ZH_REASON + "|" + CAUTION + ")?" + END,
        "purpose": pair_reason,
        "precaution": zh_base + zn + "#" + COURTESY + CAUTION + END,
        "part": g.START + r"(?:the )?#'s [a-z]{2,14}(?: first| next)(?: if you can| please)" + EN_END,
        "corrected": repair,
        "explicit": (g.START + r"(?:(?:please )?(?:cancel|forget|drop|scratch|stop|skip|discard|ignore) "
                     r"(?:the |my |that |this |that last |the previous |the old |my last )?(?:job|one|task|request|order|command|action|plan|idea|operation|instruction|move)"
                     r"(?:,? and |[.!;,] )(?:then |instead )?" + en + r" instead)" + EN_END),
        "redirect": reference,
        "topic": same,
        "new_op": (g.START + en + g.SEP + g.EN_REPAIR + g.SEP +
                   r"(?:(?:leave|keep) (?:its |the |that |their )?[a-z]{2,18} (?:alone|as is|unchanged|intact)(?:,? and |[.!;,] )"
                   r"|(?:the |its |my )?(?:label|tag|sign|screen|scale|box|note|display|timer|meter|ticket|counter) "
                   r"(?:says|reads|shows) (?:a |one |two |an |only |[0-9]+ )?[a-z]{2,18}[.!;,] )" +
                   EN_PREFIX + r"@ (?:it|them|that|this)(?: instead)?" + EN_END),
        "attribute": (g.START + r"(?:你|您)?(?:方便|能不能|能帮我|可以|请|能|帮忙)(?:帮我)?把#(?:上面?|里面?|表面)的"
                      r"@(?:痕|印|迹|缝|口|花|线|孔|纹|纹路|边|层|块|点)@(?:平|掉|好|干净|开|起来|回去|完整|一下)"
                      r"(?:吗|不|行吗|吧)?[?!.]{0,3}\z"),
    }
