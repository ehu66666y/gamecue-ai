"""Recognize assignments, planned time and object-derived nouns in a marked turn.

Conditionals, revocations and quoted examples have precedence. The reader
does not schedule future commands. A future reference inside a visible name
is data, and an object being prepared *for* tomorrow is not a delay.
"""


def patterns(g):
    start = g.START
    end = r"[ .!…]{0,5}\z"
    sep = r"[,.;!…—]{1,3} ?"
    zh = r"(?:你|请|麻烦你?|先|快|来|帮我|现在|直接){0,4}(?:(?:给|把|替|对)?#@|@#)(?:一下|吧|就行|好了)?"
    en = r"(?:please |you |just |now |go ahead and ){0,3}@ " + g.EN_ART + r"#(?: for me| now| please)?"
    day = (r"(?:tomorrow|the day after tomorrow|tonight|later (?:on|today|tonight|this (?:week|month|evening))|"
           r"next (?:week|month|year|time|turn|round|shift|session|season|monday|tuesday|wednesday|thursday|friday|saturday|sunday)|"
           r"in (?:a|an|one|two|three|a few|[0-9]{1,3}) (?:minutes?|hours?|days?|weeks?|months?|turns?|rounds?))")
    day_zh = (r"(?:明天|明[早晚儿]|后天|大后天|下个?(?:月|周|星期|回合|季度|赛季)|改天|明年|过几天|"
              r"(?:[一两二三四五六七八九十几0-9]{1,3})(?:个?小时|分钟|天|个?回合)(?:之|以)?后)")
    # The time can attach to a noun or a subsequent use, not the action.
    # Require an explicit present command when the time leads its own clause.
    time_zh = day_zh + r"(?:早上|早晨|上午|晚上|下午|中午|傍晚|一早|[一二三四五六七八九十0-9]{1,2}点)?"
    time_en = (r"(?:" + day + r"(?: morning| afternoon| evening| night)?|"
               r"in the (?:morning|afternoon|evening)|this (?:evening|afternoon|morning))")
    event = r"(?:(?!不|别|才|再|到时|时候|等|不能|会不会|先|你|要是|如果|假如|可能|等到|能否|以后|之前|之后)[\u3400-\u9fff]){0,7}"
    usage = r"(?:要|会|需要|还要|得|就|就得|就要|就能|还得)?(?:拿来)?(?:用|带|拿|上台|上场|出场|带走|使用|出发|派上用场|上交|交付|用得上|拿走|交接|装车|送走)"
    when_zh = (r"(?:#" + time_zh + event + usage + r"|(?:[他她]们?|[小老阿][\u3400-\u9fff]{1,3})?"
               + time_zh + event + usage + r"#)")
    when_en = (
        r"(?:(?:(?:we|i|they)(?:'ll| will)? (?:need|want|use|take)|"
        r"(?:[a-z]{2,18}'s|(?:[a-z]{2,18}) (?:is|will be)) (?:using|taking|collecting|picking up|taking away|bringing)) "
        + g.EN_ART + r"# |" + g.EN_ART
        + r"# (?:goes|will go|is going|goes on|will be|is due|is needed|is going to be used|is leaving)"
        r"(?: (?!if |unless |and |after |before |until |but |not |when )[a-z]{1,15}){0,3} )" + time_en
    )
    en_tail = r"(?: for me| please)?"
    prepare = (
        start + r"(?:(?:请|先|你|帮我|现在|麻烦|就|给我){0,3}(?:(?:给|把|对|替)?"
        + time_zh + event + usage + r"的#@|@" + time_zh + event + usage + r"的#)(?:吧|一下|好了)?"
        + r"|" + when_zh + sep + r"(?:~[,!]?)?(?:你|请|麻烦你?)?(?:现在|先|赶紧|马上|这会儿|立刻|现在就|现在先)"
        r"(?:把它|帮我|替我|给我|给它|把这个|先|去|请|直接|拿去){0,3}@(?:吧|一下|好了)?"
        + r"|" + zh + sep + r"(?:好|准备|留着|留到|方便|为了|到|给|等到)?" + time_zh + event + usage + r"(?:了|的)?"
        + r"|" + en + r",? (?:so (?:it(?:'s| is| will be)|they(?:'re| are| will be)) ready|to (?:get|have) (?:it|them) ready)"
        r"(?: for (?:the |our )?(?:[a-z'-]{1,14} ){1,3}| )" + time_en
        + r"|" + when_en + sep + r"(?:please |just |you )?@ (?:it|that|them) (?:right |immediately )?now" + en_tail
        + r")" + end
    )
    # A separated particle has to rejoin to an actual alias registered in
    # the host vocabulary. Never guess a verb from the first word alone.
    particle = (start + when_en + sep + r"(?:please |just |you )?(@|[a-z]{2,22}) (?:it|that|them) "
                r"(up|down|off|on|out|over|in|away|back|around) (?:right )?now" + en_tail + end)
    # Only words that can attribute the job to another subject. The actual
    # actor's address is already a marker and cannot fill these positions.
    other = r"(?!你|您|给|把|去|来|先|直接|现在)(?:[\u3400-\u9fff]{1,5}|[a-z]{2,20})"
    return {
        "allocation_hint": g.Presence(
            r"tomorrow|tonight|later |next |in |turn to |assigned to |supposed to | so i | so we |i'll |i will |i'm going to |"
            r"明天|明早|明晚|明儿|后天|改天|明年|过几天|分钟|小时|回合|天后|天以后|天之后|轮|该|负责|安排|分工|交给|换|"
            r"做|用|当|作为|留作|我|to make |to use as |for |由",
            r"下个?(?:月|周|星期|季度|赛季)",
        ),
        # A downstream use does not defer the already complete action.
        # This exception never creates a preview on its own.
        "later_use": (
            start + time_zh + r"(?:我|我们|他们|还有|有个|需要|得|要|去|要去|要去参加|参加|还要|就要)?"
            r"(?:面试|复试|初试|开会|上课|考试|有课|演出|开场|彩排|比赛|上场|出差|出发|交货|见客|开学|开工|开业|"
            r"上台|开幕|毕业|登台|上班|排练|放假|过节|启程|要用|出门|上学|有事|拍照|训练|表演|旅行|出海|开赛)"
            + sep + r"(?:可以|可不可以|能|能不能|请|麻烦你?|帮我|给我|你先|现在|先|赶紧)(?!.*(?:等|再|明早|明天|到时|以后|才|之前|之后))"
            r"[^,.;!?]{1,48}[.!? ]{0,4}\z"
            + r"|\A(?:(?!" + day_zh + r")[^?]){1,96}" + sep
            + r"(?:到|方便|留着|等到|给)?" + time_zh
            + r"(?:才|就|得|要|还得|我们|大家|他们|有人|就得|还要|会|去|拿去|过来|来){0,3}"
            r"(?:取|穿|戴|用|穿上|带走|开场|上场|排练|彩排|比赛|演出|要用|启程|出发|领取|拿|提|来拿|来取|登台|上台|带去|用得上)(?:了|呢)?" + end
        ),
        "prepare_now": prepare,
        "prepare_particle": particle,
        "time_reference": g.Presence(
            r"明|后|下|改天|tomorrow|tonight|later |next |in |morning|evening|afternoon",
        ),
        "later_task": (
            r"(?:(?<![a-z])(?<!for )(?<!by )(?<!before )(?<!until )(?<!till )(?<!through )(?<!about )"
            + day + r"(?![a-z0-9_'])"
            + r"|(?<!为了)(?<!为)(?<!给)(?<!到)" + day_zh + r"(?!的|之前|以前|前))"
        ),
        "other_shift": (
            start + r"(?:(?:今天|这次|这回|这一轮|现在|这次的分工|这回合|这次任务)(?:是|:|,)?){0,2}"
            r"(?:(?:轮到|该由|交给|安排|换成|换|这次由|轮着|由|该)" + other
            + r"|(?:[小阿老大][\u3400-\u9fff]{1,3}|[他她]们?|(?!你|您)[\u3400-\u9fff]{1,4})(?:负责|接手|来负责|分到的任务是|的工作是))"
            r"(?:负责|去|先|来|帮忙|替我|自己){0,2}(?:(?:给|把|对|替)?#@|@#)(?:吧|了|的)?"
            r"(?:[,;.](?:我|我们|你|你们)(?:就|负责|来|会|去|只要|帮忙){1,3}[^~@#,.!?;]{1,32})?" + end
            + r"|" + start + r"(?:(?:now|today|this time|this round|this shift)[, ]{1,2})?"
            r"(?:(?:it's |it is )?(?:[a-z]{2,20}'s|my|your teammate's|his|her|their|our) turn to "
            r"|(?!(?:you|we) )[a-z]{2,20} (?:is|was|has been) (?:assigned|supposed) to )"
            r"@ " + g.EN_ART + r"#(?:[,.;] (?:and |while )?i(?:'ll| will| am) [^@#~,.!?;]{1,45})?" + end
        ),
        "speaker_plan": (
            start + r"(?:(?:i'll|we'll|i will|we will|i'm going to|we're going to) (?:just |go |also )?"
            r"@ " + g.EN_ART + r"#(?: (?:on (?:my|our|the) way(?: [a-z]+){0,3}|myself|ourselves|later|afterwards|this time))?"
            r"|[^#~@,.;!?]{1,48} so (?:i|we) (?:can|could|will) @ " + g.EN_ART + r"#)" + end
            + r"|" + start + r"我(?:们)?(?:准备|要去|要自己|会|打算|想要|想去|正准备)"
            r"(?:一会儿?|等下|亲自|去|来|顺路|自己|顺便){0,3}(?:把#@|给#@|@#)(?:了|一下|一遍)?" + end
        ),
        # A complete imperative followed by a purpose noun with a possessive
        # determiner. Never attach that noun's verb stem to the earlier item.
        "purpose_noun": (
            start + zh + sep + r"(?:给我|拿来|用来|留着|好拿去)?(?:做|作|用作|当作|当|当做|当成|留作|作为|用在)"
            r"(?:这次|这个月|今年|今天|今日|本周|这周|本次|本轮|明天|我们的|我的|你们的?)的?@"
            r"(?:用)?(?:单|单子|表|表格|墙|板|牌|页|簿|记录|册|名册|材料|凭证|凭据|证明|证书|照片|图片|海报|样本|数据|示例|日志|清单|档案|文件|文档|报告|手册|纪念)(?:用|吧|就行)?" + end
            + r"|" + start + en + r"[, ]{1,2}(?:to make |to use as |for )(?:a |the |our |today's |this week's |my |your )"
            r"@ (?:record|sheet|list|report|board|log|poster|card|album|certificate|file|document|form|photo|book|example|sample)" + end
        ),
    }
