# Rain House / 雨夜小屋接入指南

**GameCue AI 0.5 · LSM** · [Measurements / 实测](../benchmarks/CABIN.md) · [World adapter / 关卡代码](../godot/demo/cabin_world.gd) · [Replay / 回放](../examples/cabin/replay.json)

![Rain House in Godot / 雨夜小屋](rain-house-zh.png)

## Try the room / 先玩半分钟

| Try / 操作 | Observe / 预期 |
| --- | --- |
| Select **Bring an umbrella**, choose red, lock **Red case**, then confirm. 点“递给我一把伞”，选红伞，锁柜后确认。 | Mei explains the lock. The blue umbrella stays put. 小梅保留原目标，交付数为零。 |
| Unlock it and issue a fresh request. Click an object and say “Bring that umbrella”. 开柜后先指向一把伞，再说“把那个能挡雨的递给我”。 | The item arrives only after the return trip. 半路按“停下”或 Esc 会取消。 |
| Try the stove with wet and dry wood. 先用湿柴，再切换干柴。 | A blocked attempt consumes nothing. A new successful attempt changes the stove. 必须重新发起。 |
| Send Mei to the door, then block the aisle before she passes the crate. 确认去门口，马上点击过道。 | A collision gives a failed receipt. Remove the crate to retry. 不会把中途停步当成到达。 |
| Swap layout. 换一个布局。 | New IDs, swapped positions and an empty inventory. No fit required. 点击“去渡口”可返回旧场景。 |

Run the plain Godot demo without a model. The **Windows Full** build adds local embedding search for unrecognized descriptions. Try “Hand me some rainwear” or “给我拿件雨具”. The host shows possible matches and requires an explicit choice, even for one result. No account, model download or Python is needed on the player's machine.

普通 Godot 工程无需模型就能体验。Windows 参考包会额外加载本地 BGE。能直接匹配的动作只用规则。只有识别出动作却没识别出对象描述时才尝试模型检索。小屋使用的相似度阈值 0.60 只在此场景有效。未知说法可能被拒绝，肯定、否定、问句和转述也可能混淆。保持玩家确认。

## Godot · A new object / 给自己的物品挂组件

1. Enable the addon. In a fresh game copy `data/cabin.json` into `res://data/` or start with the `gamecue_examples` copy from the standalone addon. Keep the dynamic recipe separate from trained ferry menus.
2. Attach [smart_object.gd](../godot/addons/gamecue_ai/smart_object.gd) to a Node2D interaction point. Give each live instance a unique ID. Set its public description, search label, synonyms, tags and verbs. For example, use `lantern.17`, `brass lantern`, `["brass lantern"]`, `["lamp"]` and `["bring"]`. Add the node to a group such as `interactables`.
3. Assign the wall collision mask. Its default is zero. On a physics tick, check gameplay permissions and field of view before sampling. Use speaker direction only for referring to a target. The NPC's own perception determines what can be observed. A low-quality sound can carry direction and level without a source ID.
4. Share one [interaction ledger](../godot/addons/gamecue_ai/interaction.gd) across actors in a world. Take snapshots on input. Advance the ledger every simulation tick, even while waiting for the player. Check `expired` on the returned receipts and stop the corresponding motor.

下面是一段可挂到 Node2D 的规则接入示例。把交互点加入 `interactables` 组。场景以该节点为观察者，示例只看前方并要求物品属于公开分组。游戏可进一步限定视锥、剧情条件和访问范围。

```gdscript
extends Node2D
const Ledger := preload("res://addons/gamecue_ai/interaction.gd")
const Resolver := preload("res://addons/gamecue_ai/affordances.gd")
var ledger := Ledger.new()
var tick := 0
var recipe: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/cabin.json"))

func _ready() -> void:
    ledger.reset(1)

func _physics_process(_delta: float) -> void:
    tick += 1
    for receipt in ledger.advance(tick):
        print(receipt)

# Call from a physics tick when a new player request arrives.
func suggest(text: String, direction: Vector2) -> Dictionary:
    var items := []
    for point in get_tree().get_nodes_in_group("interactables"):
        var offset: Vector2 = point.global_position - global_position
        var allowed := global_transform.x.dot(offset) > 0.0
        var item: Dictionary = point.sample(global_position, direction, 600.0, allowed)
        if not item.is_empty():
            items.append(item)
    var frame := ledger.observe("companion", tick, items)
    if frame.is_empty():
        return {}
    var match_plan := Resolver.resolve(frame, text, recipe)
    if match_plan.state != "match":
        ledger.cancel(frame.actor, frame.token, tick)
        return match_plan
    return ledger.propose(frame.actor, frame.token, tick, match_plan.verb, match_plan.ids)
```

The minimal function above ends an unresolved attempt. For optional asynchronous search keep the observation open, call `await Resolver.shortlist(frame, text, match_plan, GameCueAI)` on a search result, then pass those IDs to `ledger.propose(actor, token, tick, verb, ids, true)`. Reject empty, expired or cancelled replies. The [room adapter](../godot/demo/cabin_world.gd) handles a superseding request and discards late results. Only send visible descriptions to a local provider. The scene uses 900 simulation ticks for the entire interaction, including confirmation and travel. Choose a suitable TTL in your game.

### Host responsibilities / 宿主必须控制的部分

| Transition | Host action / 宿主动作 |
| --- | --- |
| `observed → clarify` | Render only the returned options. Use `choose(actor, token, tick, id)` on an explicit pick. 只用候选内的 ID。 |
| `preview → running` | A fresh input calls `confirm(actor, token, tick, guard)`. Start a motor only on a new running result. 预览时不能产生游戏效果。 |
| `blocked` | No dispatch. Report the public reason without promoting a substitute. 柜门落锁也不换目标。 |
| `running → failed` | Call `fail(actor, token, tick, reason)` on a known failure. Unknown obstacles get a generic reason. |
| `running → succeeded` | At arrival call `settle(actor, token, tick, guard, apply_and_verify)`. Verify a real world change. 到达目标后核实物品交付、位置或状态。 |
| `cancelled` | Cancel and stop movement on player override, expiry or scene exit. 加载存档时使用更大的 epoch，丢弃旧提议和未完成尝试。 |

The guard runs twice. Check the actor, instance generation, current verb, ownership, distance and live state. Return an empty string for permission, a public reason ID for denial or null for unknown. The knowledge available to the actor may be narrower than the host's internal reason. Do not await, throw or call the ledger again inside callbacks. The game applies and verifies the effect synchronously. Store the token with durable effects in the same save operation if cross-crash deduplication matters.

每个角色同一时刻只有一个未结请求。锁定对象后其他角色不能同时领取。Godot 只保留最近 128 张终态回执便于重读，重复结算不会再次调用效果函数。回执属于宿主，不能由模型填报。宿主自行持久化背包和场景状态。示例演示内存存读档，未提供磁盘事务、任意地图寻路或真实设备控制。

## Unity and C# / Unity 和 C# 接入

Use [SceneAffordance](../packages/com.lsm.gameai/Samples~/Harbor/SceneAffordance.cs) on interaction points in Unity 3D. Call `Observe(eyes, radius, permitted)` only for candidates in the actor's field of view. The component applies range and line-of-sight tests. The host supplies a wall layer mask and access rules. The [SDK](../packages/com.lsm.gameai/Runtime/InteractionSession.cs) is independent of Unity. Load the recipe using a JSON reader that supports dictionaries and public fields, or construct [Affordances](../packages/com.lsm.gameai/Runtime/Affordances.cs) in code.

```csharp
var world = new InteractionSession(1);
var lamp = new ObservedItem("lamp.17", 3, "Brass lantern",
    new[] { "bring" }, new[] { "lamp" });
var attempt = world.Observe("mei", 12, new[] { lamp });
world.Propose(attempt, "bring", new[] { lamp.Id });
long currentGeneration = 3;
string Guard(Interaction a) => a.Target.Generation == currentGeneration ? "" : "changed";
world.Advance(13);
currentGeneration = 4; // The original instance left before confirmation.
bool dispatched = world.Confirm(attempt, Guard); // false, reason "changed"
```

`Advance(tick)` 必须在每个模拟步的操作前调用。可用 `Affordances.Resolve` 或自有模型选择允许目标。Unity 接入时在 Guard 中调用组件的 `Matches` 并复核游戏状态。用 `Confirm` 的返回值决定能否开始，在 `Settle` 的同步回调中检查实际效果。不要将同一份交互请求跨线程读写。Unity 示例经过编译，尚未完成编辑器内实玩验证。

## Replays and drafts / 无头回放与语言草稿

```powershell
$trace = (Resolve-Path examples/cabin/replay.json).Path
& $engine --headless --path godot --script res://tests/simulate.gd -- $trace
python benchmarks/cabin.py --check
python tools/gamecue_fit/drafts.py --recipe examples/cabin/drafts.json --out .artifacts/verbs.draft.json
```

The [trace](../examples/cabin/replay.json) contains pairs of operation and value. The runner accepts explicit inputs, pointing, confirmation, cancellation, lock and wetness changes, obstruction, occlusion, respawn, fixed steps, save and load. Each result includes an observation, state and host-only diagnostic snapshot. Keep diagnostic fields out of model input. The room is a 2D corridor with collision feedback. A trace does not predict general navigation performance.

[草稿工具](../tools/gamecue_fit/drafts.py)使用动作表和本地化句式生成 72 条请求、否定和问题。所有草稿默认未批准。先按句式家族和场景划分训练与验证，再逐条修改和确认 `expected` 与 `approved`。下方命令只导出明确批准的行，遇到与保留输入重复的句子会拒绝导出。测试集必须独立，物理结果不能自动标注语言意图。

```powershell
python tools/gamecue_fit/drafts.py --reviewed .artifacts/verbs.draft.json --exclude benchmarks/cabin-inputs.json --exclude benchmarks/cabin-generalization.json --exclude benchmarks/cabin-followup.json --out .artifacts/approved.json
```

Exported rows follow the fitter's case format. Supply your own compatible verb IDs, training and validation coverage and independent test split before fitting. They do not change the bundled models. The room itself requires zero labeled examples.
