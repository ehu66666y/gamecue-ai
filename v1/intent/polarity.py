"""Reject a negative operand even if a re-reader just promoted it.

Work on registered spans. A correction changes scope, not polarity.
Only a complete affirmative instruction can bind a positive operand.
"""
END = r"(?:[, ]{1,2}(?:please|thanks|ok|after all))?[ ,.?!;…—-]{0,6}\z"
GAP = r"[ ,.?!;…—-]{1,6}"
HEAD = r"(?:\A|[ ,.;!?:…—-])"
NOUN = r"(?:(?:this|that|my|your|the|a|any|another) )?#"
EN_DENY = (
    r"(?:no|not|not even|no more|never|definitely not|certainly not|especially not|"
    r"don't|do not|never mind|leave out|skip|forget|avoid|exclude|don't use|don't touch|"
    r"i (?:didn't|did not|never|don't|do not) (?:say|mean|want|pick|choose|ask for)|i never said|"
    r"i (?:wasn't|was not) (?:choosing|picking|asking for|talking about)) "
    r"(?:(?:ever|even|really|actually|please|just|try to|go|go and|go ahead and) ){0,2}"
    r"(?:@ )?(?:" + NOUN + r"|it|that one|that|these|those|either|them|both|anything)"
    r"(?: this time| right now| now| today| any more| anymore| at all| again| either| instead)?"
)
ZH_DENY = (
    r"(?<!能)(?<!要)(?<!该)(?<!想)(?<!会)(?<!可)(?:(?:我(?:说的|说|指的|要的|选的)?|也|还是|先|就|千万|请|可|都|这次|暂时|绝对|真的|再|这回){0,4}"
    r"(?:不是(?:要|让你)?|不想(?:要)?|不要|不用|不必|不可以|别|不许|不能|不准|不|禁止|勿|没(?:有)?(?:说|让你|要|选))"
    r"(?:再|去|给我|给|把|选|拿|动|碰|真的|急着|继续|用|要|先|那个|这个){0,3}"
    r"(?:@(?:它|他|她|那个|这个|#)?|#(?:也|就|先|给我)?@?|它|那个|这个)"
    r"|(?:连|就|这个|那个)?#(?:也|就|都|还是|先|可|暂时){0,3}"
    r"(?:不行|不可以|不用|不要|不能|不许|别|算了|不想要|免了|不准|禁止)(?:再|去|碰|动|给我)?@?)"
    r"(?:了|啊|哦|哈|呢|的|啦|吧|呀|就行|就好){0,2}"
)
# Do not promote an excluded object even when it is the only one left
# in the observation. Exclusion does not specify which alternative to use.
ELSEWHERE = (
    r"(?:" + HEAD +
    r"(?:(?:any(?:thing| one)?|anyone|everything|every one|all|all of them|any of them|anything else) )?"
    r"(?:except(?: for)?|anything but|any(?: one)? but|other than|apart from|all but|everything but|excluding) " + NOUN +
    r"|(?:除了?|除开|只要不是|只要别|随便哪个都行,?就是别|别的都(?:行|好|可以),?就?(?:别|不要))#"
    r"(?:以外|之外|外)?(?:别的|其他的|其它的|其余的)?(?:都行|都可以|随便|都好)?"
    r"|#(?:除外|以外的都行|之外的都行|就不考虑了))" + END
)
# A denial attached to a *correction* retracts the draft. An exception
# following an ordinary imperative can leave a different positive object.
ZH_REPAIR = r"(?:不对|等等|等下|啊不|改成|改为|换成|我说错了|我搞错了|说反了|重来|算了|还是|那么|那就|我改主意了)"
EN_REPAIR = r"(?:actually|wait|no|nope|hang on|sorry|hold on|on second thought|scratch that|make that|i meant|i mean|oops|instead)"
REVISE = (
    r"(?:" + HEAD + r"(?:" + EN_REPAIR + GAP + r"){1,3}" + EN_DENY +
    r"|(?:" + ZH_REPAIR + r"[,!… ]{0,3}){1,3}" + ZH_DENY + r")" + END
)
REFUSE = (
    r"(?:" + HEAD + EN_DENY + r"|" + ZH_DENY +
    r"|" + HEAD + r"neither " + NOUN + r" nor " + NOUN + r")" + END
)
# Used only to recognize the *positive* binding of an explicit target.
# Unknown subjects, double negatives and incomplete switches cannot pass.
def patterns(g):
    prefix = (g.START + r"(?:(?:算了|等等|等下|换一下|改成|那就|还是|不对)[, ]?){0,2}"
              r"(?:请|麻烦|把|给我|先|就|帮我|帮忙|你){0,3}")
    no_en = r"(?:not|but not|and not|definitely not|just not|don't|do not) "
    no_zh = (r"(?:就行|吧|一下|啊)?[,;!… ]{0,4}"
             r"(?:而不是|不是|可不是|不要|别|千万别|但不要|可别|而非|也别|不选|不用|别选)")
    # If the positive side lacks an operation it cannot borrow one from
    # the rejection. Leave that contrast unresolved.
    affirm = (
        r"(?:" + g.START + g.EN_DIRECT +
        r"(?:@ " + NOUN + GAP + no_en + r"(?:@ )?|" + NOUN + GAP + no_en + ")" + NOUN +
        r"|" + g.START + r"(?:it's|it is) " + NOUN + r" i(?:'d like| would like| want) you to @" +
        GAP + no_en + NOUN +
        r"|" + prefix + r"(?:(?:@#|#@)" + no_zh + r"@?|#" + no_zh + r")#(?:了|啊|哦|吧)?"
        r"|" + prefix + r"(?:@#|#@)(?:就行|吧|一下|啊)?" + GAP +
        r"#(?:就|也|先|暂时)?(?:不用|别|不要|不必)(?:管|碰|动|弄|理|处理|动它|@)?(?:了|吧)?)" + END
    )
    # A cheap necessary cue precedes the anchored operand tests. Keep it
    # deliberately broad. Never match a noun by its spelling here.
    signal = (r"(?:\A|[ ,.?!;:…—-])(?:not|no|don't|do|never|neither|didn't|wasn't|was|leave|"
              r"skip|forget|avoid|exclude|except|excluding|anything|any|all|everything|other|apart)\b"
              r"|[不勿别免算禁除没非]")
    disown = (r"\A(?:sorry,? )?(?:i|we) (?:didn't|did not|never) mean (?:the|that|this|my|a|any) "
              r"[a-z0-9'-]{1,24}(?: [a-z0-9'-]{1,24}){0,3}" + END)
    joint = (
        r"(?:(?:#(?:和|跟|还有|以及|、|与|或者|或|也好|也罢)#(?:这两个|这俩|一个|两个|两样|一个都)?(?:都|全|也|一样)?"
        r"|#,#(?:这两个|这俩|两个|两样|一个)?(?:都|全|一样))"
        r"(?:不要|不想|不用|不行|不可以|不能|不准|不许|别|禁止)"
        r"|\bneither\b[^.!?]{0,60}#|\b(?:both|all) (?:of )?(?:the )?# (?:and|or) (?:the )?#)"
    )
    return {"joint_denial":joint,"disown":disown,"reject_cue":signal, "exception":ELSEWHERE, "refusal":REFUSE,
            "declined_edit":REVISE,"affirmed_only":affirm,
            "retained_op": (
                g.START + r"(?:(?:(?:换一下|其实|等下|改一下|不对|这样|换个|那就|还是)[, ]?){0,2}"
                r"(?:先|只|就|给我|给|把|麻烦|你|请|帮我){0,3}(?:它|他|她|那个|这个)?@"
                r"(?:它|一下|得了|就好|就行|吧|啊){0,2}" + GAP +
                r"(?:现在|今天|这回|这次|暂时)?(?:先|就)?(?:不|不用|不要|别|不必)@(?:了|吧)?"
                r"|" + g.EN_DIRECT + r"@ (?:it|that|this|that one)" + GAP +
                r"(?:do not|don't|not|no need to) @(?: it| that| this| anymore| now| today){0,2})" + END
            )}
