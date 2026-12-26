"""Install a bounded, positive spatial clause reader in both speech readers."""
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent

# A marked action, object and addressee are opaque. Collapse a complete
# direction first, so e.g. "right now" in a gaze expression is not a side.
VERB, NAME, ADDRESS, AXIS = "\ue000\ue001\ue002\ue003"
EN_NOUN = r"[a-z][a-z0-9-]{1,31}"
HEAD = rf"(?:{NAME}|{EN_NOUN})"
PAIR = r"[a-z][a-z0-9-]{1,31}s"
ZH_NOUN = r"(?:(?![我你他她了的太这那就还着])[㐀-鿿]){1,10}"
AIM = (
    r"(?:(?:right |exactly )?where |(?:what(?:ever)?|that) )?"
    r"(?:i(?:'m| am) (?:aiming|aimed|pointing|looking)|i (?:aim|point|look))"
    r"(?: (?:straight )?(?:at|to))?(?: (?:right )?now)?"
    r"|(?:right |directly )?(?:under|in) (?:my|the) (?:crosshairs?|reticle|sights?)"
)
SIGHT = (
    r"(?:我(?:现在)?)?(?:正(?:在)?)?(?:瞄准|瞄着|指着|对准|准星(?:正)?(?:对着|指着|瞄着|对准|中心|中央|正中间)"
    r"|视线(?:正)?对着)"
)


def english(expr):
    return rf"(?<![a-z0-9_-])(?:{expr})(?![a-z0-9_-])"


def rank(side, zh):
    en = rf"{side}[ -]?most|(?:on |to |at )?(?:the )?(?:very )?(?:far|extreme) {side}"
    return english(en) + rf"|最(?:靠|偏)?{zh}(?:手)?[边侧头面端]?|{zh}(?:手)?[边侧]最(?:靠)?(?:边上|外头|外面|外侧|外)"


def side(word, zh):
    en = rf"(?:(?:off )?(?:on|to|at|from) (?:my|the|your|our) )?{word}(?:[ -]hand)?(?: side)?"
    return english(en) + rf"|{zh}(?:手)?[边侧面头端]"


def distance(en, zh):
    return english(en) + rf"|(?:[离靠贴跟距]?(?:我(?:们)?|你))?[最更较]{zh}|{zh}处"


DIRECTIONS = {
    "gaze": english(AIM) + "|" + SIGHT,
    "leftmost": rank("left", "左"),
    "rightmost": rank("right", "右"),
    "left": side("left", "左"),
    "right": side("right", "右"),
    "near": distance(r"(?:clos|near)(?:er|est)", "近"),
    "far": distance(r"f[au]rth(?:er|est)(?: away)?", "远"),
}
DIRECTION = "|".join(f"(?<{key}>{pattern})" for key, pattern in DIRECTIONS.items())

# Parse complete, positive requests only. A comparison of "the two" also
# constrains the cardinality of the group. Pronouns never mean a noun wildcard.
EN_REQUEST = (
    rf"\A(?:{ADDRESS},? )?(?:(?:yeah|yes|okay|uh-huh|sure),? )?"
    rf"(?:(?:of|between) (?:the |those )?two (?<front>{PAIR}),? )?"
    rf"(?:please |just )?(?:(?:can|would|could|will) you )?(?:please |just )?"
    rf"(?:{VERB}(?: up)? |(?:do|pick|choose|select|go with) )?"
    rf"(?:(?:the|that|this|whichever) )?(?:(?<edge>(?:very )?(?:first|last)) )?"
    rf"(?:(?<before>{HEAD})(?:'s| is| that's| that is)? {AXIS}"
    rf"|{AXIS} of (?:the |those )?two (?<pair>{PAIR})"
    rf"|{AXIS}(?: (?<after>{HEAD}))?)"
    rf"(?: (?:to |from )?(?<origin>me|you|us))?"
    rf"(?:,? (?:please|thanks|thank you|for me|{ADDRESS}|would you|will you))?[.!?]?\z"
)
# Chinese count classifiers are grammatical slots, not a table of game types.
CLASSIFIER = "[个只件架台把面艘辆颗棵条串盏座扇口支组张本盆枚封片卷瓶块套根双幅匹头朵份]"
ZH_REQUEST = (
    rf"\A(?:{ADDRESS},?)?(?:请|麻烦你?)?(?:你)?(?:就|给我|帮我)?(?:把|给)?"
    rf"(?:{VERB}(?:一下|下|好)?)?{AXIS}的?"
    rf"(?:(?:那|这)一?{CLASSIFIER})?(?<kind>{NAME}|{ZH_NOUN}?)??"
    rf"(?:,?(?:今天|现在|先)?(?:麻烦你?|帮我|给我|给|拿去|请)?{VERB}(?:去|来|一下|下|好)?)?"
    rf"(?:,?(?:麻烦(?:你)?了?|就(?:可以|行|好)))?[啦吧啊呗呢嘛哦呀]?"
    rf"(?:[,;](?<mine>[远近])处的(?:归|交给|由)?我(?:来|负责|处理|来负责|来处理)?)?[.!]?\z"
)
# With a predicate ("that one ... is too ..."), use the demonstrative only
# when the host itself supplies that classifier in multiple instance aliases.
ZH_PREDICATE = (
    rf"\A(?:{ADDRESS},?)?{AXIS}的?(?<group>[那这]{CLASSIFIER})"
    rf"[㐀-鿿]{{1,3}}(?:太|有点|比较)[㐀-鿿]{{1,2}},(?:麻烦你?|帮我|给我|请)?{VERB}(?:一下)?[吧啊呗]?[.!]?\z"
)
BARRIER = (
    english(r"not|no|never|stop|cancel|wait|if|unless|until|later|when|after|before|don't|don't ever|do not")
    + r"|[不别莫勿甭禁没未停等]|取消|如果|要是|还没|以后|之后|千万|再说|先别|稍后"
)
CONFLICT = (
    rf"(?:{HEAD} {AXIS} (?:of|relative to|next to) |{HEAD} {AXIS}[,; ]+"
    rf"(?:no|not|or|and|but|wait|sorry|actually|i mean)\b.*\b(?:left|right)\b)"
)
HINT = r"[左右远近瞄指准视]|left|right|aim|sight|crosshair|reticle|look|point|clos|near|farth|furth"
# Optional class aliases use literal tokens. No host string is compiled as
# a pattern. A longer English slot is tried only for an explicit class map.
MODIFIERS = r"(?:[a-z][a-z0-9-]{0,31} ){0,2}"
TAG_REQUEST = EN_REQUEST.replace(HEAD, MODIFIERS + EN_NOUN).replace(PAIR, MODIFIERS + PAIR)
TAG_UNIT = CLASSIFIER[:-1] + "株束]"
# In a counted comparison, the second demonstrative must repeat the same
# classifier or leave it implicit. Only an explicit class can use this form.
ZH_TWO = (
    rf"\A(?:{ADDRESS},?)?(?:请|麻烦你?)?(?:就|给我|帮我)?(?:把|给)?(?:{VERB}(?:一下|下)?)?"
    rf"[这那]?两(?<unit>{TAG_UNIT})(?<counted>{ZH_NOUN}?)(?:里面|里|当中|中),?"
    rf"(?:请|麻烦你?)?(?:给我|帮我)?(?:{VERB}(?:一下|下)?)?{AXIS}的?"
    rf"(?:[这那]?一?\k<unit>)?(?:,?(?:给我|帮我)?{VERB}(?:一下|下)?)?[吧啊呗]?[.!]?\z"
)
ZH_TAGGED = ZH_TWO + "|" + ZH_REQUEST.replace(CLASSIFIER, TAG_UNIT)
RESERVED = (
    english(r"one|two|both|other|another|whatever|whichever|whoever|it|them|this|that|these|those|"
            r"the|any|either|or|and|then|instead|except|all|none|me|you|first|last|now|please|thanks|"
            r"three|four|five|six|seven|eight|nine|ten")
    + rf"|它|[零一二两三四五六七八九十几]{TAG_UNIT}|另一个|或者|还是|然后|算了"
)
CLASS_ALIAS = rf"\A(?!.*(?:{BARRIER}|{DIRECTION}|{RESERVED}))(?:{MODIFIERS}{EN_NOUN}|{ZH_NOUN})\z"
RULES = dict(hint=HINT, direction=DIRECTION, english=EN_REQUEST, chinese=ZH_REQUEST,
             predicate=ZH_PREDICATE, barrier=BARRIER, conflict=CONFLICT, tagged=TAG_REQUEST, zh_tagged=ZH_TAGGED)


def install_classes(files, cs, gd, replace):
    pattern = json.dumps(CLASS_ALIAS, ensure_ascii=False)
    name = cs + "SpeechGlossary.cs"
    replace(files, name, "A matching term can only veto a proposal. It can never nominate a target.",
            "Public nouns can veto a proposal. Optional class terms restrict spatial comparisons to live tags.")
    ctor = "        public SpeechGlossary(IEnumerable<string> publicNouns, IEnumerable<string> sharedNicknames)"
    managed = (HERE / "SpokenClasses.cs.inc").read_text("utf8").replace("@alias@", pattern)
    replace(files, name, ctor, ctor + "\n" + managed.rstrip())
    anchor = "            if (publicNouns == null)"
    replace(files, name, anchor, """            if (spokenClasses == null) throw new ArgumentNullException(nameof(spokenClasses));
            if (spokenClasses.Count > 256)
                throw new ArgumentException("Provide at most 256 class aliases.", nameof(spokenClasses));
""" + anchor)
    replace(files, name, "if (Forbidden(original))",
            r"if (Forbidden(original) || spokenClasses.Count != 0 && original.IndexOf('\ue003') >= 0)")
    replace(files, name, "                requireFullName.Add(term);\n            }",
            "                requireFullName.Add(term);\n            }\n"
            "            classTags = CopyClasses(spokenClasses, out classForms);")

    name = gd + "speech_glossary.gd"
    replace(files, name, "A public, localized noun list. It can only veto, never supply a candidate.",
            "Public names veto missing references. Optional classes restrict spatial comparisons to live tags.")
    script = (HERE / "spoken_classes.gd.inc").read_text("utf8").replace("@alias@", pattern)
    replace(files, name, "## Optional public names that cannot identify a target without a longer term.\n"
            "func load_nouns(nouns: Array, shared_nicknames: Array = []) -> bool:", script.rstrip())
    replace(files, name, "\tfor word in nouns:\n", """\tfor word in nouns:
\t\tif not spoken_classes.is_empty() and word is String and word.contains("\\ue003"):
\t\t\treturn false
""")
    replace(files, name, "\t_require_full_name = blocked", """\tvar classes := _copy_classes(spoken_classes, nodes)
\tif classes.size() != spoken_classes.size():
\t\treturn false
\tclasses.make_read_only()
\tvar forms := classes.keys()
\tfor term: String in classes:
\t\tif _word(term.unicode_at(0)):
\t\t\tforms.append(_plural_class(term))
\tforms.make_read_only()
\t_class_forms = forms
\t_spoken_classes = classes
\t_require_full_name = blocked""")

    # Ship the guide alongside the API. Keep the immutable source kit intact.
    kit = cs.removesuffix("CSharp/Runtime/")
    for lang, label, reference in (("", "Spoken classes", "References"), (".zh-CN", "语音类别", "参照物")):
        readme = "README" + lang + ".md"
        path = "grounding/" + readme
        if kit + readme in files:
            link = f"[{reference}](reference/{readme})"
            replace(files, kit + readme, link, link + f" · [{label}]({path})")
            files[kit + path] = (HERE / readme).read_bytes()


def source(name):
    data = (HERE / name).read_text("utf8")
    for key, pattern in RULES.items():
        marker = "@" + key + "@"
        if data.count(marker) != 1:
            raise ValueError("Spatial expression missing or repeated: " + key)
        data = data.replace(marker, json.dumps(pattern, ensure_ascii=False))
    return data.encode()


def install(files, cs, gd, replace, component):
    name = cs + "SpatialGroup.cs"
    managed = source("SpatialGroup.cs")
    script = source("spatial_group.gd.inc")
    if name in files:
        if (files[name] == managed and script in files[gd + "speech_reader.gd"] and
                b"CopyClasses(spokenClasses, out classForms);" in files[cs + "SpeechGlossary.cs"] and
                b"_copy_classes(spoken_classes, nodes)" in files[gd + "speech_glossary.gd"] and
                files[cs + "ClauseReading.cs"].count(b"var spatial = ReadSpatialGroup(") == 1 and
                files[gd + "speech_reader.gd"].count(b"var spatial := _read_spatial_group(") == 1):
            return
        raise ValueError("Conflicting spatial group reader")
    install_classes(files, cs, gd, replace)
    files[name] = managed
    anchor = "            if (n == 0 && subject.Length > 0 && text.IndexOf(' ') >= 0)"
    replace(files, cs + "ClauseReading.cs", anchor, """            if (subject.Length == 0 && n <= 1 && a <= 1 && (a != 0 || offered != "") &&
                (n == 0 || u.Collision) && SpatialGroup.Hint.IsMatch(line))
            {
                var spatial = ReadSpatialGroup(u, text, frame, tick, offered, reply);
                if (spatial != null) return spatial;
            }
            if (reply.Route == "preview" && glossary.HasSpokenClasses && SpatialGroup.Hint.IsMatch(line) &&
                SpatialGroup.Direction.IsMatch(line) && (glossary.MentionsClass(line) ||
                u.Names.Any(noun => glossary.SpokenTag(noun.Alias) != ""))) return Hold("unverified_category");
""" + anchor)

    name = gd + "speech_reader.gd"
    anchor = '\tif n == 0 and subject != "" and text.contains(" "):'
    replace(files, name, anchor, """\tif (subject == "" and n <= 1 and a <= 1 and (a != 0 or offered != "")
\t\t\tand (n == 0 or u.collision) and _sg_hint.search(line) != null):
\t\tvar spatial := _read_spatial_group(u, text, frame, tick, offered, reply, scene)
\t\tif not spatial.is_empty():
\t\t\treturn spatial
\tif (reply.route == "preview" and not _glossary._spoken_classes.is_empty()
\t\t\tand _sg_hint.search(line) != null and _sg_direction.search(line) != null):
\t\tif _glossary._mentions_class(line):
\t\t\treturn _hold("unverified_category")
\t\tfor noun: Dictionary in u.names:
\t\t\tif _glossary._spoken_classes.has(noun.term):
\t\t\t\treturn _hold("unverified_category")
""" + anchor)
    files[name] += b"\n\n" + script
