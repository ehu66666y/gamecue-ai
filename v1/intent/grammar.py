"""Surface constraints for assigning operations to mentions, not general sentence generation.

@ = registered operation, # = observed item, ~ = addressee. All matches
run against the current turn. Syntactic repair never grants permission.
"""
class Presence:
    """A yes/no search. Keep special patterns separate from literal words."""
    def __init__(self, terms, *expressions):
        self.literals = terms.split("|")
        self.expressions = expressions

    def pattern(self):
        return "|".join([*self.literals, *self.expressions])


START = r"\A(?:~[,! ]{0,3})?"
END = r"(?:,? (?:please|thanks))?[ .!…]{0,5}\z"
SEP = r"[ ,.;!?…—-]{1,6}"
EN_ART = r"(?:(?:the|that|this|my|your|our) )?"
EN_DIRECT = r"(?:(?:please|just|can you|could you|would you|will you|let's|go ahead and|you can) ){0,2}"
EN_REPAIR = r"(?:sorry|actually|oops|wait|correction|my (?:bad|mistake)|on second thought|no|i mean[t]?|scratch that)"
ZH_REPAIR = r"(?:[啊唔诶哎呃,]{0,4})(?:不对|改成|说反了|说错了|我(?:是)?说|我指的是|我指|改主意了|换成|不是这个)"
# A first-person completion is a report even when a vocative and an object
# precede it. Do not consume a second instruction after punctuation.
REPORTED = START + (
    r"(?:(?:(?:刚才|早上|上午|昨晚|昨天|之前|先前|前面|刚刚|已经|其实|刚|那天|这会儿|刚好|下午)[, ]?){0,2}"
    r"(?:#[, ]?)?(?:我|咱|我们|他|她|他们)(?:自己|刚才|已经|刚|刚刚|都|还|早就|亲自|亲手|亲眼|才|又|就|也){0,3}"
    r"(?:把|给)?#?@(?:完|好|过|掉|回去|起来|上|到|下|走|出来|光|开|着)?了?#?(?:了|过|完了|好了|的|来着)"
    r"|(?:(?:早上|上午|下午|晚上|刚才|之前|刚刚|昨天|今天|刚好|昨晚|刚|方才)[, ]?)?(?:我|他|她|我们|他们)(?:自己|已经|刚|刚才|亲手|亲自|都|还|才|又|就){0,3}#?@了#(?:,(?:差点|结果|后来|可是|没想到|还好|还|就|然后|现在|当时|后来)[^@#,.!?;]{1,20})?"
    r"|(?:这|那)?[\u3400-\u9fff]{0,3}#是[^,.;!?@#]{1,14}@(?:好|完|过|出来|上去|下来)?的"
    r"|(?:it's|it is|she's|he's|they're|they are|it was|he was|she was|we were|i'm|i am|i was|we're) "
    r"(?:(?:still|already|just|now|actually|really|always|currently|even) ){0,2}"
    r"[a-z]{2,20}ing [^@,;!?.]{1,59}"
    r"|(?:i|we|he|she|they|you|mom|mum|dad|someone|somebody|my [a-z]{2,16}) "
    r"(?:(?:already|even|just|actually) )?[a-z]{2,20}ed (?:the |that |this )?#"
    r"(?: (?:yesterday|earlier|today|last [a-z]+|this [a-z]+|before [a-z ]{2,22})){0,2})"
    r"[.! ]{0,4}\z"
)
# An explicit contrast binds the positive constituent. The name on the
# negative side never fills a vacant positive slot after a deletion.
EXCLUDE = (
    START + r"(?:(?:i|you|we) (?:picked|chose|got|said|named|meant|selected|clicked) "
    r"(?:the )?wrong [a-z ]{1,26}" + SEP + r")?" + EN_DIRECT + r"@ " + EN_ART + r"#"
    + r"(?:,? (?:rather than|instead of|in place of) )" + EN_ART + r"#" + END
)
CONFUSABLE = r"(?:\A| )(?:instead of|rather than|in place of) (?:[a-z]+ )?#"
EN_ALTERNATIVE = (
    START + EN_DIRECT + r"@ " + EN_ART + r"#(?: for me)?" + SEP + EN_REPAIR + SEP +
    r"(?:(?:i (?:need|want)|i(?:'d| would) like|i meant) )?(?:the )?"
    r"(?:([a-z]{3,18}) (?:of|on|for) (?:the )?)?([a-z]{2,20}(?: [a-z]{2,16})?) one"
    r"(?: instead| this time)?" + END
)
ZH_ALTERNATIVE = (
    START + r"(?:先|就|给我|请|麻烦|把|@){0,2}#(?:先|吧|啊|就好|@){0,2}" + SEP +
    ZH_REPAIR + r"[, ]?(?:我要|应该是|就要|换成)?([\u3400-\u9fff]{1,6})(的那.|的这.|色的|的|那.)"
    r"(?:才对|吧|啊|那个|那一个)?[.! ]{0,4}\z"
)
PARTICLE = (
    START + r"(?:(?:the )?(?:other way (?:around|round)|opposite|reverse|other way|other direction)"
    + SEP + r")?" + EN_DIRECT +
    r"([a-z]{2,15}) (?:its|his|her|their) ([a-z]{2,17}) (out|off|up|down|back|on|over|away|in)"
    + END
)


def rules():
    return {"reported": REPORTED, "exclude": EXCLUDE, "confusable": CONFUSABLE,
            "alt_en": EN_ALTERNATIVE, "alt_zh": ZH_ALTERNATIVE, "particle": PARTICLE}
