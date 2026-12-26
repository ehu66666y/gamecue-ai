"""Separate a factual preface from the speaker's own complete instruction.

Proofs on the masked line admit a bounded set of indicative predicates.
No unknown prefix is discarded. In particular, examples, alternatives,
conditions and unfinished reported speech cannot introduce a new request.
"""


def patterns(g):
    stop = r"[.!;…—]{1,4} ?"
    end = r"[.!… ]{0,5}\z"
    sep = r"[,!;.…—]{1,4} ?"
    en = r"(?:please |you |just |now |go ahead and |can you |could you ){0,2}@ " + g.EN_ART + r"#(?: for me| now| please| this time){0,2}"
    zh = r"(?:今天|这次|现在|马上|你|麻烦你?|帮我|给我|请|先|就|来|快|直接){0,5}(?:(?:给|把|替|对)?#@|@#)(?:吧|一下|就行|好了)?"
    denied = (r"(?:if|unless|whether|until|when|would|might|may|please|not|never|no|don't|wait|stop|later|"
              r"instead|then|cancel|after|before|think|say|saying|says|quote|unless|asked|example|sample|"
              r"line|note|label|sign|text|instruction|message|order|script|rehearse|rehearsal|joke|only)")
    noun = r"(?!" + denied + r"(?![a-z]))[a-z][a-z'-]{0,15}"
    desc = r"(?:" + noun + r" ){0,4}" + noun
    preface = (
        r"\A(?:i (?:just |thought i )?(?:heard|saw|felt|noticed) (?:an? |the |some )?" + desc
        + r"|(?:we(?:'re| are)|i(?:'m| am)) (?:short (?:of |on )?|low on |running (?:out of|low on) )" + desc
        + r"|(?:there(?:'s| is| are)|we(?:'ve| have) got) (?:an? |some |the )?" + desc
        + r" (?:near|by|under|beside|behind|on|at|in|inside|outside) (?:the |our |my )?" + noun
        + r"|(?:the|my|our|that|this) " + noun + r"(?:'s| is| feels| looks| seems)"
        r" (?:nearly |almost |completely |pretty |far too |too |quite |very |really |a bit |kind of )?"
        r"(?:empty|full|done|ready|late|early|dark|bright|dim|broken|damaged|dry|wet|clean|cold|hot|dirty|low|high|out|over|finished)|"
        r"(?:it(?:'s| is) (?:getting )?(?:very |really |too |so |quite )?(?:late|early|dark|cold|hot|bright|noisy|quiet)))"
        + stop
    )
    speaker = (r"(?:(?:the|our|my|a) " + noun + r"|(?!(?:if|unless|suppose|who|what|when|until|pretend) )[a-z]{2,18})")
    en_report = (
        r"\A" + speaker + r" (?:just )?(?:said|says|told me|tells me|reported|reports|thinks|thought) (?:that )?"
        r"(?:(?:the |our |that |this )?(?:#|" + noun + r")(?:(?: is|'s| was| feels| seems| looks) "
        r"(?:(?:too|quite|really|very|so|a bit|still|completely|almost|already|getting) ){0,2}"
        r"(?:broken|over|done|finished|late|hot|cold|bright|dark|dim|in trouble|out|gone|empty|full|fine|busy|"
        r"ready|out of order|noisy|quiet|damaged|stuck|jammed|leaking|wet|dirty|dry|blocked|missing|closed|locked|open)"
        r"| (?:leaks?|rattles?|works|broke|failed|stopped|ended|finished|has a leak|has stopped|has ended|ran out)))"
        + stop
    )
    zh_report = (
        r"\A(?:[他她]们?|(?!(?:要是|如果|假如|等|只要|可能|别|不|没|万一|假装|比如|谁|[如怎]何|怎么|听|当))[\u3400-\u9fff]{1,5})"
        r"(?:刚才|刚|之前|刚刚)?(?:说|说是|讲|报告|告诉我|觉得|认为|发消息说|通知我)(?:他|她|自己|这边|那边)?"
        r"(?:(?!(?:不|别|没|要|该|想|需要|就|会|才|得|再|可以|能|应该|先|要是|如果|台词|命令|例句|指令|原话|明天|让|叫|请|帮))"
        r"(?:#|[\u3400-\u9fff])){0,8}(?:已经|又|还|有点|好像|快|太|很|特别|真|有些|实在|可|刚|全){0,3}"
        r"(?:漏气|漏水|坏|脏|湿|干|冷|热|累|急|暗|亮|黑|挤|堵|忙|吵|安静|慢|快|有问题|卡住|出事|没电|没空|"
        r"忙不过来|来不及|用完|结束|走|到|到了|离开|准备好|不够|关上|断|不行|完成|过期|丢|破|满|空)(?:了|啦|呢|啊|得很)?"
        + stop
    )
    done = (
        r"\A(?!(?:要是|如果|假如|等|要|当|没|可能|不|才|只要))[\u3400-\u9fff]{1,7}"
        r"(?:上|里|中)?的(?:字|话|台词|提示|内容|那段话)(?:我)?(?:已经|都|刚刚|刚|全)?(?:念|读|说|看|听|播)完了" + stop
    )
    command = r"(?:~[,! ]{1,3})?(?:" + zh + "|" + en + ")"
    # A repair can correct a verb even when the object does not change.
    reject = (
        g.START + r"(?:(?:please |you )?@ " + g.EN_ART + r"#(?: for " + desc + r")?" + stop
        + r"(?:(?:oops|no|sorry|wait|actually|hold on)" + sep + r")?"
        r"(?:wrong (?:job|task|request|command|instruction|action|one|thing|operation)|"
        r"i (?:meant something else|got (?:it|that) wrong|gave you the wrong (?:job|task|order|instruction)))"
        + stop + r"(?:(?:now |actually )?i (?:really )?(?:need|want|meant) you to |instead,? |please )" + en
        + r"|(?:@#(?:出去|去|吧|来|一下)?|(?:把|给)?#@)" + sep
        + r"(?:等等|等下|等一下|不对|搞错了|搞反了|错了|停一下|哦|慢着)" + sep
        + r"(?:我|我刚才)?(?:拿|翻到|拿到|翻|找|找到|看|看到|用|读|记|打开|读到|看的|翻看)的?是"
        r"(?:昨天|以前|去年|旧|前天|上次|原来|之前|上周|上回|上一轮|错|错误)的(?:[一-龥]{1,7})"
        + stop + r"(?=今天|现在|这次|你|请|麻烦|帮我)" + zh + r")" + end
    )
    return {
        "preface": preface,
        "new_statement": "(?:" + preface + "|" + en_report + "|" + zh_report + "|" + done + ")" + command + end,
        "revision_context": reject,
        "background_hint": r"[.!;…—] ?[^ .!?;…—]",
    }
