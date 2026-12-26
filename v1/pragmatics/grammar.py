"""Guards for attributed reports and for corrections that change the referent."""


def patterns(g):
    sep, art, end = g.SEP, g.EN_ART, g.END
    han = r"[\u3400-\u9fff]"
    return {
        # Cheap prefilter on unmasked text. A past reference *inside*
        # an object name will be gone by the time we test the clause.
        "reconsider": g.Presence(
            r"wrong |later|next time|another time|some other time|"
            r"下次|下回|回头|以后|晚点|刚才|之前|早就|昨天|前天|上周|上次|刚刚|已经|了个|过了|分钟前|小时前|天前|"
            r"改|换|要|来着|有一|帮忙|帮我|one of |take a look at |whichever one|the one with ",
            r"那[只件把张棵条块架艘本封个]", r"i (?:want|need) ",
        ),
        "past_zh": (
            r"\A(?:~|他|她|我|我们|他们|她们)(?:刚才|之前|早就|昨天|前天|上周|上次|刚刚|已经|[一两三四五六七八九十几0-9]{1,3}(?:分钟|小时|天)前)"
            r"(?:就|还|才|已经|刚|自己|把|给|又|都|早|亲自){0,4}(?:#@|@(?:完|好|过)?了?#)"
            r"(?:过|完|好|过了|完了|好了|了|了个|来着|的){0,2}[.! ]{0,4}\z"
        ),
        # The name on the left of "wrong X" may not supply a missing right
        # operand. The positive branch is deliberately a full clause match.
        "disavow": r"#[^#]{0,76}[,.!;—-] ?wrong (?!(?:way|direction)(?=[,.;! ?]|\z))(?:[a-z-]{1,20}|#)(?=[,.;!? —-]|\z)",
        "disavow_choice": (
            g.START + r"(?:(?:oh|oops|well|wait|uh|hmm)" + sep + r")?"
            + r"(?:(?:put |set |@ )?" + art + r"#)(?: (?:back )?(?:on|in|at) (?:the )?[a-z-]{2,22})?"
            + sep + r"(?:(?:wait(?: a (?:sec|second))?|sorry|oops|no|hang on)" + sep + r"){0,2}"
            + r"wrong ([a-z-]{2,22})" + sep + r"(?:please )?(@ )?" + art
            + r"(?:(?:one with (?:a |an |the )?)([a-z-]{2,25})|([a-z-]{2,25}) one)(?: instead)?" + end
        ),
        "postponement": (
            r"(?:@(?:就|的事|的活|这事)?(?:下次|下回|回头|以后|晚点)(?:再|弄|说|吧|做|办)|"
            r"@ (?:it |that |this )?(?:later|next time|another time|some other time)(?![a-z]))"
        ),
        "present_first": (
            g.START + r"(?:(?:等会儿?|等等|先等等|慢着|等一下|哎|啊|不对|诶|改一下)" + sep + r")?"
            + r"(?:#(?:我说的是|我是说|先|现在就?|这次|这回|只要|给我先)@|(?:我说的是|先|现在就?|这次|这回|只要)@#)"
            + r"(?:吧|啊|就好|就行|好了)?" + sep + r"@(?:就|的事|的活|这事)?(?:下次|下回|回头|以后|晚点)再(?:弄|做|说|办|来|处理|看)?(?:吧|好了)?"
            + end + r"|" + g.START + g.EN_DIRECT + r"@ " + art + r"# (?:first|now|this time|for now)"
            + sep + r"(?:and |then )?@ (?:it |that |this )?(?:later|another time|next time|some other time)" + end
        ),
        # Match an explicit request for a class in the absence of any
        # resolved item. A class can veto an inherited item, never create one.
        "new_class_zh": (
            g.START + r"(?:(?:等会儿?|等等|先等等|慢着|等一下|啊|诶|哎|我|其实|刚才|不对|我是说|好吧|要不)[, ]?){0,4}"
            + r"(?:改成?|换成?|要|是要|想要|我要|来|查一查|帮我|麻烦|那[只件把张棵条块架艘本封个])"
            + r"(?:@|那|这|一|另|个|只|件|把|张|棵|条|块|架|艘|本|封|查|去){0,5}"
            + r"(" + han + r"{1,8}?)(?:吧|啊|好了|好啦|就行|来着|才对|没" + han + r"{1,5})?(?:[,;.][^@#?!]{0,36})?[.?! ]{0,3}\z"
        ),
        "class_choice_zh": (
            g.START + r"(?:就|还是)?(" + han + r"{1,6})(?:吧|啊|好了),有一[^@#,.?!]{1,18}" + end
        ),
        "new_class_en": (
            g.START + r"(?:(?:hold on|wait|actually|sorry|make (?:it|that)|scratch (?:the )?#|no|change of plan)" + sep + r"){0,3}"
            + r"(?:(?:(?:it's |i meant |i (?:need|want) )?one of (?:the|these|those) )"
            + r"|(?:(?:i (?:need|want)|take a look at) (?:a|an|one|that|the) ))"
            + r"([a-z-]{3,25})(?:[ ,.][^@#?!]{0,72})?[?!.… ]{0,5}\z"
        ),
    }
