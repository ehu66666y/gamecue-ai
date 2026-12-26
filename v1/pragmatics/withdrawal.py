"""Resolve which task was withdrawn. Never peel a suffix off free text."""


def patterns(g):
    # The tail must identify a previous task, not merely point backwards
    # (e.g. "what I just said" still withdraws the whole utterance).
    sep = r"[,.;!…—]{1,3} ?"
    old = (
        r"(?:(?:the|my|that) )?(?:previous|original|earlier|old|prior|first) "
        r"(?:one|request|order|task|instruction|job|assignment|plan|command)"
    )
    en_end = (
        r"(?:please )?(?:put " + old + r" (?:on hold|aside)|leave " + old
        + r" (?:alone|for later|on hold)|(?:drop|pause|cancel|forget|skip|ignore|hold off on|"
        r"disregard|scratch|postpone|set aside|hold|defer|shelve) " + old + r")(?: for (?:now|later))?(?: too| as well)?"
    )
    zh_old = (
        r"(?:(?:刚才|刚刚|之前|原先|原来|前面)(?:的)?(?:那(?:个|件|项|条)(?:事|任务|指令|安排|要求|命令)?|"
        r"事|任务|指令|安排|要求|命令)|(?:上|前)(?:一)?(?:件|个|条|项)(?:事|任务|指令|安排|要求|命令)?)"
    )
    zh_end = (
        r"(?:" + zh_old + r"(?:也|就)?(?:先|暂时)?"
        r"(?:放一放|搁一搁|搁着|缓一缓|放着|搁置|暂停|缓缓|推后|撤销|撤回|取消|别做|别管|别动|别执行|不做|等会再说)"
        r"|(?:先|暂时)?(?:暂停|取消|撤销|撤回|搁置)" + zh_old + r")(?:吧|了|啊)?"
    )
    # Require an entire fresh request with an explicit verb and target.
    # Quoted, rehearsed, conditional, negated and multi-command prefixes
    # cannot pass through a partial match or through implicit carry-over.
    en_lead = (
        r"(?:(?:actually|new plan|change of plans?|i changed my mind|on second thought|"
        r"scratch that|correction|wait|no|instead|now)" + sep + r")?"
        r"(?:please |can you |could you |just |now |go ahead and ){0,2}@ " + g.EN_ART +
        r"#(?: instead| for me| now| please| first){0,2}"
    )
    zh_lead = (
        r"(?:(?:改一下|换一下|换个安排|重新安排|换个计划|我改主意了|改主意了|不对|等下|等一下)"
        + sep + r")?(?:现在|还是|改成|换成|改为|请|麻烦你?|先|就|帮我|给我){0,4}"
        r"(?:@#|(?:把|给|替|对)?#(?:给我|帮我|先)?@)(?:一下|吧|就行|好了)?"
    )
    # A direct withdrawal is complete without a replacement. A denial of
    # cancellation must not itself confirm or restart the prior request.
    retain = (
        r"(?:(?:please )?(?:do not|don'?t|never) (?:cancel|drop|forget|pause|stop|postpone|discard|revoke) " + old
        + r"|(?:请|先|千万|还是){0,2}(?:别|不要|不用)(?:把" + zh_old + r"(?:撤回|撤销|取消|暂停)|"
        r"(?:撤回|撤销|取消|暂停)" + zh_old + r")(?:啊|吧|了)?)"
    )
    cancel = (
        r"(?:(?:(?:no|wait|stop|hold on|actually|sorry|hang on)" + sep + r")?"
        r"(?:please )?" + en_end + r"|"
        r"(?:(?:不对|等下|等一等|等等|等一下|先别动|打住|停下|不要了|算了)" + sep
        + r")?(?:还是|请|帮我|先|暂时)?" + zh_end + r")"
    )
    # The immediately preceding message is not an independently named
    # task. A speaker can retract that message within the same breath.
    message = (
        r"(?:(?:please )?(?:cancel|withdraw|retract|forget|disregard|ignore|take back) "
        r"(?:(?:what i|the (?:instruction|request|order|message) i) just (?:said|sent|gave|typed|wrote)|"
        r"(?:the|my|that) (?:last|previous) (?:message|sentence|line|utterance))"
        r"|(?:请|帮我|先)?(?:撤销|撤回|收回|取消|作废)(?:我)?"
        r"(?:(?:刚才|刚刚)(?:那(?:句|条)|的|说的|发的|下的)?(?:话|指令|命令|要求|消息|请求)|"
        r"上一?条(?:消息|指令|命令)?|上一?句(?:话)?)(?:吧|了|一下)?)"
    )
    rejected = (
        r"(?:(?:please )?(?:do not|don'?t|never) @ " + g.EN_ART + r"#" + sep + en_end
        + r"|(?:先|请|千万)?(?:不许|不要|别|不用)(?:再|先|现在|请){0,2}"
        r"(?:@#|把#@)" + sep + zh_end + r")"
    )
    return {
        "earlier_task": sep + "(?:" + en_end + "|" + zh_end + ")" + g.END,
        "keep_prior": r"\A" + retain + g.END,
        "cancel_prior": r"(?:\A" + cancel + r"|(?:\A|" + sep + ")" + message + ")" + g.END,
        "reject_both": g.START + rejected + g.END,
        "new_request": g.START + "(?:" + en_lead + sep + en_end + "|" + zh_lead + sep + zh_end + ")" + g.END,
    }
