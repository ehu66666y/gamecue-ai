"""Recover bounded continuations against a *live* topic and the game's own terms.

The negative verb, prior action and requested action are separate slots. A
rejected fragment cannot supply a verb. A classifier alone supplies no name.
"""


def patterns(g):
    head = g.START
    break_at = r"[,.!;…—]{1,5} ?"
    end = r"(?:一下|就成|就行|就好|得了|就可以|好了|吧|啦|啊|了){0,2}[.!… ]{0,4}\z"
    prompt = r"(?:麻烦你?|劳驾你?|请你?|帮我|替我|先|就|只|还是|那就|直接|换成|改成|改为|只要|再){0,3}"
    verb = r"([一-鿿]{1,4})"
    negative = r"(?:(?:先|还是|千万|暂时|现在)?(?:别|不要|不必|不用))"
    prior = r"(?:(?:我)?(?:改主意了|改一下|想了想|说错了|换一下|等下|等等|不对|还是|算了)" + break_at + r")?"
    amend = r"(?:actually|no|wait|hang on|hold on|on second thought|scratch that|changed my mind)"
    return {
        "resume_hint": g.Presence("scratch |scrap |drop |forget |cancel |instead| on | in |别|不要|不必|不用|"
                                  "再来|再给|再要|再整|换|来一|以后|回头|待会|稍后|之后|晚点|个|一下|一遍"),
        "operator_shift": (
            head + r"(?:(?:please )?(?:scratch|scrap|drop|forget|cancel) (?:the|that|my) @"
            r"(?: idea| plan| bit| part| request| thing)?" + break_at + g.EN_DIRECT +
            r"@ (?:this|it|that|that one|this one)(?:,? (?:all )?(?:by itself|on its own|instead|for me|now))?)" + g.END
        ),
        "defer_prior_operator": (
            head + prior + prompt + r"(?:给|帮|替|对|把)?(?:它|他|她|这个|那一个|那个)@(?:一下|吧|好了)?"
            + break_at + r"@(?:这件事|的事|的事情|那件事|什么的|的部分|这一步)?(?:还是|就|先)?"
            r"(?:以后|回头|待会儿?|稍后|之后|晚点)(?:再说|再做|再处理|再弄|再考虑)" + end
        ),
        "state_revision": (
            head + amend + break_at +
            r"(?:it's|it is|that's|that is) (?:still |already |too )?(?!(?:ok|fine|ready|done|over|off|on|not|now|no)\b)"
            r"[a-z]{3,19}" + break_at + g.EN_DIRECT + r"@ (?:it|that one|this one|that|this) instead" + g.END
        ),
        "unit_reuse": (
            head + prior + r"(?:那就|好|请|帮我|麻烦|给我|也)?(?:再来|再给我来|再给我|再要|再整|换成|换|来)"
            r"(一(?:张|份|套|块|幅|条|只|本|件|片|杯|碗|盒|瓶|卷|袋|支|组|次|段|盘|包|封|束|帧))#的" + end
        ),
        "split_han": (
            head + prior + prompt + r"(?:把|给|帮|替|对)?(?:(?:这|那)([一-鿿])|它|他|她|这个|那个|这一件|那一个|#)"
            + prompt + r"([一-鿿]{1,2}?)(?:一个|一下|一遍|个)([一-鿿]{1,3}?)" + end
        ),
        # At most one unresolved predicate, with an explicitly imperative
        # alternative. A stutter must match the *same* rejected word.
        "global_veto": (
            r"(?:别|不|没|停|撤|算|取消|急|等|任何|动|操作|行动|处理|干|管|碰|执行|继续|开始|做|"
            r"弄(?!坏|脏|丢|破|湿|花|混|掉|乱)|理|接触|再来|打扰)"
        ),
        "forbid_other": (
            head + prior + r"(?:" + negative + r"(?:再|去|把|给我|帮我)?" + verb + r"#"
            + r"|#(?:先|你|就)?" + negative + r"(?:再|让它|让它再|给我|帮我)?" + verb +
            r"|(?:把|给)#" + verb + r"[…—-]{1,4}" + negative + verb +
            r")" + break_at + prompt + r"@(?:一下)?(?:就成|就行|就好|就可以|好了|得了|一下|吧)" + end
        ),
        "prescribed_mode": (
            head + r"(?:(?:i'll|i will|i'm going to) be (?:in|on|at|by|under|behind|beside|near|inside|outside) "
            r"(?!(?:[a-z]{1,18} ){0,8}(?:don't|unless|if|until|not|when|never|before|after|and|stop|cancel|wait|or)\b)"
            r"[a-z]{1,18}(?: [a-z]{1,18}){0,8}[.!] )?" + g.EN_DIRECT +
            r"(?:set|keep|leave|put) " + g.EN_ART + r"# (on|in) @(?: mode)?(?: for me| this time| now)?" + g.END
        ),
    }
