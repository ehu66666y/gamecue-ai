"""Two back ends, one surface grammar. No object names, action IDs, scene IDs or transcript lookup.

A pattern sees @ for an operation, # for an item and ~ for an address.
Keep anchors and quantifiers valid in both .NET and Godot PCRE2.
"""
import json

BOUNDARY = r"(?:\A|[,;.!?…—]\s*)"
END = r"[ .!;…]{0,8}\z"
SEP = r"(?:[,;.!?…—]{1,4} *| +)"
ZH_EDIT = (r"(?:啊?不对|我?说错了|我?口误了?|我?(?:又)?改(?:了)?主意了?|重新来|等下我改一下|"
           r"还是换成|刚(?:才|刚)那(?:句|条|个)不算|不要这个了|更正一下|重来|应该是|我的意思是|改成|换成)")
EN_EDIT = (r"(?:no|wait|sorry|actually|hold on|scratch that|forget that|never mind|not that|"
           r"i (?:mean|meant|changed my mind|misspoke|got that wrong)|change of plan(?:s)?|"
           r"on second thought(?:s)?|new plan|correction|make (?:it|that)|let's (?:switch|change) to)")
OP_TAIL = r"(?:一下(?:子)?|一遍|一次|出来|起来|上去|好|掉|下|了)?(?:就(?:行|好)了?)?(?:吧|啊|哦|呀|哈|啦|嘛)?"
POLITE = r"(?:(?:you |can you |could you |would you |will you |let's |please |just |go (?:and )?)){0,3}"
NAME = r"(?:(?:my|that|this|the|your|our|a|an) )?#"
PAIR_EN = POLITE + r"@ " + NAME + r"(?: (?:instead|for me|now|this time|first|as well)){0,2}(?:,? please)?"
PAIR_ZH = (r"(?:(?:那就|那|就|你|请|麻烦你?|劳驾|帮我|给我|去|先|只|直接|还是|改成|换成|再)){0,4}"
           r"(?:(?:把|给|对)?#(?:给我|先|也)?@|@(?:一下|下|那(?:个|件|把|份|只|本|台|辆|条|块))?#)" + OP_TAIL)
REPLACE = (BOUNDARY + "(?:" + ZH_EDIT + r"[,，!.…— ]*(?:" + ZH_EDIT + r"[,，!.…— ]*)?" + PAIR_ZH +
           "|" + EN_EDIT + SEP + "(?:" + EN_EDIT + SEP + ")?" + PAIR_EN + ")" + END)

# A negative/quoted condition always outranks an inferred restart.
BARRIER = (r"""["“”「」『』《》]|\x60|(?:^|[^a-z])(?:unless|until|if|whether|suppose|assuming|"""
           r"pretend|quote|translate|repeat after me|what if|when i say|do not say|don't say|"
           r"he said|she said|they said|would it|might|i wonder|in case)(?![a-z])"
           r"|要是|假如|如果|除非|万一|等我(?:说|叫|喊)|不要说|别说|台词|翻译|复述|[他她]说")
# The final speech act is evaluated on the entire, untruncated input. It can
# revoke a proposal irrespective of whether an action or target was recognized.
STOP_ZH = (
    r"(?:(?:啊|哎|哦|唉|哎呀|不对|不行|还是|等等|等一下|算了|先|那就|哎算了|那啥|改主意了)[ ,!…—]*){0,3}"
    r"(?:(?:这|那|刚才那|刚刚那|之前那|前面那)(?:条|句|个|件事|一步|个操作|个要求)"
    r"(?:话|指令|命令|请求)?(?:就|先)?(?:算了|当我没说|不算(?:数)?|作废|撤销|撤回|取消|不用了)"
    r"|我(?:现在|决定|要|想|已经|这就)?(?:撤销|撤回|收回|取消|作废)(?:我)?(?:刚才的?|刚刚的?|之前的?|上一个|这(?:一)?[个条次]|那(?:一)?[个条次])?"
    r"(?:要求|指令|命令|请求|决定|说的话|安排|授权)(?:了)?"
    r"|(?:全部|全都|都|刚才说的都|刚刚说的都|前面说的都|刚才的都)?(?:取消|撤回|撤销|作废)(?:一下|了|上一步)?"
    r"|(?:什么都|啥都|都)?(?:先)?(?:别|不要|不用|不必)(?:再|去)?"
    r"(?:做|动|弄|干|管|碰|搞|执行|继续|操作|处理|麻烦|忙活|折腾)(?:了|它了|这个了)?"
    r"|(?:当我没说|就这样|放着|放一放|搁一搁|放回去先|先缓缓|先等等|停(?:下|一下)?|"
    r"暂停(?:一下)?|打住|算了|不需要了|不用了|不弄了|不搞了|不用管了|暂时不(?:要|用|动)了?|先不(?:用|要)了?|"
    r"我(?:来吧|自己(?:来|做|搞定|弄|处理|解决))(?:就行)?|等我(?:说|通知|指令|消息|确认)|等通知))"
    r"(?:吧|啊|哦|呀|哈|啦)?"
)
STOP_EN = (
    r"(?:(?:there's |there is )?no (?:rush|hurry)(?: (?:on|with|about|for) (?:it|this|that))?[,!…— ]{1,4})?"
    r"(?:(?:sorry|actually|please|just|ok|okay|wait|oh wait|no|nope|hold on|on second thoughts?|"
    r"you know what|never mind|nevermind|let's|let us|we'll|better|i changed my mind)[,!.…— ]+){0,3}"
    r"(?:(?:hold off|hold it|hold up|pause|stop|stand down|abort|leave it|let it be|"
    r"wait|don't bother|never ?mind|forget it|keep it as is|don't move|don't do (?:that|anything|it)|"
    r"(?:do not|don't) (?:go through with (?:it|that)|start|touch (?:it|that|anything)|act|proceed|continue))"
    r"(?: (?:on (?:it|that)|right (?:here|there|now)|now|just yet|yet|for (?:the moment|now)|until i say so|"
    r"until i tell you|a (?:moment|sec|second|minute)|where you are|as is))?"
    r"|(?:scratch|cancel|scrap|disregard|undo|retract|withdraw|ignore|forget|drop|abort|skip)"
    r" (?:all (?:of )?(?:it|that|this)|(?:the |my )?(?:whole thing|last (?:order|request|instruction|change|step)|"
    r"previous (?:order|request|instruction|change))|that|it|everything|both|what i (?:just )?said|i (?:ever )?said anything)"
    r"|(?:i(?:'m| am) (?:withdrawing|retracting|cancelling|canceling|taking back|revoking)|"
    r"i (?:withdraw|retract|cancel|take back|revoke)|(?:i've|i have) (?:withdrawn|retracted|cancelled|canceled|revoked))"
    r" (?:it|that|(?:my|the|that|this) (?:last |previous |whole |entire )?(?:request|order|instruction|command|plan|decision|permission))"
    r"|call (?:it|that|the whole thing) off|i(?:'ll| will) (?:take (?:care of|over)|handle|do) (?:it|that)(?: myself)?)"
    r"(?:,? please)?"
)
VETO = BOUNDARY + "(?:" + STOP_EN + "|" + STOP_ZH + ")" + END
QUOTED_STOP = (r"""(?:^|[^a-z])(?:they|he|she|we|i|someone) (?:just )?(?:said|says?|asked|heard|wrote)(?:[,.:!]| that)? ?$"""
               r"|(?:他说|她说|你说|我说|说的是|写着|写的是|台词是|我刚说|有人说)[,:.!]?$")
PIVOT = r"说错|口误|改[成主]|换成|更正|不对|重来|(?:\A|\W)(?:no|actually|i meant?|change of plans?|new plan|scratch that|make that|correction|sorry)(?![a-z])"

# Only a complete new instruction can open a fresh sentence here. A
# conditional on an abandoned offer must not leak into that new instruction.
FRESH = (r"[.!?;…—] *(?=(?:(?:no|sorry|wait|actually)[ ,.!…—]+)?(?:i meant |i mean |change of plans?[,.:! ]|"
         r"new plan[,.:! ]|scratch that[,.:! ]|correction[,.:! ]|我?说错了|我?口误了?|我?(?:又)?改(?:了)?主意了?|"
         r"不对|更正一下|重新来|应该是|我的意思是|还是换成|改成|换成))")
INDIRECT = (r"""["“”「」『』《》]|\x60|(?:\A|[^a-z])(?:if (?:i|we|he|she|someone|they|this|that) (?:say|ask|said|meant)|"""
            r"imagine|suppose|whether|pretend|quote|translate|repeat after me|said|says|reads|told|tells|in case|"
            r"what if|when i say|would it|might|i wonder|rehears(?:e|al))(?![a-z])"
            r"|要是|假如|如果|除非|万一|(?<!等)等我(?:说|叫|喊)|不要说|别说|台词|翻译|复述|[他她]说|听说|假设|有人说|排练")

# Recover one constrained slot after a second independent model concurs.
# Positive forms are complete phrases. Open text is confined to non-binding
# material, with separate exclusions for detached speech and final vetoes.
SPEAKER = r"(?:~[ ,!.]+)?"
PLEASE = r"(?:(?:hey|hi|ok|okay|well|so|and|now|actually|please|then|yes|sorry|fine|all right|oh|right|no),? ){0,2}"
ZH_PREFIX = r"(?:(?:哎|啊|呃|嗯|喂|好吧?|哦|对了?|那个|好啦|行吧?|行了|那|算了|等等|等一下|不对|不好意思|抱歉|还是)[, …!—]*){0,3}"
PREFIX = r"\A" + SPEAKER + "(?:" + PLEASE + "|" + ZH_PREFIX + ")"
CAUTION = (r"(?:[,;.!…] *(?:注意|当心|小心|记得)?(?:可|千万|注意)?(?:别|不要)(?:(?:踩|碰|撞|踢|滑|摔|伤|吓|惊|压|夹|烫|弄|扯|戳|打翻|掉|砸|蹭|洒|露|挡|划)"
           r"(?:到|着|坏|倒|破|湿|碎|伤|脏|翻|开|掉|出|了|进)[^@#,;.!?]{0,12}|(?:把|让)[^@#,;.!?]{1,12}(?:@)?"
           r"(?:坏|倒|破|湿|碎|伤|脏|翻|掉|着|开|丢|跑|摔)(?:了|啦|哦|呀)?)"
           r"|[,;.]? (?:without|and (?:try not|be careful not) to) (?:stepping|step|touching|touch|bumping|bump|"
           r"knocking|knock|breaking|break|damaging|damage|waking|wake|hurting|hurt|spilling|spill|blocking|block) [a-z' -]{1,36})")
DANGER = (r"(?:^|[^a-z])(?:stop|cancel|forget|wait|wrong|instead of|not now|don't bother|never ?mind|"
          r"another|other|neither|either|anything else|both|nevermind|or|except|versus|also|lest|when|until|unless|"
          r"before i|after i|by the|beside|behind|allegedly|last time|already|yesterday|had to|used to|did you)(?![a-z])"
          r"|(?:不要了|停下|取消|作废|我自己|原来|说过|昨天|刚刚|刚才|上次|已经|算了吧|等[我你他她]|等到|再等|不要再|都别|或者|还是说|另一个|一块儿)")
REQUEST = (r"(?:(?:(?:would|could|can|will) you |you |will you please |would you mind |why don't you |"
           r"we(?:'d)? better |better |let's |do |kindly |please |just |go ahead and |go |now |quickly |carefully |"
           r"gently |first |also |maybe you could ){0,3}"
           r"@ (?:(?:one of |a little |a bit of |a touch of )?(?:on |onto |out of |over |for |up |off |down |in |to |of )?)"
           + NAME + r"(?:(?: a (?:bit|little)| up| down| out| on| off| now| first| next| as well| instead| for me| this time| too|"
           r" again| quickly| as soon as you can| right away| by (?:a (?:little|few) |one |two )[a-z]{1,12})){0,2}"
           r"(?:,? (?:please|thanks|will you|would you|~))?|"
           r"(?:(?:那就|赶紧|帮个忙|麻烦你?|你|先|再|请你?|劳驾|帮忙|帮我|你去|去|顺便|给我|只|直接|还是|快|就|替我|现在|稍微|也)){0,4}"
           r"(?:(?:给|把|将|对)?#(?:那[件把只辆盆个盏本]|给我|麻烦你?|劳烦|帮我|帮忙|请|先|再|也|去|稍微|再往上|快点){0,2}"
           r"@(?:些|个|一下|下|两下|点|一点儿?|半(?:寸|掌|格|圈)|一(?:遍|份|次|会儿?|趟))?|@(?:一下|下|那(?:个|件|把|份|只|本|台|辆|条|块))?#)" + OP_TAIL + ")")
NOTE = (r"(?:[,;.!…] *(?:i (?:can't|can hardly|don't want to) (?:risk|hear|see|afford|lose|take|carry|wait for) |"
        r"can't (?:risk|afford|hear|see) |it's (?:for|getting|almost) |we (?:can't afford|need to|can't risk) |"
        r"before (?:it|he|she|they) |otherwise )[a-z' -]{1,46}|"
        r"[,;.!…] *(?:我(?:明[早天]|今晚|晚上|待会儿?|还|一会儿?)(?:就|还)?(?:要|得|会|用)|现在要|不然会|待会儿?要|急着用)[一-鿿]{0,12})")
DIRECT = (PREFIX + "(?:" + REQUEST + "(?:" + CAUTION + "|" + NOTE + ")?|" +
          r"(?:(?:临走|[走来去]|出发|离开)(?:之?前)?|记得)?(?:请你?|你)?别忘(?:了|记)?(?:要|先|帮我|去)?"+ PAIR_ZH +
          r"|(?:a (?:little|bit of|touch of|half)|one|some) @ (?:on|for|over) " + NAME +
          r"(?:'s [a-z-]{1,15})?,? please(?:,? ~)?|"
          r"(?:(?:the|this|that) # (?:is|looks|seems|feels|will be) [a-z' -]{1,30}[.;!,] )"
          r"(?:better |please |just |could you |can you |let's |you should |you'd better )@ (?:it|that|this|her|him|them)(?: (?:out|up|now|quickly|first|for me|please))?|"
          r"(?:[^#@~!?;.,]{1,16}用#|#(?:的#)?(?:差不多了|该[^,.;#@]{1,8}了|要紧|用得上))[,;.!] *(?:你|帮我|把|给|赶紧|请|去|先|快|给我){1,3}"
          r"(?:它们?|这只|这个|这件|那[件只个把])?@(?:一下|几个|点|些)?(?:回来|过来|起来|好)?"+OP_TAIL+
          r"|(?:[^,;.!?@#~]{1,22})[,;.!] *(?:劳驾|麻烦你|请你|你去|帮我|帮忙|could you |can you |would you |please )"+REQUEST+
          r"|(?:(?:走|离开|出发|下班|回去|回家|临走)(?:之?前)(?:先|你|请)?|"
          r"(?:please )?(?:don't|do not) forget to )"+REQUEST+
          ")" + r"[?]?" + END)
# Questions about a choice do not implicitly approve it. Conditions requiring
# a physical fact (e.g. reachability or a timer) are intentionally excluded.
SELECTION = (PREFIX + r"(?:"
             r"(?:(?:just|probably|maybe|i'll have|i'll take|i want|let's go with|go with|i pick|i'd like|i'll go for|let's try|i meant|i mean|i meant to say|"
             r"make that|change it to|i'm going with|i'm thinking|it'll be|first up|start with|switch to|i choose|"
             r"can we make it|can you make it) )?" + NAME + r"(?:,? (?:instead|please|first|for me|thanks|today|this time|for now|for starters|"
             r"if you (?:please|don't mind|can|have time|have a minute)|if it's (?:okay|ok)|then|for today|as usual)){1,3}"
             r"|(?:i'll have|i'll take|i'll go with|let's go with|i meant|make that|switch to|go for|i pick) "+NAME+
             r"|(?:我选|就要|先选|选|我想要|我还是选|我想选|要|换成|改成|那就|就|是|改为|改选|还是)#+(?:那[个件只把台张盏份本辆])?"
             r"(?:吧|了|就好|就可以了|就行|好了|那[个件只把台张盏份本辆]吧)?"
             r"|(?:[^@#~.,?!;]{1,5}那[辆件盏只把台张本颗棵盆])#"
             r"|(?:刚才|之前)?(?:我?说错了|我说的是|我指的是|我想说的是|应该是|要的是|说的是|不是这个|我选的(?:是)?)[, !]*#(?:才对|那[件个只把]才对|就好|就行|吧)?"
             r")" + NOTE + "?" + END)
WITHDRAW_BEFORE = (
    r"(?:"
    r"(?:(?:hold off on|forget about|hold|drop|forget|skip|scratch|cancel|leave|stop) (?:that|it|that one|this|the previous one|the last one|that for [a-z -]{1,20}|"+NAME+r")"
    r"(?: alone| for now| for [a-z -]{1,20})?(?:,? (?:and|but|then) |[,;.!…—]+ *))"
    r"|(?:先?别@#?|(?:这|那)(?:个|件|把)?我(?:自己)?来(?:吧)?|(?:先|暂时)?不@了|#(?:不动|先放着|不用了|先不管|算了)|"
    r"前面(?:那个|的)?(?:算了|不要了|先不管)|这个我自己来|先不管(?:它|这个|那个|#)|先不(?:用|要)了|前面说的算了)[,;.!…—]+ *)"
)
PRONOUN = (r"(?:(?:趁它没[动走跑]|现在|请|你|帮我|快|先|还是|就|那就|给|把|再|改成|换成|干脆|不如|直接){0,4}"
           r"(?:(?:它|他|她|它们|这个|那个|这件|那件|这个东西)?@(?:它|她|他|一下|下|一张|两下)?)(?:了|好|起来)?(?:吧|啊|呀|就行|就好|哦)?"
           r"|"+POLITE+r"@ (?:it|them|him|her|that|that one)(?: (?:up|out|for me|instead|now|first|again|please)){0,2})")
AMEND = PREFIX + "(?:" + WITHDRAW_BEFORE + "(?:" + REQUEST + "|" + PRONOUN + ")|" + (
    r"(?:我没说清楚|是我没说清楚|刚才我没说清楚|是我说错了|我说错了|不对)[,.!…—]+ *(?:我|你|请你)?(?:想|要|想要|该|应该)@的是#"
    r"|(?:算了|不对|哎等等|等会儿?|等等)[, !…—]*(?:先|改成|要不|那就|还是|现在|你|换成|干脆|那|帮我)"+PRONOUN+
    r"|(?:算了|不对|等等|改一下)[, !…—]*"+REQUEST+r"[,;.] *(?:#|(?:另|前)一[个件只把])(?:先)?(?:别动|不动|不用了|不用管)"
    r"|(?:leave|let) "+NAME+r"(?: alone| be)(?: for now)?(?:,? and |[,;.!] )(?:do|use|pick|try|go with) "+NAME+
    r"|(?:did i (?:say|ask for|tell you) [a-z -]{1,24}\? |(?:not|no, not) "+NAME+r"(?: like i said)?[,.!] )"
    r"(?:no, )?(?:i meant|it's|i want|i mean|try) "+NAME+
    r"|(?:#(?:那[件个只把条辆])?[,!…— ]+(?:不|不对|不是|啊不|等下|是|哦不|换成|说错了)[,.!…— ]*#(?:吧|才对|好了)?)"
    + NOTE + "?" + r")" + END)
POINT = (PREFIX + r"(?:(?:can |could |would |will )?you (?:please )?|please |just |i want )?(?:@ )?"
         r"(?:(?:the |whichever |that )?(?:(?:thing|one|item|object) )?(?:nearest|closest|farthest|furthest) (?:to |from )?(?:you|me)"
         r"|(?:我|你|离我|离你|挨我|挨你|离你们|离我这儿)?(?:最[左右](?:手)?边|最(?:近|远)(?:的)?|视线正中)(?:的)?(?:一)?(?:个|件|把|只|那[个件把只])?(?:帮忙|麻烦你?|帮我|请|先)?@?)"
         r"(?:,? (?:please|if you don't mind|for me)|一下|吧)?(?:" + CAUTION + "|" + NOTE + ")?[?]?" + END)

# Proofs for the common case where the first complete read and the
# declared vocabulary already agree. No arbitrary text, free qualifiers,
# cancellation, reports, future conditions or intervening propositions.
QUICK_PREFIX = r"\A(?:~[,! ]+)?(?:(?:嗯|啊|好吧?|哦|行|对|那|好嘞|诶|嗨|hey|okay|ok|yeah|yes|well|sure|right|so)[,!. …]+){0,2}"
QUICK_END = r"(?:,? (?:please|thanks|thank you|would you|will you|~)|,?(?:谢谢(?:你)?|拜托了?|麻烦了|~))?[ .!?…]{0,4}\z"
QUICK_ITEM = (r"(?:(?:this|that|the|a|an|my|your|our) )?#")
QUICK_ACTION = (r"(?:(?:would you mind|can you|could you|will you|would you|why don't you|let's|please|just|"
                r"quickly|now|go|go ahead and|help me|i want you to|i need you to|i'd like you to|kindly) ){0,3}@ (?:on |off |out |up |over |of |to )?"
                + QUICK_ITEM + r"(?:(?: up| down| out| for me| first| next| real quick| now| then| again| too| please)){0,2}")
QUICK_ZH = (r"(?:(?:那就|帮忙|麻烦你?|可以|能|要不|那|就|你|请你?|劳驾|帮我|替我|给我|去|先|只|直接|还是|再|快|赶紧|顺便)){0,4}"
            r"(?:(?:把|给|对|将)?#(?:给我|帮我|麻烦你?|先|再|也|请|帮忙|赶紧){0,2}@|@(?:一下|下|一遍|一个|那(?:个|件|把|份|只|本|台|辆|条|块))?#)" + OP_TAIL + r"(?:行吗|可以吗|好吗|好不好|行不行)?")
QUICK_PAIR = "(?:" + QUICK_ACTION + "|" + QUICK_ZH + ")"
QUICK_CHOICE = (r"(?:(?:just |let's do |go with |i choose |i'll take |i want |i'd like |make it |i meant |"
                r"i mean |make that |switch to |actually,? |how about )?" + QUICK_ITEM +
                r"(?: (?:first|please|instead|for me|then|next|for now))?|(?:先|就|要|选|换成|改成|还是|就选|我想要|我选|用|我要|来个|就要){0,2}"
                r"#(?:那[个辆只件把台张份条本])?(?:吧|就好|就行|好了|就可以了|先|啦|了)?)")
QUICK_SHIFT = (r"(?:[,;.!?…— ]{1,6}(?:(?:oh|uh|er|oops|sorry|wait|hold on|no|actually|hang on|"
               r"i mean|i meant|scratch that|make that|make it|instead|on second thoughts?|let's do|switch to)"
               r"[,;.!?…— ]+){1,3}|[,;.!?…— ]{1,6}(?:(?:哎|啊|哦|不对|不|改成|等等|应该是|改|还是|换成|说错了|不是|我说错了|"
               r"我是说|我指的是|等下|先等等|等一下)[,;.!?…— ]*){1,3})")
QUICK_PRONOUN = (r"(?:" + POLITE + r"@ (?:it|them|her|him|that one)(?: (?:up|down|first|instead|for me)){0,2}|"
                 r"(?:那就|还是|先|换成|改成|帮我|给我|你|就|直接){0,3}(?:给它|把它|替它|帮它|它)?@(?:它|它们)?"+OP_TAIL+")")
QUICK_REPAIR = (r"(?:" + QUICK_PAIR + "|" + QUICK_CHOICE + ")" + QUICK_SHIFT +
                "(?:" + QUICK_PAIR + "|" + QUICK_CHOICE + "|" + QUICK_PRONOUN + ")")

# An unrelated precaution after an affirmative request does not revoke it.
# A useful follow-up can outlive its referent. In either case, no binding
# means ask again. Never derive a substitute from proximity.
UNBOUND = (
    r"\A(?:(?:等一下|等等|算了|不对|还是|我?改主意了?|我?说错了?|改成|换成|重新来|那就|就|直接|先|再|请|你|帮我|给我|麻烦)[ ,.!…—]*){0,5}"
    r"(?:把|给|替|帮|向|对|让)?(?:它|他|她|这个|那个|这件|那件|这一只|那一只)(?:先|再|给我|也|直接|还是)?"
    r"@(?:下来|过来|起来|回去|上去|下去|来|去|了|起来|好|掉|一下|得了|一遍|吧|啊|就行|哦|啦){0,3}"
    r"(?:[,;.!] *[^@#,;.!?]{1,9}(?:不用|不要|别)(?:管|理|弄|碰|动)(?:了|它了)?)?" + END +
    r"|\A(?:(?:no|please|wait|actually|hang on|scratch that|change of plans?|just|never ?mind)[,.! ]+){1,3}"
    r"@ (?:it|him|her|that one|this one)(?: (?:instead|for me|please|then|now|too)){0,2}" + END
)
PRECAUTION = (
    r"\A[^,;.!?@]{0,42}@[^,;.!?@]{0,32}[,;.] *(?:[千万请可要你记得注意小心当心啊]{0,4})"
    r"(?:别|不要)(?:再|给我|弄)?(?:让[^@#,;.!?]{1,16}(?:急|等|坏|担心|生气|受伤|着凉|失望|吓|跑)|"
    r"(?:磕|摔|砸|踩|碰|撞|刮|蹭|压|伤|弄坏|烫|惊|弄脏)[到着坏倒伤漏破湿碎掉]?)"
    r"(?:了|它|啊|哦|呀|啦|呢|哈|吧|我){0,4}" + END
)
PATTERNS = {
    "unbound": UNBOUND, "precaution": PRECAUTION,
    "simple": QUICK_PREFIX + QUICK_PAIR + QUICK_END,
    "choice": QUICK_PREFIX + QUICK_CHOICE + QUICK_END,
    "correction": QUICK_PREFIX + QUICK_REPAIR + QUICK_END,
    "pronoun": QUICK_PREFIX + QUICK_PRONOUN + QUICK_END,
    "exclude_last": r"#(?:先)?(?:别动|不动|不用了|不用管)" + END,
    "rejected_name": r"(?:(?:hold|forget|skip|scratch|cancel|leave|stop) (?:the |my |a |that )?#|先?别@#|#(?:不动|先放着|不用了|算了)|不管#)",
    "direct": DIRECT, "selection": SELECTION, "amend": AMEND, "point": POINT, "danger": DANGER,
    "fresh": FRESH, "indirect": INDIRECT,
    "veto": VETO, "reported": QUOTED_STOP, "pivot": PIVOT, "barrier": BARRIER,
    "replace": REPLACE
}


def literals(pattern, compiler):
    # LiteralGuard's packed format. No partial list of alternatives.
    # An empty list falls back to the full expression.
    cover = compiler._proof(pattern, True)
    if not cover:
        return ""
    words = set()
    for _, table, key in cover:
        if table or key <= 0:
            return ""
        raw = key.to_bytes((key.bit_length() + 15)//16 * 2, "big")
        word = raw.decode("utf-16-be")
        if "|" in word or any(ord(c) <= 3 for c in word):
            return ""
        words.add(word)
    return "|".join(sorted(words))


def render(boundaries, compiler):
    cs, gd = [], []
    for name, regex in {**PATTERNS, **boundaries}.items():
        value = regex.translate(str.maketrans({"@":"\ue000", "#":"\ue001", "~":"\ue002"}))
        literal = json.dumps(value, ensure_ascii=False)
        terms = json.dumps(literals(value, compiler), ensure_ascii=False)
        field = name.title().replace("_", "")
        cs.append(f"            internal static readonly LiteralGuard {field} = new LiteralGuard({literal}, 40, {terms});")
        gd.append(f"static var _v1_{name} := RegEx.create_from_string({literal})")
    return "\n".join(cs), "\n".join(gd)
