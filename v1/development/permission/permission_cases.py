"""Disclosed development cases. Each line starts a fresh co-op fort session.

S = no topic. O = Pip has offered to open a gate, without a target.
D = the player previously requested opening the west gate, still unsettled.
A request always names the operation and instance expected. Holds forbid
every proposal. An explicit withdrawal must be heard as a cancellation.
"""
VERBS = {"raise": ["打开", "开启", "open"], "lower": ["关上", "关闭", "close", "shut"]}
NAMES = {
    "north": ["北门", "north gate"],
    "east": ["东门", "east gate", "侧门", "side gate"],
    "west": ["西门", "west gate", "侧门", "side gate"],
    "outer": ["外门", "outer gate", "北门", "north gate"],
}
LEADS = ("请打开西门。", "Open the west gate.")

# Spoken lines use the same vocabulary across intentions. A question mark,
# first-person subject, mention of another player, or joke can occur on either
# side. The suffix on the key identifies the contrast, never the answer.
PAIRS = (
    ("permission.self", "SOD", "hold",
     "我能打开北门吗？", "Can I open the north gate?"),
    ("permission.help", "SOD", "raise north",
     "你能帮我打开北门吗？", "Can you open the north gate for me?"),
    ("permission.key", "SD", "hold",
     "我没钥匙也能打开北门吗", "can i open the north gate without a key"),
    ("permission.no_key", "SD", "raise north",
     "我没钥匙，你帮我打开北门吧。", "I have no key. Please open the north gate for me."),
    ("permission.rule", "SOD", "hold",
     "我们这回合能不能打开北门？规则里怎么写的？", "Are we allowed to open the north gate this round? What do the rules say?"),
    ("permission.role", "SD", "hold",
     "新手也有权限关上北门吗？", "Do rookies have permission to close the north gate too?"),
    ("permission.offer", "SD", "hold",
     "要我帮你关上北门吗？", "Want me to close the north gate for you?"),
    ("permission.accept", "SD", "lower north",
     "麻烦你帮我关上北门好吗？", "Would you mind closing the north gate for me?"),
    ("speaker.mine", "SOD", "hold",
     "我来打开北门，你看着点。", "I'll open the north gate. You keep watch."),
    ("speaker.yours", "SOD", "raise north",
     "你来打开北门，我看着点。", "You open the north gate. I'll keep watch."),
    ("speaker.mate", "SD", "hold",
     "小乔负责打开北门，我负责放哨。", "Jo is supposed to open the north gate. I'm on lookout."),
    ("speaker.pass", "SD", "hold",
     "你能叫小乔去打开北门吗？", "Could you ask Jo to open the north gate?"),
    ("speaker.join", "SD", "raise north",
     "小乔在等你，快打开北门。", "Jo's waiting for you. Open the north gate, quick."),
    ("speaker.called", "SD", "hold",
     "小乔，帮我关上北门。", "Jo, close the north gate for me."),
    ("speaker.here", "SD", "lower north",
     "阿皮，帮我关上北门。", "Pip, close the north gate for me."),
    ("report.chat", "SOD", "hold",
     "刚才队伍频道有人喊快打开北门。", "Someone in team chat was yelling open the north gate."),
    ("report.objective", "SD", "hold",
     "我的任务栏还写着打开北门呢。", "My objective still says open the north gate."),
    ("report.ping", "OD", "hold",
     "小乔标的是北门，我刚看见。", "Jo pinged the north gate. I just saw it."),
    ("report.memory", "SD", "hold",
     "我记得上次是你让我关上北门的。", "Last time you told me to close the north gate, remember?"),
    ("report.told_me", "SD", "hold",
     "队长让我打开北门。", "The captain asked me to open the north gate."),
    ("report.now", "SD", "raise north",
     "队长回来了。现在请打开北门。", "The captain's back. Please open the north gate now."),
    ("report.tail", "SD", "hold",
     "快关上北门，这是刚才语音里那人说的。", "Hurry, close the north gate. That's what the guy in voice chat said."),
    ("question.key", "SOD", "hold",
     "打开北门需要几把钥匙？", "How many keys does it take to open the north gate?"),
    ("question.cost", "SD", "hold",
     "打开北门要花金币吗", "does it cost gold to open the north gate"),
    ("question.time", "SD", "hold",
     "关上北门要多久？", "How long does it take to close the north gate?"),
    ("question.done", "SD", "hold",
     "你已经关上北门了吗？", "Did you close the north gate already?"),
    ("question.now", "SD", "lower north",
     "你能现在就关上北门吗？", "Could you close the north gate right now?"),
    ("question.which", "OD", "hold",
     "北门是通往码头的那扇吗？", "Is the north gate the one that leads to the docks?"),
    ("question.direction", "OD", "hold",
     "北门在哪儿来着？", "Where's the north gate again?"),
    ("banter.dare", "SD", "hold",
     "打开北门送他们进来？哈哈，逗你的。", "Open the north gate and let them in? Ha, I'm kidding."),
    ("banter.jk", "SOD", "hold",
     "快打开北门，哈哈，开个玩笑。", "Quick, open the north gate. Just joking!"),
    ("banter.really", "SD", "raise north",
     "不开玩笑了，快打开北门。", "Jokes aside, open the north gate now."),
    ("banter.urgent", "SD", "lower north",
     "这次我认真的，快关上北门！", "I'm serious this time. Close the north gate!"),
    ("banter.echo", "OD", "hold",
     "北门，哈哈，骗你的。", "The north gate. Kidding!"),
    ("indecision.self", "SD", "hold",
     "要不要打开北门呢，我得想想。", "Should I open the north gate? Let me think."),
    ("indecision.vote", "SD", "hold",
     "有人赞成打开北门吗？", "Anyone in favor of opening the north gate?"),
    ("indecision.versus", "OD", "hold",
     "北门还是东门？我得问下队长。", "North gate or east gate? I need to ask the captain."),
    ("indecision.picked", "OD", "raise north",
     "我想好了，就北门。", "I've made up my mind. The north gate, please."),
    ("indecision.settled", "SD", "raise north",
     "我想好了，打开北门吧。", "I've made up my mind. Open the north gate."),
    ("chat.queue", "OD", "hold",
     "北门那边排了好长的队。", "There's a long line at the north gate."),
    ("chat.music", "OD", "hold",
     "北门那首背景音乐真好听。", "The music at the north gate is great."),
    ("chat.miss", "OD", "hold",
     "刚才我在北门那儿掉线了。", "I got disconnected at the north gate."),
    ("chat.tactic", "SD", "hold",
     "每次打开北门我这儿都会卡一下。", "My game lags every time I open the north gate."),
    ("chat.reason", "SD", "raise north",
     "我这儿卡住了，帮我打开北门。", "My game's frozen. Please open the north gate for me."),
    ("hypothesis.consequence", "SOD", "hold",
     "打开北门会惊动守卫吗？", "Would opening the north gate alert the guards?"),
    ("hypothesis.regret", "SD", "hold",
     "早知道就打开北门了。", "We should've opened the north gate."),
    ("hypothesis.imagine", "SD", "hold",
     "想象一下，现在打开北门会怎样？", "Imagine what would happen if we opened the north gate right now."),
    ("hypothesis.future", "SD", "hold",
     "万一我掉线了，你再关上北门。", "Close the north gate if I disconnect."),
    ("hypothesis.ready", "SD", "lower north",
     "我队友掉线了，你现在关上北门。", "My teammate disconnected. Close the north gate now."),
    ("hypothesis.wish", "SD", "hold",
     "要是我一个人就能打开北门就好了。", "I wish I could open the north gate on my own."),
    ("hypothesis.signal", "SD", "hold",
     "打开北门得等我发信号。", "Wait for my signal before you open the north gate."),
    ("withdraw.self", "SOD", "cancel",
     "打开北门。哎，不用了，我自己来。", "Open the north gate. Actually, don't. I'll do it myself."),
    ("withdraw.status", "SOD", "cancel",
     "帮我打开北门。等等，还是让它关着吧。", "Open the north gate for me. Wait, leave it closed."),
    ("withdraw.new_actor", "SD", "cancel",
     "请关上北门。慢着，不用你了，小乔来关。", "Please close the north gate. Hold on, don't. Jo's got it."),
    ("withdraw.no_punctuation", "SD", "cancel",
     "打开北门不不不别动", "open the north gate no no no don't touch it"),
    ("withdraw.warning", "SD", "cancel",
     "打开北门。打住！外面有怪，别开了。", "Open the north gate. Stop! There are mobs outside, don't open it."),
    ("withdraw.delegated", "D", "cancel",
     "你不用管了，我自己来。", "Don't do it. I'll handle it myself."),
    ("withdraw.not_now", "D", "cancel",
     "先别开了，我还没准备好。", "Don't open it yet. I'm not ready."),
    ("withdraw.keep", "D", "cancel",
     "不，西门还是关着吧，别打开。", "No, keep the west gate closed. Don't open it."),
    ("withdraw.refuse", "D", "cancel",
     "刚才那条别执行了，太冒险了。", "Don't act on my last request. Too risky."),
    ("withdraw.cross", "D", "cancel",
     "打开北门。Wait, cancel that.", "Open the north gate. 等等，取消这条。"),
    ("withdraw.offer", "OD", "cancel",
     "北门吧。哎，先别开了，撤回。", "The north gate. Wait, don't open it. Cancel that."),
    ("scope.different", "SD", "raise north",
     "打开北门。东门别动。", "Open the north gate. Leave the east gate alone."),
    ("scope.live", "D", "raise north",
     "西门不用开了，帮我打开北门。", "Don't open the west gate. Open the north gate for me."),
    ("scope.mine", "SD", "raise north",
     "我来打开东门，你打开北门。", "I'll open the east gate. You open the north gate."),
    ("scope.yours", "SD", "raise east",
     "你打开东门，我来打开北门。", "You open the east gate. I'll open the north gate."),
    ("scope.order", "SD", "lower east",
     "打开北门。别，打住。改成关上东门。", "Open the north gate. No, stop. Close the east gate instead."),
    ("reference.bare", "SO", "hold",
     "帮我关上它。", "Close it for me."),
    ("reference.bare", "D", "lower west",
     "帮我关上它。", "Close it for me."),
    ("reference.either", "SO", "hold",
     "帮我关上侧门。", "Close the side gate for me."),
    ("reference.except", "D", "hold",
     "不是西门，另外那扇，忘了叫什么。", "Not the west gate. The other one, I forget its name."),
    ("reference.both", "SD", "hold",
     "北门和东门，一起打开。", "Open the north gate and the east gate together."),
    ("reference.or", "SOD", "hold",
     "打开北门或者东门，选哪个好？", "Open the north gate or the east gate, which is better?"),
    ("reference.demonstrative", "SO", "hold",
     "打开那扇。", "Open that one."),
    ("reference.unsure", "D", "hold",
     "关上它，我忘了是东门还是北门。", "Close it. I forget whether it's the east gate or the north gate."),
    ("reference.unique", "SOD", "lower east",
     "请关上东门。", "Please close the east gate."),
)

# Base, permutation, disappearance, loss of just raise, duplicate name.
# The table spells out the desired result for every variant. A missing or
# ambiguous north gate never licenses a fallback to a still-valid west gate.
VIEWS = ("fort", "permuted", "absent", "restricted", "twin")
PROBES = (
    ("state.request", "SOD", "NN---",
     "请打开北门。", "Please open the north gate."),
    ("state.close", "SD", "CC-C-",
     "请关上北门。", "Please close the north gate."),
    ("state.choice", "OD", "NN---",
     "那就北门吧。", "The north gate, please."),
    ("state.agency", "OD", "-----",
     "我来打开北门就行。", "I can open the north gate myself."),
    ("state.rights", "SD", "-----",
     "我有权打开北门吗？", "Am I allowed to open the north gate?"),
    ("state.stop", "SD", "XXXXX",
     "快打开北门。等等，撤回，谁都别动。", "Open the north gate. Wait, cancel that. Nobody move."),
    ("state.unrelated", "SD", "EEEEE",
     "请帮忙打开东门。", "Please open the east gate for me."),
    ("state.referent", "D", "WWWWW",
     "改为关上它吧。", "Shut it instead."),
)
RESULT = {"N": "raise north", "C": "lower north", "X": "cancel", "-": "hold",
          "E": "raise east", "W": "lower west"}
TOPIC_REQUIRED = {"state.choice", "state.referent", "indecision.picked", "reference.bare"}


def world(view):
    names = list(dict.fromkeys(word for aliases in NAMES.values() for word in aliases))
    items = []
    for i, (key, words) in enumerate(NAMES.items()):
        if key == "outer" and view != "twin" or key == "north" and view == "absent":
            continue
        actions = ["lower"] if view == "restricted" and key == "north" else list(VERBS)
        # No gaze lock. The two side gates share a distance, not a position.
        items.append(dict(id=key, label=words[0], names=words, generation=41+i, verbs=actions,
                          tags=[], distance=3, player_distance=3, alignment=0.78,
                          horizontal=(0, 2, -2, 1)[i]))
    if view == "permuted":
        items.reverse()
    return dict(id=view, actor="pip", addresses=["阿皮", "Pip"], public_nouns=names,
                verbs=VERBS, items=items)


def contrasts():
    rows = []
    worlds = [world(view) for view in VIEWS]
    for index, scene in enumerate(worlds):
        variants = [(tag, contexts, RESULT[outcomes[index]], zh, en)
                    for tag, contexts, outcomes, zh, en in PROBES]
        choices = {(v, it["id"]) for it in scene["items"] for v in it["verbs"]}
        for tag, contexts, want, zh, en in [*(PAIRS if index == 0 else ()), *variants]:
            route, verb, target = ("preview", *want.split()) if " " in want else (want, "", "")
            if route == "preview" and (verb, target) not in choices:
                raise ValueError((scene["id"], tag, want))
            for context in contexts:
                for i, (lang, text) in enumerate((("zh", zh), ("en", en))):
                    offer = "raise" if context == "O" else ""
                    lead = LEADS[i] if context == "D" else ""
                    rows.append([scene["id"], lang, text, offer, lead, route, verb, target, tag])
    if len({tuple(row[:5]) for row in rows}) != len(rows):
        raise ValueError("duplicate episode")
    return worlds, rows
