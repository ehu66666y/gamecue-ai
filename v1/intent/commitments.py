"""Differences between an instruction, its prerequisites, and a recording.

Conditions are cues to withhold the pending effect. They do not schedule a
future callback. The host needs a new observation and a fresh player turn.
"""
PUNCT = r"[\s,.!?:;—…-]{1,6}"
DONE = r"[ .,!;…]{0,5}\z"
LIMIT = r"[^,;.!?@#]{0,16}"

RETRACT = (
    r"(?:(?:^|[ ,.;!…—])(?:唉|哎|诶|啊|哦|呃|欸|算了|我想想|还是|我看|那就|那|先|嗯|不不){0,3}"
    r"(?:(?:不用了|不需要了|算了|别了|不要了|不用啦|不必了|作废|住手|停手|不弄了|不做了|不去了){1,4}"
    r"|(?:不|先不|暂时不)(?:@|[\u3400-\u9fff]{1,3})了)"
    r"[,;.! ]*(?:就|先|还是|给我)?(?:留|放|搁|就放|保持|留在|放在|先留|先放|保留)"
    r"(?:原地|原样|现状|整[\u3400-\u9fff]|这里|这儿|那儿|在这儿|在那儿|那里|这边|在这里|在原地|着|着吧|在那)"
    r"(?:就好|就行|先|吧|啊|哈|啦)?"
    r"|(?:^|[ ,.;!…—])(?:wait,? |actually,? |no,? |oh,? )?"
    r"(?:forget it|never ?mind|scratch (?:it|that)|cancel (?:it|that)|call (?:it|that) off|drop that|forget (?:that|the request))"
    r"[,.;! ]+(?:(?:it(?:'s| is)|we(?:'re| are)|i(?:'m| am)|that(?:'s| is)|they(?:'re| are)|there(?:'s| is)) "
    r"[^@#,.;!?]{1,28}[,.!;] )?(?:no|skip|forget|no need (?:to|for)|don't|do not) (?:the )?@(?: (?:it|that|it now|please))?)" + DONE
)
NARRATED = (
    r"\A(?:~[, ]+)?(?:[^\"'“‘「『@#]{0,54} )?"
    r"(?:(?:you (?:can|could|might) |i (?:can|could|did) )?(?:hear|heard|see|saw|watch|watched|catch|caught) "
    r"(?:me|him|her|you|them|us|someone|a person) (?:go|say|saying|ask|asking|shout|yell|call out|yelling)"
    r"|(?:the |my |our |that |this )?(?:tape|replay|clip|recording|video|subtitles?|line|screen|message|history|log|sign) "
    r"(?:says|said|reads|read|shows|plays|contains|was|had))[, :]+"
    r"(?:'[^']{1,126}'|“[^”]{1,126}”|\"[^\"]{1,126}\"|‘[^’]{1,126}’|'[^']{1,64}'[a-z]+[^']{0,61}')" + DONE
)
# A time relation must scope over a prospective predicate, not a
# narration about a state that is already true.
FUTURE = (
    r"(?:(?:等到|得等|需要等|等着|等|要等|只要|先等|必须等|能等)" + LIMIT +
    r"(?:之后|过后|以后|了|好|完|到|时|再说|才)(?:[, ]?(?:我|你|你们|大家))?[, ]?(?:再|才能|才可以|才准|才许|才让|才要|才可)"
    r"|(?:了|完|到了|结束|走后|回来|过后|过来|之后|以后|之前)(?:我|你|你们|我们)?(?:才允许|才能|才可以|才准|才许|才让|才可|再(?!说))"
    r"|(?:只有|得先|必须|得要|要先|先得)[^,.!?;@]{1,14}(?:才能|才可以|才准|才许|才可))"
    r"[\u3400-\u9fff#]{0,12}@"
)
INTERRUPTED = (
    r"\A(?:~[, ]?)?@[\u3400-\u9fff]{0,5}[ ,.]+(?:喂|呃|诶|欸|啊|哎|等等|喂喂|喂你好){1,3}"
    r"[ ,.?]*(?:听得到|听得见|听到|听清|在|有声音|能听见|能听到|能听清|能看到)(?:了吗|了没|吗|没有|没)"
    r"[ ,.?]+(?:好[, ]?|那就|请|麻烦|帮我)?(?:把#@|@#)(?:吧|下|一下)?" + DONE
)
RESUME = (
    r"(?:\A(?:~[, ]?)?(?:把)?#(?:电源|开关|插头|接口|盖子|阀门|按钮|那边|这边|上面|那块|那里)?@"
    r"(?:了|吧|下|一下|啊|哦){0,2}[,;.! ]+[\u3400-\u9fff]{1,6}"
    r"(?:停|好|到|开|关|结束|清空|让开|完成|亮|灭|通|齐|松开|准备好|放好|撤走|冷却|断开)了[,;.! ]+"
    r"(?:现在|已经|这下|你|那就|就|直接)?(?:可以|能|赶紧|请)@(?:了|吧|啊)?"
    r"|\A(?:~[, ]+)?(?:could you |please |just )?@ (?:the |that |my )?#[.!;,] "
    r"(?:hang on|hold on|wait|a moment|one second|actually)[,!. ]+"
    r"(?:is|are|was|were) (?:the |that |this |it )?[a-z ]{1,24}(?:on|off|ready|clear|working|back|there|here|open|free|safe)\? "
    r"(?:yes|yeah|yup|yep|okay|ok|sure|right)[,!. ]+(?:just |please |go ahead and )?@ (?:it|them|that|this)"
    r"(?: now| please| this time| again)?)" + DONE
)


def patterns(g, f):
    return {
        "retract": RETRACT, "narrated": NARRATED, "future": FUTURE,
        "resume": RESUME, "interrupted": INTERRUPTED,
        "switch_op": (g.START + r"(?:等下|改一下|改主意了|改下|改口|换一下|换下|先等一下|等等|不对|不是)[,;.! ]+"
                      r"(?:先|还是|就)?(?:别|不用|不要|不必)@(?:了)?[,;.! ]+"
                      r"(?:改为|改成|换成|只|就|给|让|把|帮|替|直接|麻烦|帮我){0,3}(?:它|它们|(?:这|那)" + f.UNIT +
                      r")@(?:一下|一次|一下子|点|了)?(?:就行|就好|吧|好了|就够了)?" + f.END),
        "subtype": g.START + r"(?:the |that |this )?#" + PUNCT + r"(?:the |that |i mean the )"
                    r"([a-z]{2,16}(?: [a-z]{2,16})?) one(?: please| first| instead)?" + f.EN_END,
        "supplement": (g.START + f.EN_PREFIX + r"(?:put|get|place|set) " + g.EN_ART + r"# "
                       r"((?:on|in|into|onto|under) (?:a|the|an) [a-z]{2,18})"
                       r"[.!;,] (?:okay|go on|go ahead|yeah|yes|yep)[,.! ]+"
                       r"(?:there's room|there is room|it's fine|it's ready|the way is clear|it fits|we have room)"
                       + f.EN_END)
    }
