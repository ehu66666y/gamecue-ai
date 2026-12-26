"""Keep a rejected action out of an interrupted predicate.

A particle can precede the only registered verb. Its position is evidence
for the veto only. A positive requires a separate, complete registration.
"""


def patterns(g):
    sep = r"[ ,.;!…—-]{1,5}"
    end = (r"(?:,? (?:please|thanks|this time|instead|either|right now|today|at all)){0,2}"
           r"(?:,? (?:ok|okay|all right|will you|would you))?[ .?!…]{0,5}\z")
    # A modal prohibition is a veto only. It cannot recover a request.
    # Anchor it to the last registered operation, even with a speech tail.
    modal = (r"(?:(?:should|would|must|was|is|were|are|do|does|did|wo|ca|could)n['’]t"
             r"|never|not|cannot|no longer|don't|do not)")
    aux = r"(?:(?:ever|just|even|supposed to|allowed to|going to|be|to|go|put|set|kept|left|switched|placed|run) ){0,5}"
    patient = r"(?:" + g.EN_ART + r"#|it|that one|this one|that|this)"
    return {
        "mode_hint": g.Presence("not |never |no |n't |off |out of |without ", "n’t "),
        "mode_block": (
            r"(?:\A|[,.!;:…— -])(?:"
            + modal + " " + aux + r"(?:in|on|to|into|as|with|under|using) (?:the |a |an )?"
            r"|" + modal + r" (?:ever |just |even )?(?:put|set|keep|leave|place|switch|turn|have|get|let) "
            + patient + r" (?:(?:be|go|run) )?(?:in|on|to|into|as|with|under|using) "
            r"|(?:keep|leave|take|switch|get) " + patient + r" (?:well |right )?(?:off|out of) "
            r"|(?:without|no longer using) (?:using )?)@[^@]*\z"
        ),
        "mode_veto": (
            r"(?:\A|[ .!,;…—-]{1,5})(?:(?:but|and|just|definitely|certainly|absolutely|especially) )?"
            r"(?:not|never|don't|do not|no)(?: (?:with|as|in|on|to|into|by|under|using|for|the|a|an)){0,3} "
            r"@(?: (?:mode|setting))?" + end
        ),
        "mode_question": (
            g.START + r"(?:why|how come|what if|what happens if|what would happen if|did i say|"
            r"did you say|i wonder|do you know|can you explain|could you tell me)\b"
        ),
        "mode_direct": g.START + g.EN_DIRECT + r"@ " + g.EN_ART + r"#(?: for me| instead)?[, ]{0,2}\z",
        "mode_split": (
            g.START + g.EN_DIRECT + r"([a-z]{2,22}) " + g.EN_ART + r"# "
            r"([a-z]{2,22}(?: [a-z]{1,22}){0,3}?)(?: for me| instead)?[, ]{0,2}\z"
        ),
        # "I meant" alone is normally incomplete. This tightly scoped cleft
        # must name a new, uniquely observed subject of a real open proposal.
        "cleft_edit": (
            g.START + r"(?:(?:sorry|no|wait|actually|oops|whoops|my bad|i misspoke|i got it wrong)" + sep + r")?"
            r"(?:wrong [a-z]{2,16}" + sep + r")?(?:it's|it was|it is|that's|that was) "
            + g.EN_ART + r"# i (?:really |actually )?(?:meant|wanted|had in mind)" + g.END
        ),
        # These are whole statements. A new sentence, command, or explicit
        # closing withdrawal is never swallowed as part of an aside.
        "aside_hint": g.Presence("stop|suggested|recommended|proposed|no rush|no hurry"),
        "aside": (
            r"\A(?:"
            r"(?:i|we) (?:can't|cannot|can not|couldn't|could not) stop "
            r"(?:thinking about|talking about|looking at|listening to|staring at|wondering about|laughing at)"
            r"|(?:someone|somebody|he|she|they|my friend|the guide) (?:suggested|proposed|recommended) "
            r"(?:that )?(?:we|you|i|they) (?:should )?(?:stop|cancel|pause|drop|skip)"
            r"|(?:there's |there is |there really is )?no (?:rush|hurry)(?:(?: on| for| about| with)(?= )|(?=[.! ]{0,3}\z))"
            r")(?!(?: [a-z'-]{1,22}){0,6} (?:stop|cancel|pause|wait|hold|never|don't|forget|scratch|actually|instead|"
            r"ignore|disregard|withdraw|retract|revoke|scrap|skip|abort|take|drop|quit|undo|leave|please|and|but|just)\b)"
            r"(?: [a-z'-]{1,22}){0,7}[. !]{0,4}\z"
        )
    }
