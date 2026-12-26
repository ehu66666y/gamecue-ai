"""Conversational roles in complete utterances.

Resolve an explicit correction, a positive selection or a second instruction
after an observation. An unmatched tail cannot license an inherited action.
"""


def patterns(g):
    start, end, sep, art = g.START, g.END, g.SEP, g.EN_ART
    word = r"[a-z][a-z-]{1,19}"
    words = r"(?:[a-z][a-z'-]{0,18} ){0,4}[a-z][a-z'-]{0,18}"
    han = r"[\u3400-\u9fff]"
    subject = r"(?:it|that|this|he|she|they|i|you|we)"
    copula = r"(?:'s|'re|'m| is| are| am| was| were)"
    why = (r"(?:(?:" + subject + copula + r"|there(?:'s| is)|i(?:'ve| have) got|i wrote|he's gone|she's gone) "
           + words + r"|(?:a|an|the) " + word + r"(?: " + word + r")? (?:will|should|would) work"
           + r"|(?:i )?(?:can't|cannot) (?:risk|afford) (?:another|a|any more|the) " + word + r")")
    aside = sep + r"(?:(?:because|since) )?" + why
    retired = r"(?:the |that |this |my )?#"
    revised = r"(?:(?:oops|sorry|actually|no|nah|wait|oh|well|yeah|yikes|ouch|hey)" + sep + r"){0,2}"
    repair = r"(?:i (?:meant|mean|was trying to say)|let me rephrase|what i (?:meant|mean) (?:is|was))"
    choice = r"(?:(?:actually|okay|sure|yes|alright|well|oh)" + sep + r")?"
    zh_why = r"(?:[,;.]?(?:我|这|那|他|她|它|你|咱|还|有|听|看|都|连|一|太)" + han + r"{1,13})?"
    zh_change = r"(?:(?:哎|呀|等会儿?|等下|等等|啊|对了|哦对了|先|其实|那个|不对|不行|好了)[, ]?){0,3}"
    zh_choice = r"(?:必须是|肯定是|当然是|我要的就是|我要的是|选的就是|就选|那就要|还是选|就要|我选|那就选|喏,)"
    # Scope tests only run against the actually matched spare text:
    # contractions in an unrecognized tail cannot become a second request.
    return {
        "unsafe_aside": (
            r"(?:\A|[ ,.;!?])(?:no|not|don't|never|didn't|shouldn't|wouldn't|wasn't|isn't|aren't|won't|"
            r"cant|cancel|stop|except|unless|neither|instead|wait|hold|maybe|perhaps|wrong|when|without|"
            r"later|until|if|or|rather|only|need|shouldn't|ignore|forget|kidding|joking|ask|asked|says|"
            r"said|saying|quote|mean|meant|changed|someday|tomorrow|next|anymore)(?![a-z'-])"
            r"|不要|别|算了|取消|不行|不必|不用|先不|等一|暂停|明天|待会|回头|换|不了|再说|可以吗|才行|"
            r"要是|如果|只要|也许|万一|说错|不是|撤|停|之前|以后|等等|想想|开玩笑|放弃|还是|或|改成|不想"
        ),
        "spoken_selection": (
            start + choice + r"(?:i(?:'d| would) (?:go(?: with)?|choose|pick|take) " + art
            + r"#,? (?:if you(?:'re| are) (?:offering|asking)|if that's (?:okay|ok|fine))"
            + r"|(?:i(?:'m| am) thinking|i(?:'d| would) (?:like|take)|i(?:'ll| will) (?:take|go with)|how about) "
            + art + r"#(" + aside + r")?|(?:the|my|that|this|just the) #(" + aside + r"))" + end
            + r"|" + start + zh_change + zh_choice + r"#(?:吧|啊|呀|啦|了|嘛|呢)?(" + zh_why + r")" + end
        ),
        "replace_name": (
            start + revised + r"(?:(?:the one (?:i (?:wanted|meant|want)|i(?:'d| would) like) (?:is|was)|"
            r"the one i was (?:talking|thinking) about (?:is|was)) " + art + r"#(?:,? (?:my bad|sorry|instead))?"
            + r"|(?:can|could|would) (?:we|you) make (?:that|it) " + art + r"# instead\?"
            + r"|let " + art + r"# take (?:its|his|her|their|that) (?:place|spot)"
            + r"|(?:did i (?:say|ask for) (?:the )?" + word + r"\? )"+ repair + r" " + art + r"#)" + end
            + r"|" + start + zh_change
            + r"(?:重新说(?:一遍|一次|下|啊)?|我(?:说|选|点|指|弄|看|拿|讲|记)错(?:了|啦)?|再说一次|改一下|重新选)"
            + r"[,;!. ]{1,4}(?:是|要|选|我说的是)?#(?:才对|才是|才是我要的|就行|吧)" + end
        ),
        "rejected_name": (
            start + r"(?:(?:not " + retired + r"(?: like i said| after all)?" + sep + r"(?:it(?:'s| is)|i meant|make it) " + art + r"#)"
            + r"|" + art + r"#" + sep + r"(?:oh|no|oops)" + sep
            + r"(?:that(?:'s| is)|it(?:'s| is)) for (?:later|tomorrow|tonight|next time)" + sep + art + r"#,? (?:then|instead))" + end
            + r"|" + start + r"#\?" + zh_change + r"(?:它|他|她)" + han + r"{1,6}(?:过|完|好)(?:啦|了|了啊)?[,;.]"
            + r"(?:这|那)(?:份|个|些|次|回)(?:归|给)#" + end
        ),
        "possessive_switch": (
            start + zh_change + r"(?:换|移|改|挪|换过去|改放|挪过去|转)到#(?:那边|那里|那|那儿|身上|旁边|上)(?:去|面)?"
            + r"(?:吧|好了|就行)?((?:[,;.]"+han+r"{2,12})?)" + end
        ),
        "attached_action": (
            r"\A(?:贴|粘|插|放|加上|挂|装|安装|绑|戴|摆|订|钉|夹|系|套|铺|扣|涂|抹|倒|写|搭|印|盖|画|搁)"
            r"|(?:put|stick|place|pin|hang|attach|add|set|lay) (?:[a-z-]+ ){0,5}(?:on|onto|to)\z"
        ),
        "prefix_name_en": (
            start + revised + r"(?:it's|it is|i mean|i meant|make it|switch to|go with) (?:the |that )?(" + word + r") one"
            + r"(?: i (?:was (?:talking|thinking) about|meant|wanted|was referring to)| instead| this time)" + end
        ),
        "prefix_name_zh": (
            start + zh_change + r"(?:还是|改成|换成|我要|换|就)(?:来|要|选)?(?:一)?(?:段|个|把|张|件|只|架|首|本|部|条|份)?("
            + han + r"{2,5})的(?:那[只个件份把本段架条张首])?(?:吧|好啦|好了|就行|才对)(" + zh_why + r")" + end
        ),
        "explicit_instruction": (
            start + revised + repair + r" (?:to )?@ " + art + r"#(?: instead)?(" + aside + r")?" + end
            + r"|" + start + r"@ " + art + r"#(" + sep + r"(?:i )?(?:can't|cannot) (?:risk|afford) (?:another|a|any more|the) " + word + r")" + end
            + r"|" + start + r"(?:(?:a|an) " + word + r" of " + word + r" to @ " + art + r"#,? if you(?:'d| would) be so kind)" + end
            + r"|" + start + zh_change + r"(?:是?我(?:刚才)?(?:说错了?|没说清楚|说反了?|讲错了?|说得不清楚|弄错了?))[,!;.]"
            + r"(?:(?:要|想|该|应该|得)@的是#|#才是(?:要|该|想|得)@的)" + end
            + r"|" + start + r"(?:请|你|麻烦|帮我|能|可以|帮忙|给我){1,4}(?:把|给)?#@(?:一边|一旁|旁边|起来|一下|上面|好)"
            + r"(?:么|吗|行吗|可以吗|好吗)\?((?:等会儿?|一会儿?|待会儿?|晚点)" + han + r"{2,9})" + end
        ),
        "renewed_request": (
            start + revised + r"(?:(?:" + subject + copula + r" (?:still |already )?[a-z-]{2,16})" + sep + r")?"
            + r"(?:just |please )?@ (?:it|them|him|her|that|that one|this one) instead(" + aside + r")?" + end
            + r"|" + start + r"(?:先)?(?:别|不)@(?:了|啦)?[,;.]趁(?:它|他|她|还|现|没|着)" + han + r"{1,7}(?:先|给它)?@" + end
        ),
        "contrast_operation": (
            start + r"(?:先|就|现在)?(?:别|不用|不要|不必|先不)@#(?:了|啦)?[,;.]"
            + r"(?:先|还是|只要|我想|给我|我们)?@(?:完|好了?|了)再说" + end
        ),
        "preparatory_tool": (
            start + g.EN_DIRECT + r"(?:take|grab|find|get|use) (?:a|an|the|your|my) @ and @ " + art
            + r"#(?: out| up| off| down)?(?: before the " + word + r")?" + end
        ),
        "observed_habit": (
            start + r"(?:我|我们)(?:刚才|刚刚|刚|最近|以前)?(?:发现|注意到|看到|看见|知道)#(?:特别|很|最|一直|好像|非常)?"
            + r"(?:喜欢|爱|总爱|总是|讨厌|不喜欢|习惯)(?:别人|有人|被|自己|让人|让别人)?@(?:(?:它|他|她|的)?" + han + r"{0,9})" + end
            + r"|" + start + r"(?:i|we)(?:'ve| have) got " + words + r" (?:all )?over (?:my|our|the) " + word
            + r" from (?:doing|making|using|trying|fixing|handling) (?:it|that|this|those|them)" + end
        ),
        "ambivalent": (
            start + r"(?:@ (?:the|that) one with (?:yesterday's|last week's|my|his|her|your) " + word + r"(?:,? (?:please|yeah|thanks))?"
            + r"|" + word + r" whichever one (?:was|has been|keeps|is) " + word + r"ing (?:a |an |one )?" + word + r" ago)" + end
            + r"|" + start + r"[^@#,.;!?]{1,24}" + sep + r"(?:wait|hang on|hold on)" + sep
            + r"(?:was|is) (?:it|that) " + art + r"# or " + art + r"#\?\z"
            + r"|" + start + art + r"#,? please,? before it gets (?:any )?later" + end
        ),
    }
