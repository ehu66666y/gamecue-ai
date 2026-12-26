"""A quoted command cannot act on its own.

A restart needs a complete source attribution, a balanced quote, a break
and a new addressee or first-person request. No prefix search or stripping
punctuation around an untrusted suffix. This is a proof on the masked text.
"""


def patterns(g):
    quote = "(?:" + "|".join(
        left + r'[^"“”「」『』《》\x60]{1,84}' + right
        for left, right in ('""', '“”', '「」', '『』')
    ) + ")"
    separator = r"[,!;.]{1,3} ?"
    fresh = r"(?:[.!;…—]{1,3} ?| |(?<=[”」』\x22])(?=~|我|现在|麻烦|请))"
    en = r"(?:please |just |you |now |go ahead and ){0,2}@ " + g.EN_ART + r"#(?: for me| now| please| this time)?"
    zh = r"(?:你|麻烦你?|帮我|给我|现在|请|先|就|来|快|直接){0,4}(?:(?:给|把|替|对)?#@|@#)(?:吧|一下|就行|好了)?"
    directive = (
        r"(?:~" + separator + en
        + r"|(?:~" + separator + r")?(?:my (?:actual |real |new |own )?(?:request|order|instruction) is (?:for you )?to |"
        r"what i (?:actually |really )?want you to do (?:(?:right )?now )?is (?:to )?|"
        r"i (?:actually |really |now )?(?:want|need|am asking) you to )" + en + r"(?:,? ~)?"
        r"|(?:~" + separator + r"(?:我(?:这边|现在)?(?:想要|需要|要|想让|请)你)?" + zh
        + r"|我(?:这边|现在|实际|真正)?(?:想要|需要|要|想让|请|想请)你" + zh + r"))"
    )
    source_en = (
        r"(?:(?:(?:a|that|this|the|my|your|their|our) )?(?:(?:old|previous|first|last|new|original|second|other) )?"
        r"(?:sign|text|note|board|notice|log|paper|script|screen|card|checklist|list|sheet|message|label|poster|"
        r"book|manual|guide|recording|speaker|loudspeaker|radio|announcement|letter|instructions?|subtitles?)"
        r" (?:says?|said|reads?|shows?|starts? with|told me to|used to say|is showing|starts? by saying)"
        r"|(?:he|she|they|[a-z]{2,18}) (?:just )?(?:said|wrote|called out|shouted|yelled|asked|suggested|was saying)"
        r"|(?:that's|that is|this is) [a-z]{2,18}'s (?:writing|handwriting|note|message|line) where it says)"
        r"[,.:]? ?"
    )
    writing = r"(?:墙|纸条|纸|牌子?|信|本子|便签|标签|留言|笔记|台词|公告|字幕|剧本|记录|黑板|屏幕|提示|喇叭|广播|对讲机|收音机|频道)"
    source_zh = (
        r"(?:(?:那个|这个|刚才|刚刚|之前|刚|旧的|原来|上次|那张|这张){0,2}"
        + writing + r"(?:里面?|上面?|那边|中)?(?:写|念|放|喊|显示|说|印|刻|播|读|标)(?:着|的是|的|了)?"
        r"|(?:他|她|他们|她们|[老小阿][\u3400-\u9fff]{1,3})(?:刚才|刚刚|刚|之前)?(?:说|喊|念|写)(?:的|的是|了句|了一句|了)?)[,:]?"
    )
    after = (
        r"(?:这|那)?(?:是|只是|才是)(?:"
        r"(?:[他她]们?|[老小阿][\u3400-\u9fff]{1,3}|上一班|前一班|上个班|别人|前任|上一组|上一位)"
        r"(?:留下?|写下?|说|发|刻|印|贴|喊)的(?:字|话|内容|命令|要求|消息|留言|信息|便条|纸条|指令)?"
        r"|我(?:刚才|刚刚)?(?:在|正在|刚在|照着)?(?:读|念|复述|转述|背)" + writing
        + r"|(?:之前|昨天|那张|纸上|牌子上|屏幕上|喇叭里|他们|他|她)的(?:话|留言|要求|消息|字|命令|指令|安排|台词))"
    )
    closed = r"\A(?:(?:" + source_en + "|" + source_zh + ")" + quote + "|" + quote + after + ")" + fresh
    return {
        "quote_hint": r'["”」』]',
        "post_quote": closed + directive + r"[. !…]{0,4}\z",
        "quote_cancel": (
            g.START + r"(?:(?:我(?:说的?|刚才说的?)?|刚才|刚刚|之前|前面){1,2}(?:(?:那|这|上)一?(?:句|条)(?:话|指令|命令|请求)?)?)"
            + quote + r"(?:不算数?|作废|收回|撤回|取消)(?:了|啦|吧)?(?:[,!;.] ?(?:我|现在|请|先|还是)?"
            r"(?:撤回|取消|撤销|收回|不要执行|别执行|别做|什么也别做|什么都别做|别动)(?:它|这个|那条|吧|了)?)?"
            r"[.!… ]{0,4}\z|" + closed + r"(?:(?:no|actually|wait|sorry|please)[, ]{1,3})?"
                        r"(?:(?:cancel|withdraw|retract|forget|scratch|disregard) (?:it|that|everything|the request|my request|my order)"
                        r"|(?:i(?:'m| am) (?:withdrawing|retracting)|i (?:withdraw|retract|cancel)) (?:it|that|my request|the request)"
                        r"|stand down|stop|do not do (?:it|that)|don't do (?:it|that)"
                        r"|(?:我|现在|我要|我现在)?(?:取消|撤回|撤销|收回|作废)(?:刚才的?|之前的?|上一个|这条)?(?:请求|指令|命令|要求)?"
                        r"|停下|停|别动|不要执行|别执行|先不做了|算了)[.!… ]{0,4}\z"),
    }
