"""End-of-turn evidence that the speaker is not issuing a present command."""


def patterns(g):
    end = r"[ .!?,…—;]{0,7}\z"
    zh_end = r"(?:啊|呀|哈|啦|嘛|呢|哎|而已|罢了|哦|了|的|吧){0,2}" + end
    here = r"(?:\A|[,!.?;:…—-] ?)"
    speech = r"(?:(?:i|we)(?:'m|'re| am| are| was| were) |i (?:have been|was) )?"
    soft = r"(?:(?:still|really|just|only|simply|merely|actually|literally|strictly) ){0,3}"
    who = r"(?:这(?:一)?句(?:话)?|那(?:一)?句(?:话)?|这个|那个|这|那|刚才(?:说的|那句)?|我|我们|我刚才|我这儿?|我说的|那是|这算)?"
    prose = r"(?:说|念|读|对|背|试|练|背诵|排练|练习|引用|照念|复述|重复|模仿|朗读|测试|试读|举|演)"
    noun = r"(?:台词|剧本|原话|对白|一段话|句子|例子|示例|演示|演习|排练|对话|口令|文案|文本|字幕|语音|指令)"
    # This prefilter never decides anything. Keep it broad enough to cover
    # inflections and sentences with no first-person subject.
    return {
        "stance_hint": g.Presence(
            r"quot|script|practi|rehears|recit|repeat|read|imitat|acting|jok|teas|kidd|pretend|"
            r"demo|example|line|test|mock|fiction|drill|hypothetic|play|messing|fool|sample|sarcas|seriou|fun|"
            r"decid|hesitat|sure|uncertain|think|thinking|choos|picked|made up|making up|haven't|settled|"
            r"command|order|instruct|permission|forbidden|allowed|authori|request|"
            r"台词|剧本|对白|念|读|练|演|试|引用|复述|重复|模仿|举|说|示|对话|口令|文|字幕|语音|指令|"
            r"玩|闹|逗|骗|假|随口|随便|真|决定|定|想|选|犹豫|考虑|纠结|主意|许可|命令|授权|禁止|不能|不准|不许|没",
            r"off[ -]limits", r"role.?play",
        ),
        "framing": (
            here + r"(?:(?:sorry|oops|ha|nah|oh|actually|wait|well|no|hey)[,!. ]{1,3})?"
            + r"(?:" + speech + soft
            + r"(?:(?:quoting|reading|rehearsing|practicing|practising|reciting|repeating|testing|imitating|acting out|role[ -]?playing|mocking|pretending|demonstrating|playing)"
            + r"(?: (?:a|an|the|my|his|her|their|our|that|this|some|your|from|off|out|through|of|voice|book|stage|script|one|game|sample|line|example|text|dialogue|test|old|next|last|bit|part|lines|words|character|dialog|orders?|commands?)){0,6}"
            + r"|(?:joking|teasing|kidding|messing (?:around|with you)|playing around|fooling around|not serious)(?: (?:about|with) (?:that|it|you))?)"
            + r"|(?:(?:this|that|it)(?:'s| is| was)|those (?:are|were)) " + soft
            + r"(?:(?:a|an|the|my|our|his|her|their) )?(?:joke|line|quote|example|test|sample|demo|rehearsal|drill|script|fiction|hypothetical|sarcasm|role[ -]?play)"
            + r"(?: (?:from|in) (?:the |a |my )?[a-z-]{2,18})?|just for fun|(?:don't|do not) take (?:that|this|it|me) seriously)"
            + end + r"|" + here + who + r"(?:可|其实|刚才|也|就|只|只是|是|算是|还|是在|在|随便|随口|照着|正|不过|跟你|给你|并){0,4}"
            + r"(?:" + prose + r"(?:一|个|段|下|句|着|说|那|这|原|书里|上|的){0,4}" + noun + r"|"
            + r"(?:一句|一段|一场|个|说个|对|背|排练|玩笑|一个|一次|说着|说说)?(?:台词|剧本|对白|举例|演示|演习|排练|测试|开玩笑|玩笑|玩|玩的|闹着玩|逗你(?:玩)?|骗你|说说而已|假设|举个例子)|"
            + r"(?:别|不要)当真|没当真|不是真的|并?没(?:有)?当真|不算数)" + zh_end
        ),
        "undecided": (
            here + r"(?:(?:but|and|though|wait|hang on|actually|sorry)[, ]{1,2})?"
            + r"(?:" + speech + soft + r"(?:deciding|undecided|unsure|uncertain|not (?:quite )?sure|"
            r"hesitating|not ready|making up (?:my|our) mind|thinking(?: it over| about it)?|choosing)"
            r"|(?:i|we) (?:still )?(?:(?:can't|cannot) (?:decide|choose|pick)|(?:haven't|have not) (?:quite )?"
            r"(?:picked|decided|settled|made up (?:my|our) mind)))"
            r"(?: (?:yet|about (?:it|that)|which one|for sure))?" + end
            + r"|" + here + r"(?:我|你|我们|但|可|还是|其实|不过|暂时|还|先|只是|也|都|自己|现在|现阶段|目前){0,5}"
            + r"(?:没(?:有)?(?:完全|最终|真|正式)?(?:选好|决定(?:好)?|确定|想好|拿定主意|想清楚|考虑好|定下来)|"
            r"不确定|拿不定主意|(?:在|正|还在|正在|有点)?(?:犹豫|纠结|考虑中?|想想)|没想明白)" + zh_end
        ),
        "no_authority": (
            here + r"(?:" + speech + soft + r"(?:giving|issuing|making) no (?:more )?(?:orders?|commands?|requests?|instructions?)"
            + r"|(?:(?:i|we)(?:'m|'re| am| are) not (?:giving|issuing|making) (?:any |a |an )?|"
            r"(?:that|this|it)(?:'s| is| was) (?:really )?(?:not (?:a |an )?|no ))(?:orders?|commands?|requests?|instructions?)"
            r"|(?:(?:it|this|that)(?:'s| is)|(?:they|these|those)(?:'re| are)) "
            + soft + r"(?:off[ -]limits|forbidden|not (?:allowed|permitted|authorized|authorised))"
            r"|(?:you|we) (?:do not|don't) have (?:my |the )?(?:permission|authorization))" + end
            + r"|" + here + who + r"(?:可|也|根本|真|又|并|都|还|完全|绝对|明明|其实|从来|不是|可不){0,4}"
            r"(?:没(?:有)?(?:这么|这样|那样|真|真的)?(?:说过?|要求|同意|授权|批准|许可|下(?:达)?(?:这个|过|任何|这条)?(?:指令|命令))|"
            r"(?:算不上|不算|并非|不是)(?:什么|真的?|一个|一条)?(?:命令|指令|请求|授权)|"
            r"(?:不允许|禁止|不能|不许|不准)(?:这样|这么|现在)?(?:做|操作|执行|动|碰|用|拿|选择))" + zh_end
        ),
        "fresh_pair": (
            g.START + r"(?:(?:wait|no|oops|my bad|sorry|i meant|actually)" + g.SEP + r")?"
            + r"(?:please )?(?:do not|don't|never) @ " + g.EN_ART + r"#" + g.SEP
            + r"(?:instead,? |just |please )?@ " + g.EN_ART + r"#(?: instead| then| please)?" + end
            + r"|" + g.START + r"(?:(?:我说错了|我弄错了|等会儿?|不对|刚才说反了|改一下|先别急)[,!;.])?"
            + r"(?:先|你|请|就)?(?:别|不要|不用)@#(?:了|了啊)?[,;.!](?:改成|换成|还是|只要|直接|就|只)?@#(?:吧|就行|就好|好了|啊)?" + end
        ),
    }
