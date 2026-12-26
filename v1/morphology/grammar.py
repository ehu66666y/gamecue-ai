"""Closed English constructions. # is one whole object span, ~ is a host address.

These rules can nominate a spelling, never an action ID. Past participles
are eligible only as complements of a request. Bare gerunds, assertions,
future plans, quotations and unresolved subordinate clauses cannot qualify.
"""
IRREGULAR = {
    "bent": "bend", "bound": "bind", "bought": "buy", "brought": "bring",
    "built": "build", "caught": "catch", "chosen": "choose",
    "drawn": "draw", "driven": "drive", "fed": "feed", "found": "find",
    "frozen": "freeze", "given": "give", "grown": "grow", "held": "hold",
    "hidden": "hide", "hung": "hang", "kept": "keep", "laid": "lay",
    "left": "leave", "lit": "light", "made": "make", "paid": "pay",
    "ridden": "ride", "sent": "send", "shown": "show",
    "sold": "sell", "spent": "spend", "spun": "spin", "stuck": "stick",
    "swept": "sweep", "taken": "take", "thrown": "throw", "torn": "tear",
    "worn": "wear", "woven": "weave", "written": "write",
}

WORD = r"[a-z]{2,22}(?:-[a-z]{2,16})?"
ARTICLE = r"(?:(?:the|this|that|my|our|your) )?"
ADDRESS = r"\A(?:~[,!: ]{1,4})?"
RESTART = r"(?:(?:actually|sorry|new plan|change of plans?|on second thought|i meant)[,.!; ]{1,4})?"
POLITE = r"(?:(?:can|could|will|would) you |(?:i|we)(?:'d| would) like you to |(?:i|we) (?:want|need) you to )?"
DIRECT = POLITE + r"(?:(?:please|now|just|go ahead and|let's) ){0,2}"
PASSIVE = (
    r"(?:(?:i|we) (?:need|want)|(?:i|we)(?:'d| would) like|"
    r"(?:could|can|may) (?:i|we) (?:get|have)|" + DIRECT + r"(?:get|have)) "
)
MIND = r"(?:(?:(?:would|do) )?you mind|mind|how about) "
EDIT = (
    r"(?:(?:no|nah|wait|oops|actually|sorry|on second thought)[,.!; ]{1,4})?"
    r"(?:(?:change|switch) (?:that|it|this) to|replace (?:that|it|this) with|"
    r"swap (?:that|it|this)(?: out)? for|make (?:that|it)) "
)
# The only cancellation allowed inside a positive construction retracts a
# single named operation. Its owner must match the offered operation.
CANCEL = r"(?:please )?cancel (?:the |that )?(" + WORD + r"ing) (?:part|step|bit)[,.;] (?:and )?"
PAST = r"(?:" + WORD + "ed|" + "|".join(IRREGULAR) + r")"
PARTICLE = r"(?:up|down|over|off|out|in|on|away|back|aside|around|through|under|across|into|to|from|with|at|apart|together|shut|open)"
TAIL = r"( " + PARTICLE + r"(?: [a-z][a-z-]{0,17}){0,4}?)?"
THANKS = r"(?:,? (?:please|thanks|thank you|quick|quickly|right away|now|will you|would you|could you|can you|~)){0,2}"
# Optional non-predicate material stays outside the candidate spelling.
# The guard below also screens these modifiers for stance and timing.
ADJUNCT = (
    r"(?: in one piece| for (?:me|us|(?:my|our|the) [a-z]{3,16}(?: home| back)?|[a-z]{3,16})"
    r"| while i (?:check|watch|count|read|look at|work on) " + ARTICLE + r"[a-z]{3,16})?"
)
END = (
    r"( instead)?" + ADJUNCT + THANKS +
    r"(?:[.!] (?:be careful|take care|watch your (?:hands|fingers|step|head)))?[ .!?]{0,4}\z"
)
PAST_CLAIM = (
    r"\A(?:~[,!]?|i|you|he|she|we|they|somebody|someone) "
    r"[a-z0-9' @#-]{1,104} (?:yesterday|earlier|last (?:night|week|month|year|weekend|time|"
    r"monday|tuesday|wednesday|thursday|friday|saturday|sunday)|"
    r"(?:[0-9]{1,4}|[a-z]{1,10}) (?:seconds?|minutes?|hours?|days?|weeks?|months?|years?) ago)[ .!?]{0,4}\z"
)
COMMITMENT = (
    r"\A(?:(?:i|we|he|she|they)(?:'ll| will| can| might| ought to| intend to| plan to|"
    r" would(?! like | love | prefer ))(?! (?:take|choose|pick|go with|go for|have) )|"
    r"someone needs to|let me(?! (?:hear|see|listen to|watch|have) )|"
    r"i(?:'d| would) rather not|i (?:don't|do not) mean|please (?:don't|do not)|"
    r"(?:could|can|may) i(?= (?:change|switch|replace|swap|put) )) "
    r"(?:(?:~|actually), )?[a-z~@#' -]{1,104}(?:, (?:please|thanks|~))?[ .!?]{0,4}\z"
)
# A new action cannot inherit the old operand when a modifier was not
# recognized, or when the player names two independent operands.
OPEN_SLOT = ARTICLE + (
    r"(?:(?!(?:the|this|that|my|our|your|little|of|for|by|" + PARTICLE + r") )[a-z]{2,18} #|"
    r"# (?:(?:and|or) " + ARTICLE + r"#|yesterday|tomorrow))"
)
UNRESOLVED = (
    ADDRESS + RESTART + "(?:" + PASSIVE + r"(?:" + ARTICLE + r"[a-z]{3,20} (?:of|on|in) )?" +
    OPEN_SLOT + " " + PAST + r"(?![a-z-])|(?:" + EDIT + "|" + MIND + ")" + WORD +
    "ing " + OPEN_SLOT + "|" + DIRECT + r"(?!(?:get|have) )" + WORD + " " +
    OPEN_SLOT + " " + PARTICLE + r"(?![a-z-])|(?:@|i'll go with|i'll take) " + OPEN_SLOT +
    r"[ .!?]{0,4}\z)"
)


def rules():
    return {
        "report_cue": (r"\A(?:i|we|he|she|they|someone|let me|please don't|please do not|"
                       r"could i|can i|may i)[ ']| (?:ago|last |yesterday|earlier)"),
        "past_claim": PAST_CLAIM + "|" + COMMITMENT,
        "unresolved": UNRESOLVED,
        "paused": r"(?:,? then (?:wait|pause|hold off|stop)| for later|, (?:maybe|perhaps))[ .!?]{0,4}\z",
        "passive": (
            ADDRESS + RESTART + "(?:" + CANCEL + ")?" + PASSIVE + ARTICLE +
            r"(?:([a-z]{3,20}) (?:of|on|in) " + ARTICLE + r")?# (?:to be )?(" + PAST + ")" + TAIL + END
        ),
        "gerund": (
            ADDRESS + "(?:" + RESTART + MIND + "|(" + EDIT + "))(" + WORD +
            r"ing)((?: (?:up|down|over|off|out|in|on|away|back|aside))?) " +
            ARTICLE + r"(?:little )?#" + TAIL + END
        ),
        "split": ADDRESS + RESTART + DIRECT + "(" + WORD + ") " + ARTICLE + "#" + TAIL + END,
        # A unique subject and its immediate state can precede an imperative.
        # Only an overt object pronoun and a complete, registered predicate
        # may bind across the break. No free text between them or after it.
        "topic": (
            ADDRESS + ARTICLE + r"#(?:'s| is| was| looks| seems| feels| has been) "
            r"(?:(?:still|already|really|almost|nearly|pretty|quite|a bit|completely|too|so) ){0,2}"
            r"(?:(?:running|getting|going|coming|falling|wearing|slipping|drying|sticking|leaking|hanging)"
            r"(?: (?:off|apart|loose|out|open|shut|low|down|over|up|dry|out of [a-z]{2,16}|on [a-z]{2,16}))?"
            r"|(?!(?:saying|asking|telling|speaking|ordering|pretending|quoting|writing|reporting|promising|"
            r"whispering|yelling|shouting|speaks|quoted|talking|written|printed|joking|lying|kidding|marked|"
            r"labeled|labelled|loud|ready to)(?![a-z]))[a-z]{2,20})"
            r"(?: (?:now|again|today|this time|right now))?[.!,;] "
            r"(?:(?:yeah|okay|ok|hey|right|well|so|then|fine|alright)[,!.]? )?" + DIRECT +
            "(" + WORD + r") (?:it|her|him|this one|that one)( (?:up|down|over|off|out|in|on|away|back|aside|apart|shut|open))?"
            r"(?: for (?:us|me))?" + THANKS + r"[ .!?]{0,3}\z"
        ),
        "restricted": (
            r"(?:\A| )(?:if|unless|when|later|before|after|not|never|tomorrow|eventually|next|"
            r"approval|confirmation|permission|review|consent|someday|yesterday|"
            r"only|until|pending|already|awaiting|once|maybe|perhaps|without|except|"
            r"neither|nor|or|say|said|says|tell|told|ask|asked|pretend|imagine|stop|skip|undo)"
            r"(?![a-z-])"
        ),
        # A syntactically explicit but unresolved predicate cannot authorize
        # an unrelated prior offer, even if the item is named correctly.
        "introduced": (
            ADDRESS + RESTART + "(?:" + EDIT + WORD + r"ing |" + MIND + WORD + r"ing |" +
            PASSIVE + ARTICLE + r"# (?:to be )?" + PAST + r"(?![a-z-]))"
        ),
    }
