"""Recognize explicit completion of a correction without replaying the whole turn.

Only applies when a live preview already exists, both slots agree with the
last literal mentions and there's no outstanding prerequisite. Never authorizes
a write. A free modifier, new question or ambiguous selector goes the long way.
"""
EN_SEP = r"[ ,;.!…—-]{1,6}"
EN_PIVOT = (
    r"(?:(?:oh|uh|sorry|actually|no|nope|my mistake|my bad|i was wrong|i got that wrong|wait|oops|"
    r"hold on|hang on|scratch that|make that|make it|change of plans?|i mean|i meant|let's do|"
    r"switch to|i read (?:that|it) wrong|wrong [a-z]{2,16})" + EN_SEP + r"){1,4}"
)
QUALIFIER = r"(?:(?:the |this |that |my )?#)"
ACTION = r"(?:(?:you |please |just |let's |go ahead and ){0,2}@ (?:up |on |of |out |for )?" + QUALIFIER + ")"
EN_A = (r"(?:(?:start with |it's |try |how about |do |make it |give me )?" + QUALIFIER +
        r"|" + ACTION + r"|(?:send|take|bring|get) " + QUALIFIER + r" (?:to )?@)"
        r"(?: first| for me| now| too|,? please)?")
EN_B = (r"(?:(?:i (?:mean|meant|want|wanted) |make (?:mine|that|it) |it's )?" + QUALIFIER + r"|" + ACTION +
        r"|(?:please |just )?@ (?:it|that|that one|them))"
        r"(?: first| instead| for me| i want| i want (?:out there|there|over here|here|now)|,? please|,? sorry)?")
ZH_M = r"(?:(?:那|这)[\u3400-\u9fff])?"
ZH_A = r"(?:把|给|帮我|先|就|选|我要|请|让|对|那个){0,2}(?:@#|#(?:给我|先|就|再)?@?|@)" + ZH_M + r"(?:了|吧|一下|啊)?"
ZH_B = r"(?:(?:把|给|请|还是|改成|换成|我指|要|选|我要|直接|就|只|先|用){0,2})(?:@#|#(?:给我|先|就|再)?@?|@它?)" + ZH_M + r"(?:才对|吧|一下|就好|就行)?"


def patterns(g):
    return {
        "correction_end": g.START + "(?:" + EN_A + EN_SEP + EN_PIVOT + EN_B + "|" +
            ZH_A + EN_SEP + r"(?:(?:不对|等等|等一下|等会儿|说错了|换成|改成|啊不|还是|看错了|我看错了|重来|我说错了|不是|这次|那就)[, ]?){1,3}" +
            ZH_B + r")[ ,.!…]{0,5}\z"
    }
