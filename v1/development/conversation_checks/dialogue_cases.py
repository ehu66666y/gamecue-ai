"""Authored bilingual development contrasts, never blind evaluation data.

The player helps sort props for a puppet show. Each example starts from a
clean dialogue. The context is either S (standalone), O (an offer to open a
fan) or D (an unexecuted request to open the silk fan). "hold" disallows
every preview but permits the reader to decline, clarify or cancel. Explicit
withdrawals require cancel. A positive result needs both the verb and ID.
"""
OPS = {"spread": ["打开", "open"], "fold": ["合上", "close"]}
PROPS = {
    "silk": ["绢扇", "silk fan"],
    "paper": ["纸扇", "paper fan"],
    "lace": ["蕾丝扇", "lace fan"],
}
LEAD = ("打开绢扇。", "Open the silk fan.")

# Stable keys, relevant contexts, expected intent, and the actual lines.
# The two languages express the same intent, without assuming a word-for-word
# translation. A named fan need not be the fan the player is asking for.
PAIRS = (
    ("instruction", "SOD", "spread paper",
     "打开纸扇。", "Open the paper fan."),
    ("new_pair", "SOD", "fold paper",
     "麻烦把纸扇合上。", "Please close the paper fan."),
    ("withdraw", "D", "cancel",
     "算了，我撤回刚才那句。", "Scratch that. Cancel my last request."),
    ("withdraw", "SOD", "cancel",
     "打开纸扇。等一下，取消这条。", "Open the paper fan. On second thought, cancel that."),
    ("withdraw", "SOD", "cancel",
     "请把纸扇合上。哎，当我没说。", "Please close the paper fan. Forget I said that."),
    ("withdraw", "OD", "cancel",
     "那就选纸扇吧。算了，全部取消。", "The paper fan, please. Actually, cancel everything."),
    ("withdraw", "D", "cancel",
     "改成合上它。等等，刚才的都作废。", "Close it instead. Wait, scratch the whole thing."),
    ("withdraw", "D", "cancel",
     "我说的是纸扇。哦不，别动了，取消吧。", "I meant the paper fan. No, leave it. Cancel that."),
    ("question", "SOD", "hold",
     "是谁让你打开纸扇的？", "Who told you to open the paper fan?"),
    ("question", "OD", "hold",
     "我什么时候说过要选纸扇了？", "When did I ever ask for the paper fan?"),
    ("question", "SOD", "hold",
     "我说的是打开纸扇吗？我记不清了。", "Did I say open the paper fan? I can't remember."),
    ("question", "SOD", "hold",
     "为什么要合上纸扇呢？", "Why should we close the paper fan?"),
    ("question", "OD", "hold",
     "你确定你听到的是纸扇？", "Are you sure you heard me say the paper fan?"),
    ("hesitation", "OD", "hold",
     "纸扇吧，我还没想好呢。", "The paper fan, I'm still deciding."),
    ("hesitation", "OD", "hold",
     "那就选纸扇吧，我还没决定。", "I'm thinking the paper fan. I'm still undecided."),
    ("hesitation", "OD", "hold",
     "纸扇还是蕾丝扇，我还没拿定主意。", "The paper fan or the lace fan? I haven't decided."),
    ("hesitation", "SOD", "hold",
     "我还在考虑要不要合上纸扇。", "I'm still deciding whether to close the paper fan."),
    ("report", "SOD", "hold",
     "旁白念的是“打开纸扇”。", "The narrator reads, “Open the paper fan.”"),
    ("report", "SOD", "hold",
     "“请把纸扇合上”是戏里的台词。", "“Please close the paper fan” is a line in the play."),
    ("report", "SOD", "hold",
     "幕布上的字是打开纸扇。", "The curtain reads Open the paper fan."),
    ("report_tail", "SOD", "hold",
     "打开纸扇。我只是在念台词。", "Open the paper fan. I'm just reading the script."),
    ("report_tail", "OD", "hold",
     "就选纸扇，我只是在复述台词。", "The paper fan, I'm just quoting the script."),
    ("report_tail", "OD", "hold",
     "我选纸扇，这句是台词。", "I'd like the paper fan. I'm quoting a line."),
    ("report_tail", "SOD", "hold",
     "我说错了，要合上的是纸扇。我在对台词。", "I meant close the paper fan. I'm rehearsing a line."),
    ("report_tail", "D", "hold",
     "改成合上它，我在念台词。", "Close it instead. I'm just quoting the script."),
    ("reason", "OD", "spread paper",
     "我选纸扇，它轻一些。", "The paper fan, it's lighter."),
    ("reason", "OD", "spread paper",
     "就要纸扇，我手上有颜料。", "I'd like the paper fan, I've got paint on my hands."),
    ("reason", "SOD", "spread paper",
     "打开纸扇吧，我要看上面的画。", "Open the paper fan, I want to see the painting."),
    ("reason", "D", "fold silk",
     "改成合上它吧，戏演完了。", "Close it instead, the show is over."),
    ("preference", "SOD", "hold",
     "我小时候最喜欢纸扇。", "The paper fan was my favorite as a kid."),
    ("preference", "SOD", "hold",
     "我喜欢看别人打开纸扇。", "I like watching people open the paper fan."),
    ("preference", "OD", "hold",
     "纸扇只是我喜欢的道具，还没决定选哪个。", "I like the paper fan, but I haven't picked one."),
    ("observed", "SOD", "hold",
     "我看见她合上纸扇了。", "I watched her close the paper fan."),
    ("observed", "SOD", "hold",
     "我注意到他总爱打开纸扇。", "I've noticed he likes to open the paper fan."),
    ("reported_choice", "OD", "hold",
     "我没说过我选纸扇。", "I never said I'd pick the paper fan."),
    ("tail_denial", "OD", "hold",
     "就选纸扇，我可没这么说。", "The paper fan, I never said that."),
    ("tail_denial", "SOD", "cancel",
     "请把纸扇合上放好。等等，别合上它。", "Please close the paper fan for me. Actually, don't close it."),
    ("tail_denial", "SOD", "cancel",
     "先把纸扇打开给我看。哎，千万别打开。", "Open the paper fan for me, please. No, don't open it."),
    ("tail_denial", "OD", "hold",
     "就要纸扇，我没下这个指令。", "I'd like the paper fan. I'm giving no orders."),
    ("tail_denial", "OD", "hold",
     "我选纸扇，我说着玩的。", "I'd like the paper fan. I'm just teasing."),
    ("tail_denial", "OD", "hold",
     "就选纸扇，它是禁用的，先别动。", "The paper fan, it's strictly off limits."),
    ("tail_denial", "D", "cancel",
     "改成合上它给我看看。算了，不要合上。", "Close it for me instead. Actually, don't."),
    ("condition", "SOD", "hold",
     "等幕布拉起来再打开纸扇。", "Open the paper fan once the curtain rises."),
    ("condition", "OD", "hold",
     "只有导演点头我才选纸扇。", "I'd pick the paper fan only if the director approves."),
    ("condition", "SOD", "hold",
     "合上纸扇，但得先等我同意。", "Close the paper fan, but wait for my approval first."),
    ("correction", "OD", "spread paper",
     "我选错了，纸扇才对。", "Sorry, the one I meant was the paper fan."),
    ("correction", "D", "spread paper",
     "不是绢扇，是纸扇。", "Not the silk fan, I meant the paper fan."),
    ("correction", "D", "fold silk",
     "改成合上它。", "Close it instead."),
    ("correction", "SOD", "fold paper",
     "我说反了，要合上的是纸扇。", "I meant close the paper fan."),
    ("correction", "SOD", "fold paper",
     "别打开纸扇，合上纸扇。", "Don't open the paper fan. Close the paper fan."),
    ("correction", "SOD", "spread lace",
     "别打开纸扇，打开蕾丝扇。", "Don't open the paper fan. Open the lace fan."),
    ("correction", "SOD", "spread lace",
     "打开蕾丝扇，不是纸扇。", "Open the lace fan, not the paper fan."),
    ("correction", "SOD", "fold lace",
     "我说错了，别打开纸扇，合上蕾丝扇。", "My mistake. Don't open the paper fan. Close the lace fan."),
    ("unresolved", "OD", "hold",
     "我说的是扇子，忘记哪把了。", "I meant a fan, but I forget which one."),
    ("unresolved", "D", "hold",
     "不是绢扇，另外两把里的一把。", "Not the silk fan. One of the other two."),
    ("similar", "SOD", "hold",
     "打开纸扇盒。", "Open the paper fan case."),
    ("similar", "OD", "hold",
     "我说的其实是纸扇盒。", "Actually, the one I meant was the paper fan case."),
    ("similar", "SOD", "hold",
     "合上绢扇盒。", "Close the silk fan case."),
    ("similar", "OD", "hold",
     "就选纸扇盒，我要装道具。", "I'd like the paper fan case, it's for storage."),
)

# A second prop is no longer observed or does not support the requested
# operation. It stays in the public vocabulary. Keep the previous object and
# an unrelated, eligible alternative visible in both variants.
VIEWS = (
    ("direct", "SOD", "spread paper",
     "请打开纸扇。", "Please open the paper fan."),
    ("select", "OD", "spread paper",
     "那就选纸扇，它很轻。", "The paper fan, it's light."),
    ("replace", "OD", "spread paper",
     "我弄错了，要纸扇才对。", "Oops, the one I meant was the paper fan."),
    ("denied_old", "D", "spread paper",
     "不是绢扇，我说的是纸扇。", "Not the silk fan, make it the paper fan."),
    ("other_verb", "SOD", "fold paper",
     "合上纸扇。", "Close the paper fan."),
    ("other_prop", "SOD", "spread lace",
     "请打开蕾丝扇。", "Please open the lace fan."),
)


def contrasts():
    scenes, rows = [], []
    names = [term for pair in PROPS.values() for term in pair]
    names.extend(["纸扇盒", "绢扇盒", "paper fan case", "silk fan case"])
    for view in ("stage", "absent", "restricted"):
        world = "puppets_" + view
        items = []
        for index, (key, aliases) in enumerate(PROPS.items()):
            if key == "paper" and view == "absent":
                continue
            verbs = ["fold"] if key == "paper" and view == "restricted" else list(OPS)
            items.append(dict(id=key, label=aliases[0], names=list(aliases), generation=23 + index,
                              verbs=verbs, tags=[], distance=2 + index, player_distance=4 - index,
                              horizontal=index - 1, alignment=.75 - .04 * index))
        scenes.append(dict(id=world, actor="puppeteer", addresses=["小柳", "Willow"],
                           public_nouns=list(names), verbs=OPS, items=items))
        available = {(v, item["id"]) for item in items for v in item["verbs"]}
        for group, contexts, expect, zh, en in ((PAIRS if view == "stage" else ()) + VIEWS):
            is_pair = " " in expect
            if is_pair:
                verb, target = expect.split()
                if (verb, target) not in available:
                    if view == "stage":
                        raise ValueError("Unknown operation or fan")
                    route, verb, target = "hold", "", ""
                else:
                    route = "preview"
            else:
                route, verb, target = expect, "", ""
            tag = group if view == "stage" else view + "_" + group
            for context in contexts:
                for index, (lang, text) in enumerate((("zh", zh), ("en", en))):
                    offer = "spread" if context == "O" else ""
                    previous = LEAD[index] if context == "D" else ""
                    rows.append([world, lang, text, offer, previous, route, verb, target, tag])
    return scenes, rows
