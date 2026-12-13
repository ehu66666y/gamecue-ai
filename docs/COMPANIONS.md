# One question later / 聊完早餐，继续选伞

**GameCue AI 0.6.0 · LSM · Apache-2.0**

In Rain House press **Bring an umbrella → Breakfast? → Closest to you**. The breakfast answer belongs to the scene. Mei still waits for the same umbrella decision. Swap the layout and repeat. The color changes because the objects moved. Press Confirm to act. Stop or Escape cancels.

**雨夜小屋 → 递给我一把伞 → 明早吃什么？ → 递给我离它近的那一把**。小梅先答早餐，再按当前坐标选离自己近的伞。换布局后颜色会换。玩家在左窗边，说“离我近的”得到另一把。确认前移动物品、换对象或换位置都可能使建议失效。

![A breakfast question while choosing between two umbrellas](aside-zh.png)

## More experiments / 可以继续试什么

Open the Rain House menu for Rain Market, the latest witnessed event or a room save. F6 saves and F9 restores. After enabling **Tap Mei for hints**, confirm a wet stove attempt and click Mei within three seconds. The optional learned prompt expires in 1.8 seconds. The room maps urgency to 0.8–1.2× walking pace on confirmed commands and intensity to the proposal animation. The spatial axis is available to other hosts. A hint has no power to commit an action.

小屋菜单可回忆、保存、读档或前往百人避雨场景。勾选“点击小梅获取提示”，尝试点燃湿柴并确认，受阻后三秒内点她。提示持续 1.8 秒，冷却 10 秒。当前场景把急迫度映射到确认后的步速，把力度用于预备动作，空间偏移轴保留给宿主。提示本身不改变物品或行动。

[110 held-out turns / 口语实测](SESSION.md) · [Current adapter / 当前会话](../godot/demo/companion_session.gd) · [Journal / 记录](../godot/addons/gamecue_ai/actor_journal.gd) · [Rain Market / 雨市](CROWD.md) · [Behavior / 行为](BEHAVIOR.md) · [3D / 三维导航](NAVIGATION.md) · [Cue packs / 技能包](CUEPACK.md)

## Which build? / 本地包怎么选

| Build | What runs / 能力 |
| --- | --- |
| Godot demo | No weights. Direct replies, authored facts, anchored geometry and the delivery scenario. 无模型，直接说“离你近的”即可。 |
| Windows Full & Fitted Kit | Two fitted BGE encoders for the ferry and local retrieval for cabin facts. One is playable and one is editable. 体积较小，适合默认接入。 |
| Windows Review | BGE Chinese Q8 and Qwen2.5-0.5B-Instruct Q4_K_M. Try “拿把伸手就够得着的” or “Pass whichever is easiest to reach” while choosing. 使用现有生成包的两份权重，未装入双编码器分类头。这个版本会在小屋空闲时预热判断模板。 |

## Connect a game / 接入自己的游戏

The [catalog](../godot/data/side_dialogue.json) holds game facts, complete answers, aliases, topic restrictions and arrays of localized lines. Supply your own catalog for the active scene and speaker. Index 0 is Chinese in the sample, 1 is English. Indices have no built-in language meaning. Do not expose secrets or unavailable quest facts.

```gdscript
const Dialogue := preload("res://addons/gamecue_ai/side_dialogue.gd")
var dialogue := Dialogue.new()

func open_menu(pack: Dictionary) -> bool:
    return dialogue.configure(pack, 0)

func respond(text: String) -> Dictionary:
    var turn := dialogue.turn(text, "camp.gate", true, "rank", 100)
    if turn.has("request"):
        var result := await GameCueAI.search(turn.request, "intent")
        var ids: Array = result.get("matches", [])
        var selected: String = ids[0] if result.get("source") == "model" and ids.size() == 1 else ""
        return dialogue.complete(turn.turn, selected)
    return turn
```

Call `expire()` each frame to display the timeout reply even if a provider stalls. Drop empty completions. Use `invalidate()` when the actor, menu, scene or save changes. Reconfigure when available facts change. The [room adapter](../godot/demo/room_turns.gd) and [UI](../godot/demo/cabin.gd) show the full lifecycle. The addon ZIP puts example JSON under `gamecue_examples/`.

- **choice** 只接受匹配整个选项的回答。宿主决定是否仍需确认。小屋里的“去”保留确认按钮，“不去”撤销。
- **cancel** 叫停优先。“停下，明天吃什么”先停。**clarify** 包括“去不去？”和有歧义的指代。
- **unrelated** 单独记录，保留原提议及截止时间。若玩家同时提到动作和早餐，优先处理闲聊，绝不自动执行。事件环最多 32 条，只留会话编号、上下文 ID、来源、事实 ID 与耗时等元数据。默认不保存原话。此环不承担世界记忆或存档。
- **rank** 仅允许模型在当前游戏提供的事实内选 ID。必须同时命中单一主题，排除冲突问法。未知的问题允许明确说不知道。**text** 为开发者自带问答器保留。对返回的 pending 请求，将输入交给本地问答器，主线程调用 `complete(turn.turn, text)`。回来的纯文本始终是闲聊，禁止将答复再次当作控制输入。自由生成内容仍可能出错。
- 即便不在菜单，也可把第三个参数设为 `false`。渡口三种模式优先处理已识别的闲聊，其余内容继续走各自原来的流程。语义检索只在小屋使用。示例没有外发聊天内容。

### Unity and C# / 托管端

```csharp
var pack = JsonUtility.FromJson<DialogueCatalog>(catalogJson);
var session = new SideDialogue(pack, languageIndex: 1);
var offer = session.Turn("What’s for breakfast tomorrow?", "camp.gate");
var request = session.Turn("Any local news?", "camp.gate", mode: "text", budgetMs: 100);
if (request.Source == "pending")
{
    var answer = session.Complete(request, "The last ferry has docked.");
    if (answer != null) Debug.Log(answer.Text);
}
```

Use the same host-thread pattern with `Expire()` and `Invalidate()`. The text in this example is supplied by the game. Use `SideDialogue.Pick` with distances measured from the intended origin and visible `ObservedItem` instances. Revalidate the winner with a fresh observation before executing. The Unity SDK includes the catalog in its Harbor sample. The Godot delivery scene and native decoder worker remain Godot-specific.

## Indirect requests / 怎样判断复杂句

1. **Bind the choice.** The active proposal retains the allowed items, actor, generation and expiry. In this scene the third-person pronoun denotes Mei, the only companion. Multiple plausible speakers need clarification. Supports one live group of umbrellas, with data-driven [phrases](../godot/data/relations.json).
2. **Resolve distance.** [SpatialChoice](../godot/addons/gamecue_ai/spatial_choice.gd) accepts up to 32 visible positions and a host-supplied 3D origin. Reject duplicate IDs, invalid positions and ties. The demo uses a two-pixel tie margin. This is straight-line distance. Use traversable path cost in obstructed levels.
3. **Review only an indirect request.** A separate [worker](../godot/addons/gamecue_ai/local_reader.gd) passes a bounded question to the [native decoder](../native/runtime.cpp). One forward pass scores letters. A logit difference of at least 1.5 can support the companion-near hypothesis, within 300 ms. The host rechecks the original token and visible geometry. Otherwise it asks the player to point. This margin is a sample setting, not a probability.
4. **Keep the scene responsive.** Fixed prompt tokens are reused only on an exact token match in the same decoder session. User suffixes are removed from the active sequence. Failed truncation, changed prompt or another generation clears the reusable prefix. The room can prefill once during idle startup. When busy it keeps the direct path and can ask for clarification. This optimization does not speed up embedding inference.

把真实坐标、对象是否存在、开锁与交付交给游戏。模型负责对间接意思提出有限建议。当前的“思考”只覆盖一个间接空间假设。更换生成器时需要检查聊天模板、单个字母是否为单 token、上下文长度以及本游戏的误报，再决定是否启用。参见[原始数据和冷启动](../benchmarks/TURNS.md)。

## Carry logs / 试送柴

![Mei waiting at the boundary](camp-en.png)

The demo button simulates two observations from a cold guest. The [optional policy](../godot/addons/gamecue_ai/approach.gd) checks their order, visibility, recency and cooldown. A 450 ms cue precedes motion. The [host](../godot/demo/delivery.gd) measures progress in pixels. It stops at 795, before the boundary at 855. The player may interrupt with a movement key, a controller axis, Escape or Stop. A separate confirmation is required before crossing and committing the delivery. The host checks the door generation and crates, then settles the claim once.

“试送柴”是手动开启的短场景，模拟两次观察事件。路径是已知直走廊，预留 60 像素。玩家可以在门前插话。游戏需要自行计算真实路径与安全余量，未知风险应禁用自动起步。另有独立的 3D 导航网格示例，适用于平地单胶囊角色。没有测试真实机器人控制。
