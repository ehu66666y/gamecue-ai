"""Keep a rejected action out of an interrupted predicate.

A particle can precede the only registered verb. Its position is evidence
for the veto only. A positive requires a separate, complete registration.
"""


def patterns(g):
    sep = r"[ ,.;!…—-]{1,5}"
    end = r"(?:,? (?:please|thanks|this time|instead|either|right now|today)){0,2}[ .!…]{0,5}\z"
    return {
        "mode_veto": (
            r"(?:\A|[ .!,;?:…—-])(?:(?:but|and|just|definitely|certainly|absolutely|especially) )?"
            r"(?:not|never|don't|do not|no)(?: (?:with|as|in|on|to|into|by|under|using|for|the|a|an)){0,3} "
            r"@(?: (?:mode|setting))?" + end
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
            r"|(?:there's |there is |there really is )?no (?:rush|hurry)(?: on| for| about| with)?"
            r")(?!(?: [a-z'-]{1,22}){0,6} (?:stop|cancel|pause|wait|hold|never|don't|forget|scratch|actually|instead|please|and|but)\b)"
            r"(?: [a-z'-]{1,22}){0,7}[. !]{0,4}\z"
        )
    }
