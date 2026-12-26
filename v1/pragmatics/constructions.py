"""One shared table of argument movements, expanded in both engine ports.

The forms are *candidates for vocabulary lookup*. None can introduce an
operation that the host did not register. Capture one is the movable phrase.
"""
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent


def patterns(g):
    polite = r"(?:(?:please|just|can you|could you|will you|would you|can i|can we|could i|could we|let's) ){0,2}"
    start = g.START + r"(?:(?:actually|wait|okay|please|hey|alright|on second thought)[,!. ]{1,4})?" + polite
    art = g.EN_ART
    name = art + "#"
    end = r"(?: for (?:me|us))?(?:,? (?:please|thanks|thank you|will you|would you|could you|can you|~|okay)){0,2}[.?!… ]{0,5}\z"
    word = r"[a-z][a-z-]{1,21}"
    thing = r"(" + word + r"(?: " + word + r")?)"
    amount = r"(?:a little|a quick|a small|a fresh|a bit of|a little bit of|a|an|some)"
    place = r"((?:back |away |up |out )?(?:in|into|on|onto|to|under|at|by|through) (?:the |my |your |a |an )?" + thing[1:-1] + r")"
    return {
        "receiver": start + r"(?:give|toss|hand|bring|get) " + name + " " + amount + " " + thing + end,
        "nominal": start + r"(?:get|give me|give us|gimme|have) " + amount + " " + thing + r" (?:on|for|of) " + name + end,
        "placement": start + r"(?:put|get|set|pop) " + name + " " + place + r"(?: before it (?:rains|snows|gets dark))?" + end,
        "front": g.START + place + r" with " + name + end,
        "result": g.START + name + r" (?:would|will|might) (?:look (?:good|great|better|nice)|fit|go) " + place
                  + g.SEP + r"(?:please )?(?:put|set|pop) it (?:in |on |over |back )?there" + end,
        "measure": g.START + r"how [a-z]{3,16}(?:'s| is) " + name + r"\?[ ]{0,2}(?:please )?(?:put|pop|set) it " + place + end,
        "invitation": g.START + r"@ for " + name + r",? (?:please|if you (?:can(?: manage it)?|could|would)|if possible)[.?! ]{0,4}\z",
        "valence": r"(?:give |toss |hand |bring |get |put |pop |set | with | there| there\.|gimme |have |give me |give us )",
        "valence_block": (r"(?:\A| )(?:not|never|no|without|nor|unless|if|later|tomorrow|maybe|perhaps|instead|"
                           r"other|another|rather|except|or|wrong|different|cancel|stop|someday|beforehand|then|after|"
                           r"next|wait|only|either|whichever|until|whether|once|when)(?=[ ,.!?;]|\z)"),
    }


# The actor must have registered one of these strings. A second interpretation
# with a different action ID, including a standalone verb, vetoes the reading.
LEXICON = {
    "receiver": ["give a % to", "give an % to", "give % to", "give some % to", "give a %", "give an %",
                 "give it a %", "give it some %", "get some % to", "toss % to", "hand % to", "bring % to"],
    "nominal": ["check the %", "check the % of", "get the % of", "read the %", "get a %", "take a %", "give a %", "give it a %", "give a % to", "run a %"],
    "placement": ["put %", "put it %", "set %", "get %", "pop %"],
    "front": ["put %", "set %", "put it %"],
    "result": ["put %", "set %", "put it %"],
    "measure": ["put %", "set %", "put it %", "pop %"],
}


def sources():
    managed, engine = [], []
    for name, aliases in LEXICON.items():
        source = json.dumps(aliases)
        managed.append('            ' + ('else ' if managed else '') +
                       f'if ((slot = Clause.{name.title()}.Match(sentence)).Success)\n'
                       f'                stems = new[] {{ {source[1:-1]} }};')
        engine.append(('\tif ' if not engine else '\telif ') + f'_cl_{name}.search(sentence) != null:\n'
                      f'\t\tslot = _cl_{name}.search(sentence)\n'
                      f'\t\tstems = {source}')
    cs = (HERE / "Slots.cs.inc").read_text("utf8").replace("// GENERATED", "\n".join(managed))
    gd = (HERE / "slots.gd.inc").read_text("utf8").replace("# GENERATED", "\n".join(engine))
    return cs, gd
