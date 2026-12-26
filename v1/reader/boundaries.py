"""Final turn boundaries shared by the C# and Godot readers.

Recognition transcripts need not have clause punctuation. Match high-specificity
stop phrases at the END of a full utterance independently of the item lexicon.
Separate unresolved corrections and future gates from a permanent withdrawal.
The matching caller owns the receipt and must invalidate every vetoed proposal.
"""

END = r"[\s.,!;:…—-]{0,12}\z"
WORD = r"(?<![a-z0-9_'])"
P = r"(?:吧|啦|了|啊|呀|哦|哈|呢|嘛|哎|诶|下|一下|就好|先){0,2}"

# Interruptions still have meaning when all delimiters between clauses were
# dropped. Exclude bare homonyms such as an object ending in 'stop'.
# Explicitly suspending the current replacement or an entire set is
# different from suspending only a previous request.
CURRENT = (
    r"(?:this|that|the new|the current|the latest) (?:one|job|order|request|assignment|command|task|plan|instruction)"
    r"|(?:both|all)(?: of)?(?: the| my| these| those)? (?:jobs|orders|requests|tasks|commands|plans|instructions)"
    r"|both of (?:them|those|these)|everything"
)
EN_STOP = (
    WORD + r"(?<!don't )(?<!never )(?<!not )(?<!no need to )(?<!do not )"
    r"(?:(?:stop|pause|cancel|abort|wait)(?:[ ,!.-]+(?:stop|pause|cancel|abort|wait)){1,3}"
    r"|(?:stop|pause|hold on|hang on|hold up|hold it|wait)(?: for)? (?:one |a |just a )?"
    r"(?:minute|moment|sec(?:ond)?|bit|tick|now|there|right there|for now)"
    r"|(?:wait|hold on|hold off|hang on|stop)(?: (?:until|for|till) (?:i (?:tell|ask|say|signal)(?: you| so)?|"
    r"(?:my|the) (?:signal|word|nod|go[- ]ahead|confirmation|cue|order|permission)))"
    r"|(?:put (?:" + CURRENT + r") (?:on hold|aside)|leave (?:" + CURRENT
    + r") (?:alone|for later|on hold)|(?:drop|cancel|forget|pause|postpone|stop|hold off on) (?:"
    + CURRENT + r"))(?: too| as well)?(?: for now)?"
    r"|(?:never ?mind|forget (?:it|that|everything|what i (?:said|asked))|scratch (?:that|it|everything)|"
    r"leave (?:it|this|that)(?: alone| be| as (?:is|it is))?|call (?:it|that) off|drop it|disregard (?:that|it)|"
    r"cancel (?:that|it|the order|everything|both|all)|take (?:that|it) back|abort (?:it|that)|"
    r"no,? (?:thanks|thank you)|no need(?: (?:to|for that))?|let'?s (?:not|leave (?:it|this|that))|"
    r"(?:do not|don'?t)(?: (?:do|touch|move|change|start|try|begin|execute|run|proceed|continue|go ahead)"
    r"(?: it| that| anything| a thing| this| any of (?:it|that))?)?"
    r"|i(?:'ll| will) (?:take over|handle (?:it|this|that)|do (?:it|this|that))(?: myself)?)"
    r"(?: (?:just yet|yet|now|right now|for now|for the moment|this time|today|anymore|after all))?)"
    r"(?:,? (?:thanks|please|ok|okay|that's all))?"
)
ZH_STOP = (
    r"(?<!不)(?<!别)(?<!无需)(?<!不要)"
    r"(?:不{2,5}(?:先)?(?:别|不要)(?:再)?(?:动|做|干|弄|管|搞|执行)|(?:停|停下|打住|取消|撤销|撤回|别了|等等)(?:[ ,!…—]*(?:停|停下|打住|取消|撤销|撤回|别了|等等)){1,3}"
    r"|(?:(?:这(?:个|件|项|条)|当前(?:的)?|刚改的|新的)(?:事|任务|指令|命令|安排)?|"
    r"(?:两(?:个|件|项|条)|全部|所有)(?:的)?(?:事|任务|指令|命令|安排)|这两个|这两件)"
    r"(?:也|都|一并|一起)?(?:先|暂时|全都)?(?:暂停|放一放|搁着|放着|缓一缓|搁置|取消|撤销|别做|不做)"
    r"|(?:停一下|停一停|停下来|先停|快停|暂停一下|慢着|住手|别了|算了算了|先算了|先放着|先别|先不做了|"
    r"当我没说(?:过)?|当我没提过|等通知|(?:不用(?:管)?了|算了|放着|交给我|先别动)我(?:自己)?来(?:吧|做|弄|处理|解决|搞定)?|我反悔了|别听我的|"
    r"不必了|不要了|不用了|还是不要|这次不要|算了不要|不行|才怪|撤回|撤销|作废|全部取消|先取消|赶快取消|先搁着|暂时搁置|"
    r"(?:这事|那事|这件事|先|暂时|还是|帮我|咱们)(?:先)?(?:放一放|搁一搁|放着|放下|缓一缓|搁着|缓缓|停下|暂停|到这))"
    r"|(?:(?:什么都|啥都|都|先|千万|还是|不不|等等|慢着|快)(?:别|不要|不用|不必|不)|先不|暂时不|不再|别(?=动手))(?:再|去|给我|急着)?"
    r"(?:动手|动|做|干|操作|管|碰|继续|弄|搞|执行|理|麻烦|折腾|忙活|往下|改|开始|处理|做下去)"
    r"(?:这个|那个|了|它|这事|任何事|任何东西|什么)?"
    r"|(?:等|听)(?:到)?我(?:再)?(?:通知|指令|口令|信号|发话|下令|(?:说|喊)(?:能|行|好|可以|开始|动手))"
    r"(?:(?:了|以后|之后)?再(?:动|弄|做|来|开始|动手|执行))?)" + P
)
# Leading scope can govern a multi-sentence quote. Do not promote its last
# command even if the inner sentence looks independent.
DETACHED = (
    r"\A(?:[a-z][a-z' -]{0,22}, )?"
    r"(?:(?:i|we) (?:never |did(?: not|n't) |am not |did not actually |wasn't |was not )"
    r"(?:ask|tell|instruct|order|mean|say|suggest|request)(?:ing|ed)?(?: you)?(?: to| that)?\b|"
    r"(?:i(?:'m| am| was)|we(?:'re| are| were)) (?:just )?(?:practi[cs]ing|rehearsing|quoting|reciting|"
    r"translating|reading|testing|typing out|repeating|trying to pronounce)\b|"
    r"(?:(?:a|that|this|the|my|your|their) )?(?:[a-z'-]{1,16} ){0,3}"
    r"(?:sign|notice|note|wall|screen|message|log|label|poster|manual|book|card|board|subtitle|script|"
    r"dialogue|plaque|recording|transcript|instruction|letter|line|text|example|display)"
    r"(?: (?:on|over|near|by|above|behind|from|in|under|at) (?:the )?(?:[a-z'-]{1,16} ){0,2}[a-z'-]{1,18})?"
    r" (?:said|reads?|says?|shows?|used to say|was|is written|told me)\b|"
    r"(?:what|how|would|do you know|can you tell me)\b[^?!]{0,70}\bif (?:i|we|they|somebody|someone) "
    r"(?:said|say|asked|ask|wrote|type|typed)\b|"
    r"(?:我|我们)(?:在|只是|就|刚刚|刚才|正在|想|还在|只是在){0,3}"
    r"(?:练习|排练|复述|转述|背诵|试读|念一下|试着说|学着说|引用|翻译)(?:说|一句|一下|一遍|这句)?|"
    r"(?:我|我们)(?:并|可|根本|压根|真的|刚才|刚刚|又)?(?:没|没有|并未|从没|从来没|从来没有|不是)"
    r"(?:让|要|叫|请|要求|命令|叫过|让过)(?:你|你们)|"
    r"(?:要是|假如|如果|假设)(?:当时|刚才)?(?:我|有人|他|她|你|我们)(?:说|要求|让|问|喊|叫|写)|"
    r"[^,.;!?]{0,14}(?:纸|牌|纸条|墙|屏幕|黑板|卡片|书|公告|门|标签|本子|字幕|信|海报|提示|台词|日志|说明|告示)"
    r"(?:板|子)?(?:上面?|里面?|旁边)?(?:是|的内容是|写着|写的是|显示|说的是|念的是|印着|刻着|标着))"
)
# Missing complement or object at the right edge. No route back to a
# superseded pair, even if the first half was well formed.
UNFINISHED = (
    r"(?:" + WORD + r"(?<!one )(?<!that )(?<!what )(?<!thing )(?<!which )(?<!it )(?:"
    r"(?:(?:what )?i (?:actually |really )?(?:want|wanted|mean|meant|asked for|was thinking of|was going to say)"
    r"(?: (?:is|was|to say))?|(?:change|switch|replace|swap|correct|turn) (?:it|that|this|the last one) (?:to|for|with)|"
    r"make (?:it|that)|i meant to say|no i mean|i was trying to say)"
    r"(?: (?:a|my|the|an|that|this|another|some|one of the))?"
    r"|(?:that(?:'s| is| was)|this is|i got (?:it|that)|you got (?:it|that)) (?:all |quite |totally )?"
    r"(?:wrong|incorrect|not right|a mistake|not it|not what i meant)|i (?:misspoke|was mistaken|got confused)|"
    r"(?:let me|i need to) (?:think|remember|check)(?: about it| for a second)?"
    r")|(?:的是|要的其实是|想要的是|想说的其实是|应该是|要换的(?:是|那个是)|我的意思是|"
    r"(?:改|换|改换|更改|改口|变更)(?:成|为|到)(?:(?:那个|这个|那件|这件|一个|另一个)(?=[…—]|\.\.))?|"
    r"(?:这|那|刚才那|刚那|刚刚那|前面那|上)(?:一)?(?:句|个|件|条|一步)(?:话)?(?:说)?(?:错了|不对|有误)|"
    r"我(?:说|弄|搞|记|选|听)错了|等我(?:再)?(?:想想|想一下|看看|确认一下))" + P + r")"
)
DEFERRED = (
    WORD + r"(?:(?:but |and |only |just |please |first |do it ){0,3}"
    r"(?:once|until|after|when|if|as soon as|not until|provided|unless|only if) "
    r"(?:i|we|my|our|the signal|the timer|the bell|the light|(?:he|she|they|you) (?:signal|confirm|get my|approve|return|come back))\b[^,;.!?]{0,60}"
    r"|(?:ask|check|confirm|clear|verify|agree)(?: it| this| that)? (?:with |from )?(?:me|us|them|him|her)"
    r"(?: first| before(?:hand)?| before you (?:do|act|start|try|go|proceed)(?: it| that)?| for permission)"
    r"|(?:queue|save|schedule|keep|leave|hold|record|note|write down|put aside) (?:it|that|this|the request)"
    r"(?: down| for (?:later|tomorrow|the morning|next time)| until later| to do later)"
    r"|(?:wait(?:ing)?|hold(?: off)?|stand by|ask|check) for (?:(?:the|my|our|their|a|your) )?"
    r"(?:approval|permission|confirmation|consent|authorization|authorisation|clearance|a? ?go[- ]ahead|orders?|a? ?signal)"
    r"(?: first| before [^,;.!?]{1,80}|[, ]{1,2}(?:before|then|and only then) [^,;.!?]{1,80})?"
    r"|(?:(?:once|when|if|only if|until|unless|after) (?:approved|authorized|authorised|confirmed|permitted|cleared)"
    r"|(?:approval|permission|confirmation|authorization|consent|clearance) (?:is )?(?:required|needed|pending|first))"
    r"|(?:wait|hold|look|listen|stand by|don't start|do not start) (?:for|until|till) "
    r"(?:i|we|he|she|they|my|our|the|your)\b[^,;.!?]{1,48})"
    r"|(?:等(?:到)?|除非|得等|需要等|先等|得|只有|必须|要等|要等到|等着)"
    r"(?:我|你|他|她|他们|我们|收到|铃|灯|确认|口令|信号)[^,;.!?]{0,16}"
    r"(?:再|才|之后|以后|同意|允许|许可|点头|确认|批准|答应|命令|通知|口令|信号)[^,;.!?]{0,10}"
    r"|(?:先|得|必须|记得|要|请)(?:先)?(?:征求|问过?|请示|取得|得到|跟|向)"
    r"(?:我|他|她|我们|他们)(?:的)?(?:同意|允许|意见|许可|确认|批准|商量|一下)?(?:了)?(?:再[^,;.!?]{1,7})?"
    r"|(?:回头|待会儿?|稍后|晚点|明天|以后|过一会儿?|等会儿?|等等|等一下|等一等|先等等)(?:再|才)(?:做|动|动手|弄|搞|执行|处理|开始|行动)(?:吧|啊|哈)?"
    r"|等(?:口令|指令|信号|命令|通知|批准|确认|许可)"
    r"|(?:需要|必须|要先|还得|得先|要)(?:得到|经过|有|获得|拿到)?(?:同意|许可|允许|授权|批准|确认)(?:才行|才可以)?"
    r"|(?:\A|[,.;!…— ])(?:先)?(?:明天|后天|下周|晚上|明早|以后|回头|等[^,.;!?]{1,16}|待会儿?|稍后|过会儿?|稍晚|晚点)(?:再说|再看|再议|再决定)"
    r"|(?:先|只要|只是|只|就|暂时)(?:帮我|给我)?(?:记下|记住|记上|记一下|写下|记下来|记着|记录下来|做个记录)"
    r"|仅限[㐀-鿿]{1,9}"
    r"|[,.;!—][ ]{0,2}(?:tomorrow|next (?:week|month|year|time|monday|tuesday|wednesday|thursday|friday|saturday|sunday)|"
    r"later|tonight|in (?:a|an|one|two|three|four|five|six|seven|eight|nine|ten|a few|a couple of|[0-9]{1,5}) "
    r"(?:seconds?|minutes?|mins?|hours?|days?|weeks?|months?|years?))"
    r"(?: morning| afternoon| evening| night| at [0-9:]{1,5}(?: ?[ap]m)?)?"
    r"|(?:\A|[ ,;])(?:only (?:with|after)|subject to|pending|requires?|needs?) "
    r"(?:(?:my|the|your|their|our|prior|explicit|final) ){0,2}(?:consent|approval|authorization|permission|confirmation)"
    r"|(?:\A|[ ,;])(?:except|only) (?:on|at|during) [a-z0-9 -]{1,32}"
)


# These postposed clauses describe content, not an instruction to act.
ATTRIBUTION = (
    r"(?:[,.;!:…—][ ]{0,2}(?:is |was |that's |that was |it's |it was )?"
    r"(?:(?:only |just )?(?:an? )(?:example|test|rehearsal|drill|quote|quotation|practice run|joke)"
    r"|what (?:i|he|she|they|you|we) (?:said|asked|typed|wrote|read|heard))"
    r"|[,.;!:…— ]+(?:(?:这|那|上面|这个|刚才|前面|以上|我){0,2}(?:只|就|不过|仅仅|只是|仅)?(?:是|在|算)?"
    r"(?:一|个|一次|一个|一句|场|一场)?(?:演习|排练|例子|示范|举例|玩笑|测试|模拟|练习|演示|台词)))"
)


def rules():
    return {
        "interrupt": "(?:" + EN_STOP + "|" + ZH_STOP + ")" + END,
        "detached": "(?:" + DETACHED + "|" + ATTRIBUTION + END + ")",
        "partial": UNFINISHED + END,
        "deferred": "(?:" + DEFERRED + ")" + END,
    }
