"""Conservative discourse transitions across a sentence boundary.

Each proof consumes the *entire* marked turn. Neither a substring of a
quotation nor an isolated affirmative is an engine confirmation. The
binding side separately checks current visibility and offered operands.
"""


def patterns(g):
    begin = g.START
    end = r"[.!… ]{0,5}\z"
    split = r"[,.;!…—]{1,5} ?"
    hard = r"[.;!…—]{1,4} ?"
    yes = r"(?:对|没错|好|好的|是的|嗯|行|就这样|没问题|可以|就这么定了|是这个意思)"
    carry = (r"(?:按|照|就照|照着|按照|就按)(?:我|我们)?(?:刚才|刚刚|之前|前面|原来|上一个|上一条|上条|上次|刚才那个|原先|原定)"
             r"(?:我)?(?:说的|讲的|说的那个|那样|的|那个)?(?:请求|指令|计划|要求|安排|意思|方案|选择|命令|决定)?"
             r"(?:来|做|办|干|继续|执行|接着做|进行|行动|去办|去做)(?:吧|就行|好了)?")
    retain = (
        begin + r"(?:(?:" + yes
        + r"|(?:我)?(?:不是|并不是|没|没有|可没|没说)(?:说|让你|叫你|要你|说要|要|想让你|要让你)?"
        r"(?:改|改动|换|停|停下|取消|撤销|撤回|改变主意|改主意|变化|变)(?:啊|的意思|过|呀|呢)?|不改了|不用改|不用换|没有变化)"
        + split + r")?(?:还是|直接|现在|那就|那|就)?(?:" + carry + r"|继续原计划|原计划继续|按原计划(?:继续|办|来|执行|进行))" + end
        + r"|" + begin + r"(?:(?:yes|yeah|yep|right|ok|okay|exactly|that's (?:right|correct|it)|"
        r"you(?:'ve)? got (?:that|it)(?: right)?|that's (?:still )?(?:exactly )?what i (?:want|meant)|"
        r"no changes?|no change of plan|i haven't changed my mind)" + split + r")?"
        r"(?:(?:please |just |you can |let's )?(?:go ahead|carry on|proceed|continue|keep going|do it)"
        r"(?: (?:with (?:it|that|that one|that plan|the plan|what i said|the original (?:plan|request|order))|"
        r"as (?:planned|requested|discussed|i said|agreed)|on that one|according to plan))?|"
        r"(?:(?:let's |please )?(?:stick to|go with|follow) (?:the|our|my) (?:original |previous )?(?:plan|request|order))"
        r"|(?:do|carry out) (?:exactly )?what i (?:just |already )?(?:asked|requested|said)(?: you(?: to)?)?)"
        r"(?:,? please)?" + end
    )
    # A named set must include the previously selected subject. An
    # unspecified 'other' depends on the entire current observation.
    alternative = (
        begin + r"(?:(?:好|行|嗯|好的|不对|不|等等|说错了|我?(?:刚才)?(?:弄|说|点|选|指|看|挑|打)错了?|抱歉|不好意思|哎呀)" + split + r")?"
        r"(?:(?:我(?:说的|指的|想说的|要的|想要的|的意思))?是|我要|我想要|换成|改成|要|就|换|改|请换成|帮我换成)?"
        r"(?:另(?:外)?|剩下的)(?=那|这|一|个|件|台|把|条|份|本|张|盏|艘|支|只|辆|块|扇|座|棵|根|套|间|箱|组|队|#)(?:那|这)?(?:一)?(?:个|件|台|把|条|份|本|张|盏|艘|支|只|辆|块|扇|座|棵|根|套|间|箱|组|队)?"
        r"(?:#|的)?(?:吧|才对|就行|啊)?" + end
        + r"|" + begin + r"(?:(?:sorry|no|wait|oops|not that one|my bad|wrong one|actually|hold on)" + split + r")?"
        r"(?:(?:i (?:meant?|want|wanted|was referring to)|i'd like|make it|switch to|change to|change it to|go with|use|try) )?"
        r"(?:the|that) other (?:one|#)(?: instead)?(?:,? please)?"
        r"(?:" + hard + r"i(?:'ve| have) (?:already )?(?:got|had|seen|taken|done|used|tried)"
        r"(?: [a-z]{1,14}){0,5} (?:of |with )?(?:this|that) one)?" + end
    )
    # Reasons for a correction may use an action as a noun. Only the
    # explicit last replacement supplies the operand that changes.
    reason = (
        r"(?:(?:我?刚(?:才)?(?:想起来|想起|记起来|发现|看到)|才发现|想起来)?(?:我|你|[他她它]们?|我们|这边|那边)?"
        r"(?:之前|今天|昨天|都|已经|早就|刚才|刚|好像|在线上|在网上|原来|有|做过|[给帮][他她它]们?){0,4}"
        r"(?:@|[\u3400-\u9fff]{1,10}(?:过|完|好)[\u3400-\u9fff]{0,5})(?:过|完|好|了|啦|的|呢){1,3})"
    )
    change = begin + reason + split + r"(?:那|现在|还是|请|干脆)?(?:换成|改成|改为|换作|改做|换做)"
    reason_noun = change + r"#(?:吧|好了|就行|才对)?" + end
    reason_verb = change + r"(?:(?:给|对|帮|替|把)?(?:[他她它]们?|这个|这边|那一个))?@(?:吧|就好|就行|一下|好了)?" + end
    return {
        "carry_hint": g.Presence(
            r"按|照|原计划|go ahead|proceed|carry on|continue|stick|keep going|do it|follow |go with|what i |"
            r"另|剩下|other |改|换"
        ),
        "keep_choice": retain,
        "other_choice": alternative,
        "replace_after_reason": reason_noun,
        "reassign_after_reason": reason_verb,
    }
