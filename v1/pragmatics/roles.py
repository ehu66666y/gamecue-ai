"""Who has the job? Match only complete, masked allocations of work.

@ is a registered verb, # a visible reference, ~ a host address. The
reader owns exactly one actor and cannot atomically commit two targets.
"""
def patterns(g):
    begin = g.START
    end = r"[.!… ]{0,5}\z"
    qend = r"[.!?… ]{0,5}\z"
    split = r"[,.!;…—]{1,3} ?(?:and |while |then |but |然后|而|但是|不过)?"
    # Verbs must stay with their own argument. The other clause cannot
    # supply either a missing noun or a missing action.
    one = r"@ " + g.EN_ART + r"#(?: (?:please|for me|now|instead|quickly))?"
    do = r"(?:请|麻烦|赶快|赶紧|帮我|给我|先|快|就|现在|去|来|负责|直接){0,3}(?:@#|(?:把|给)#@)(?:吧|一下|就行|好了)?"
    you = r"(?:you (?:go (?:and )?|just |please |can )?" + one + r"|你" + do + r")"
    mine = (r"(?:(?:i'll|i will|let me|i can|i'm going to|we'll|we will) "
            + r"(?:(?:just|go|also|then) ){0,2}" + one + r"|我(?:们)?(?:自己|来|会|来负责|负责|去|准备|打算)" + do + r")")
    duties = r"(?:keep watch|stand guard|watch (?:out|your back|mine)|cover you|take (?:care of )?the rest|wait (?:here|outside)|stay (?:here|back)|be on (?:guard|lookout))"
    cover = (r"(?:(?:i'll|i will|let me|i can|we'll|we will) " + duties
             + r"|我(?:们)?(?:会|自己|来|去|负责)?(?:守着|守在这儿?|放哨|望风|掩护你?|看着点?|跟着|在这儿?等|等你|断后|看住后面))")
    fresh = r"(?:(?:please |just )?" + one + r"|你?" + do + r")"
    # Full-match recoveries apply only after speaker changes or an explicit
    # retraction followed by a new, syntactically complete replacement.
    restate = (r"(?:no[,! ]{1,3})?(?:stop|scratch that|cancel that|wait|hold on|don't)"
               + split + r"(?:(?:instead|actually|please)[, ]{1,2}" + one
               + r"|@ " + g.EN_ART + r"# instead)")
    prefix = (r"(?:不开玩笑了?|开玩笑的|说正经的|不闹了?|认真(?:的|了)|说真的|玩笑到此为止|"
              r"(?:我(?:的)?|咱们的?)?(?:队友|同伴|搭档|朋友|队长|伙伴)(?:已经|刚|刚刚|突然)?(?:不在|掉线|断线|离开|退出|走开|走|下线)了?|"
              r"(?:no more jokes|jokes? aside|seriously|all kidding aside|(?:our|my) (?:partner|teammate|friend) (?:is gone|left|disconnected|went offline)))")
    single = r"(?:[,!;.] ?(?:you " + duties + r"|你(?:先|来|负责)?(?:放哨|望风|掩护我?|看着点?|等着|等我|别动|断后)))?"
    address = r"(?:[小老阿大][\u3400-\u9fff]{1,3}|(?:队长|队友|同伴|朋友|老师|队员|搭档|伙伴))"
    person = r"(?!(?:you|we|they|that|it|this|let|who|what|where|when|if|there|here|someone|he|she)')[a-z][a-z-]{1,20}"
    present = (r"(?:" + person + r"(?:'s| is| will be| will| can) " + one
               + r"|[他她](?:们)?(?:来|负责|去|会)?(?:把|给)?#@"
               + r"|(?:[小阿老大][\u3400-\u9fff]{1,3}|[他她]们?)(?:负责|去|来)?(?:给#@|把#@|@#)"
               + r"|#(?:由|归|让|交给)(?!你|您)[\u3400-\u9fff]{1,5}(?:去|来|负责)?@)")
    work = r"(?:[.;,] (?:while |and )?| (?:while|and) |[,;.])"
    # The unmapped duty is carried by the speaker. Reject controls or
    # conditional language and require a complete command on our side.
    extra = (r"(?:i'll|i will|let me|we'll) (?:finish|start|keep|continue|be busy|go|begin|carry on)"
             r" (?:[a-z]{2,16}ing )(?:the |our |those |this |that )?#")
    return {
        # Only a lexical filter. An expression inside a mapped name is
        # invisible to the semantic checks below.
        "roles_hint": g.Presence(
            r"i'll|we'll|i'm |"
            r" instead|leave |together|both | and |jok|kidd|serious|disconnected|offline|"
            r"我|玩|闹|正经|认真|说真|队|朋友|搭档|同伴|伙伴|老师|小|老|阿|大|一起|同时|和|跟|还有|以及|"
            r"那边|这边|附近|那儿|那片|那首|那个|那块|那段|让它|保持|照旧|原样|别动|别碰|别管|不用管|你|一块|都|与|、|keep ",
            r"(?<![a-z])(?:i|we|let me|want me|you|can|could|may|shall|would|should) ",
            r"那里的?",
            r"\A[a-z][a-z'-]{1,20}[,!]",
        ),
        "keep_state": (
            r"(?:\A|[,.!;…—] ?)(?:(?:等一下|等等|等下|算了|哎|慢着|不对|停|不)[,.!… ]{0,3})?"
            r"(?:(?:还是|就|先|暂时|直接){0,2}(?:让它|让它们|保持|让它保持|保持它)(?:先|就|都|继续)?"
            r"(?:原样|现状|不动|开着|关着|停着|亮着|灭着|放着|待着|在那儿?)|(?:还是|就|先)(?:保持原样|照旧|原样别动))"
            r"(?:吧|好了|就行|算了)?" + qend
            + r"|(?:\A|[,.!;…—] ?)(?:(?:wait|no|actually|oh|stop)[,.! ]{1,3})?"
            r"(?:just )?(?:leave|keep) (?:it|them|that) (?:alone|as (?:is|it is|they are)|where (?:it is|they are)|untouched|unchanged|the way (?:it is|they are))" + qend
        ),
        "your_part_first": (begin + you + split + mine + end
                            + "|" + begin + you + work + "(?:" + present + "|" + extra + ")" + end),
        "your_part_last": (begin + mine + split + you + end
                           + "|" + begin + present + work + you + end),
        "outside_team": (begin + "(?:" + mine + work + present + "|" + present + work + mine + ")" + end),
        "wrong_voice": (
            r"\A(?!(?:yes|yep|yeah|now|next|ok|okay|hey|well|please|hello|hi|finally|actually|really|then|look|listen|"
            r"seriously|instead|also|first|second|so|right|again|sorry|thanks|alright|sure|wait|stop|no|quick|hurry|"
            r"fine|alrighty|great|oh|um|uh|surely|kindly|maybe|but|and|nah|anyway|urgent|good|quickly|cool|"
            r"oops|oopsie|ugh|yikes|gosh|gee|wow|whoa|hmm|phew|ouch|uhh|er|erm|hey|yo|aha|huh|ah|alright|alas)[,!])"
            r"[a-z][a-z'-]{1,20}[,!] (?:(?:can|could|will|would|won't) you |(?:please |you |go ahead and )?@ )"
            r"[^~.!;?]{0,82}" + qend
            + r"|\A" + address + r"[,!] ?(?:能不能|可以|能|要不要|来|会|可不可以|劳驾|试试|给|帮忙|替我|请问)[^~.!;?]{0,74}" + qend
        ),
        "own_work": (begin + r"(?:(?:i(?:'ll| will| can| am going to)|we(?:'ll| will| can)) (?:just )?" + one
                     + work + r"you (?:go |can |just |please )?[^@#~!?.,;]{2,44}"
                     r"|(?:#我(?:负责|来|自己|去)@|我(?:自己|来|去|负责)(?:给#@|把#@|@#))"
                     + work + r"你(?:们)?(?:先|去|来|负责|就|帮我)[^@#~!?.,;]{1,20})" + end),
        "your_part_only": (begin + you + split + cover + end + r"|" + begin + prefix + split + fresh + end
                           + r"|" + begin + cover + split + you + end),
        "other_untouched": begin + fresh + split + r"(?:(?:please )?leave " + g.EN_ART + r"# alone|#(?:不用管|别管|别碰|别动|保持原样)(?:了)?)" + end,
        "new_job": begin + r"(?:please )?" + one + split + restate + end,
        "speaker_task": (
            begin + mine + single + qend
            + r"|" + begin + r"(?:(?:can|could|should|shall|may|would|do) i|(?:should|shall|may|do) we|(?:do you )?want me to|(?:do you )?need me to|would you like me to) "
            r"(?:(?:also|just|go|still|maybe|please|safely) ){0,3}@ [^@~,.!;]{1,86}" + qend
            + r"|" + begin + r"(?:(?:想|要|需要|想让|让|用|要不要|用不用|需不需要)我(?:帮你|替你|给你|自己)?"
            r"|我(?:们)?(?:自己)?(?:可以|应该|能不能|能|可不可以|可否|要不要|该不该|是否能|可以自己))(?:去|来|先|把|现在){0,2}"
            r"(?:@#|#@)(?:吗|么|嘛|不|呢|吧|啊|好吗|可以吗)?" + qend
        ),
        "other_task": (
            r"\A" + address + r"[,!] ?(?:你|请|帮|麻烦|快|现在|先|去|给我|把|@)[^~]{0,92}" + qend
            + r"|\A" + address + r"(?:负责|打算|准备|自己|要去|已经|决定)(?:先|去|把|来|要){0,2}"
            r"(?:#?@#?)(?:了)?(?:[,.;] ?我(?:来|去|会|负责|准备)[^~@#,.!?;]{1,24})?" + qend
        ),
        "joint_objects": (begin + r"[^@#]{0,40}#(?:和|跟|还有|以及|与|、)#(?:,? ?(?:一起|一块儿?|同时|全都?|都|统统|一并))?@[^@#]{0,7}" + qend
                          + r"|" + begin + r"[^@#]{0,40}@[^@#]{0,14}#(?:和|跟|还有|以及|与|、|,? (?:and|plus|as well as) " + g.EN_ART + r")#"
                          r"(?: together| both| at (?:once|the same time)| too| please|都|一起|吧|一下)?" + qend),
        "topic_observation": (begin + r"#(?:那边|这边|附近|那块|那一片|那片|那儿|那里的?|那首|那段|那个)"
                              r"[^@#~!;?,.]{0,18}(?:有|真|好|太|多|少|在|了|挺|好像|居然|怎么|看着|看起来|听起来)"
                              r"[^@#~!;?,.]{0,14}" + qend),
    }
