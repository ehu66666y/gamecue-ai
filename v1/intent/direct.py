"""Proofs for closing a validated, unambiguous selection. Never mint a ticket.

A location is an input relation, not an object ID. Text can name the viewer,
the actor or a screen edge. Only a result already checked against the frame
is eligible. Free relative clauses, offsets and competing constraints stay
on the normal path. A later withdrawal is always read before these proofs.
"""

ACTOR = r"(?:to |from )?(?:me|you|my side|your side|my position|your position)"
NEAR = (
    r"(?:(?:the |that |this )?(?:one |thing |object )?(?:closest|nearest|farthest|furthest) "
    r"(?:away )?" + ACTOR + r"|(?:whichever|whatever)(?: one| object| thing)?(?:'s| is) "
    r"(?:closest|nearest|farthest|furthest)(?: away)? " + ACTOR + ")"
)
SIDE = (
    r"(?:(?:the |that |this )?(?:(?:one|thing|object) )?(?:all the way |right )?(?:on |to |at )?"
    r"(?:my |your |the )?(?:very |far |extreme )?(?:left|right)(?:most| side| hand side)?(?: one| thing| object)?)"
)
LOOK = (
    r"(?:(?:the |that |this )?(?:one |thing |object )?(?:right |directly )?"
    r"(?:under|inside|in|at|beneath|underneath|in the middle of|in the center of) "
    r"(?:my |the )?(?:crosshairs?|sights|reticle|cursor|pointer|aim)"
    r"|(?:the |that |this )?(?:one|thing|object) (?:that )?i(?:'m| am) (?:pointing|aiming|looking) at)"
)
CONTACT = r"(?:(?:, | )?(?:for me|please|thanks|~|can you|would you)){0,2}[ .!?…]{0,5}\z"
HERE = r"(?:(?:the |that |this )?(?:one|thing|object)|it)"
EN = (
    r"(?:(?:just |please |could you |can you |would you |let's |go ahead and |i want |go with |i'll take ){0,2}"
    r"(?:@ (?:at |to |on |of |from )?)?"
    "(?:" + NEAR + "|" + SIDE + "|" + LOOK + ")"
    r"(?:[,!;. ]{1,5}(?:please |just )?@(?: " + HERE + r")?)?)" + CONTACT
)
ZH = (
    r"(?:请|麻烦你?|帮我|给我|把|就|先|选|给|要|我想要|我要|@){0,4}"
    r"(?:(?:离|距离|挨|挨着|靠|靠近|跟)(?:我|你|自己)(?:这边|那边|现在|身边)?(?:最|更)(?:近|远)"
    r"|(?:我|你|这|那)?(?:最[左右](?:手)?边?|[左右](?:手)?边最(?:外侧|外面|外头|边上))"
    r"|我?(?:的)?(?:瞄准点|准星|视野|视线|光标)(?:下方|正对着|正对|里|底下|下|中央|正中央|中间|正中))"
    r"的?(?:这|那)?(?:一)?(?:个|把|件|张|只|根|台|瓶|份|卷|本|双|盏|棵|条|支|枚)?"
    r"(?:[, ]?(?:先|就|帮我|给我|麻烦你?)?@(?:它|这个|那个|一下)?)?"
    r"(?:吧|啊|谢谢|就好|,谢谢|,~){0,2}[ .!…]{0,5}\z"
)
# Spoken self-repair where the first choice is expressly owned by the
# speaker. A quotation, third-party report or correction of a condition
# has a different structure and cannot pass.
PARALLEL = (
    r"(?:(?:i (?:said|chose|picked|asked for|wanted)|did i (?:say|choose|pick)) "
    r"(?:(?:please )?@ )?(?:the |that |my )?#(?:,? (?:didn't i|right|yeah))?[?,.!…— ]{1,6}"
    r"(?:(?:sorry|no|oops|actually|wait)[ ,.!…—]+){0,2}(?:i (?:mean|meant|want)|make that|change it to) "
    r"(?:(?:please )?@ )?(?:the |that |my )?#(?: instead|,? please)?[ .!…]{0,4}"
    r"|(?:我|我刚才|刚才我|我之前)(?:说|选|要|挑)(?:的|的是|了)?#(?:吗|是吗|对吗|吧)?[ ?,!…—.]{1,6}"
    r"(?:啊|噢|哎)?(?:不对|错了|我说错了|我选错了|改一下)[, ]?(?:是|我要|换成|改成|应该是|我指的是)?"
    r"(?:@#|#@?)(?:才对|吧|啊)?[ .!…]{0,4})\z"
)


def patterns(g):
    return {"settled_axis":g.START + "(?:" + EN + "|" + ZH + ")",
            "speaker_revision":g.START + PARALLEL}
