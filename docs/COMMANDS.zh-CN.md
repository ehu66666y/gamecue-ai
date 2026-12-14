# 在自己游戏里接入一个动作

GameCue AI 0.8.0 · LSM · [English](COMMANDS.md)

这是一个**上手学习用的简单示例**。玩家请向导记录一棵红杉。玩家确认后，游戏等角色走到跟前才写入日志。示例用一个布尔值代替日志，演示中英文短指令的本地处理。它不能说明复杂数据或真实机身上的表现。

换成自己的关卡时，给动作登记常用说法，每次请求都提供当前角色能看见且有权交互的物件，再按游戏规则检查并执行。新增实例、改名或换地图不需要重新训练。移动、动画、存档和感知由游戏负责。

## 安装与第一次预览

- Godot 4.8 把插件里的 `addons/gamecue_ai` 放到项目根目录下的 `addons` 内，保留 `res://addons/gamecue_ai/` 这一级。给空场景的 Node 挂上下方脚本，运行后输出 `preview observe tree_27`。此时日志仍为空。
- Unity 2022.3 使用 Package Manager 从本地 tarball 安装 Unity 包。把 C# 示例保存为 `FieldNotes.cs`。其他 .NET 主机可以引用 GameCue AI 的 .NET Standard 2.1 SDK，代码相同。

## Godot

只在 `offer.can_confirm` 为真时显示确认按钮。保存按钮按下时显示的 `offer.token`，松开时连同当前游戏时钟传给 `on_confirm`。仅在它返回真时启动导航。到达时将同一个令牌交给 `on_arrival`。把“停止”单独绑定到 `on_stop`。

```gdscript
extends Node

const Commands := preload("res://addons/gamecue_ai/live_commands.gd")
var stream := Commands.new()
var logged := false
var revision := 1


func _ready() -> void:
	if not stream.configure({"observe": ["observe", "log", "记录"]}, [], 300, null, true):
		push_error("Invalid vocabulary")
		return
	var offer := on_text("记录红杉", 0)
	print(offer.route, " ", offer.verb, " ", offer.target)
	# 确认按钮单独接线。提交文本只生成预览。


func view() -> Dictionary:
	var items := []
	if not logged:
		items.append({"id": "tree_27", "generation": 1, "label": "Redwood",
			"names": ["redwood", "红杉"], "verbs": ["observe"], "tags": [],
			"distance": 2.0, "alignment": 0.99})
	return {"actor": "guide", "revision": revision, "items": items}


func on_text(line: String, tick: int) -> Dictionary:
	return stream.ask(line, view(), tick)


func on_stop() -> void:
	stream.invalidate()


func allowed(command: Dictionary) -> String:
	if logged or command.target != "tree_27" or command.generation != 1 or command.verb != "observe":
		return "unavailable"
	return ""


func on_confirm(displayed_token: String, tick: int) -> bool:
	return stream.confirm(displayed_token, view(), tick, allowed)


func on_arrival(displayed_token: String, tick: int) -> bool:
	return stream.settle(displayed_token, view(), tick, allowed, record_observation)


func record_observation(command: Dictionary) -> bool:
	if allowed(command) != "":
		return false
	logged = true
	revision += 1
	return logged
```

## Unity 与 .NET

游戏为这个世界创建一次 `var world = new InteractionSession(1);`，再创建 `var guide = new FieldNotes(world);`。提交 `var shown = guide.OnText("记录红杉", 0);`。只有 `shown.CanConfirm` 为真时才显示按钮。按下时保留这张回执，玩家松开按钮时调用 `guide.OnConfirm(shown, 1)`。角色到达时再调用 `guide.OnArrival(shown, 2)`。切场景或玩家改为手动操控时调用 `guide.OnTakeover()`。示例里的 0、1、2 是模拟时钟的三个时刻。

```csharp
using System;
using System.Collections.Generic;
using LSM.GameAI;

public sealed class FieldNotes
{
    readonly LiveCommands stream;
    bool logged;
    long revision = 1;

    public FieldNotes(InteractionSession world)
    {
        stream = new LiveCommands(world, new Dictionary<string, string[]>
        {
            ["observe"] = new[] { "observe", "log", "记录" }
        }, strictReference: true);
    }

    TurnContext View()
    {
        var items = logged ? Array.Empty<ObservedItem>() : new[]
        {
            new ObservedItem("tree_27", 1, "Redwood", new[] { "observe" },
                Array.Empty<string>(), new[] { "redwood", "红杉" }, 2f, .99f)
        };
        return new TurnContext("guide", revision, items);
    }

    public ScopedTurn OnText(string line, long tick) => stream.Ask(line, View(), tick);

    string Allowed(Interaction action) =>
        !logged && action.Target.Id == "tree_27" && action.Target.Generation == 1 &&
        action.Verb == "observe" ? "" : "unavailable";

    public bool OnConfirm(ScopedTurn displayed, long tick) =>
        stream.Confirm(displayed, View(), tick, Allowed);

    public bool OnArrival(ScopedTurn displayed, long tick) =>
        stream.Settle(displayed, View(), tick, Allowed, RecordObservation);

    bool RecordObservation(Interaction action)
    {
        if (Allowed(action) != "") return false;
        logged = true;
        revision++;
        return logged;
    }

    public void OnTakeover() => stream.Invalidate();
}
```

## 接入真实关卡

| 宿主负责的输入 | 怎么填，什么时候重查 |
| --- | --- |
| 动作 | 稳定 ID 对应 1–32 个字面别名。最多 128 个动作。声明的别名只用于匹配文本，脚本仍通过 ID 做分派。 |
| 词表 | ID、标签和动作键各用 1–64 个 ASCII 字符，范围为 `[A-Za-z0-9_.-]`。“红杉”等公开物名放在 `label` 或 `names`，把“记录”登记为 `observe` 的说法。解析器不会自动把标签和 ID 当成别名。 |
| 角色与物件 | 每个角色一个输入流。在游戏线程上给同一世界的角色共用账本。视线、遮挡、阵营和权限过滤由宿主完成。物件的 `verbs` 只列此刻允许申请的动作。 |
| 参照系 | distance 从角色出发，player_distance 从玩家出发，horizontal 越大越靠右。C# 的后两项按 ID 写入 TurnContext 的两个字典。无明确主语的远近默认从角色算起。相差不超过 0.001 个场景单位或缺少关键坐标时需澄清。 |
| 承接上文 | 宿主刚问过“记录哪一棵”时才传 `offeredVerb` / `offered_verb` 为 `observe`。用户改口、切话题或选项到期后清空。 |
| 失效 | 相关状态或授权改变时增加 revision。同 ID 的物件销毁重建后增加 generation。默认 300 个模拟 tick 过期。所有角色共享单调时钟。 |
| 写入 | 在允许执行和实际落地两个时点分别重查。回调须同步完成，不可重入。只有宿主可以验证成功。已发生的真实效果需要游戏另做补偿，取消只会阻止后续步骤。 |

Godot 共享账本可先 `var ledger = preload("res://addons/gamecue_ai/interaction.gd").new()`，调用 `ledger.reset(1)`，再把同一个账本传给 `configure(verbs, [], 300, ledger, true)`。读档时用更大的 epoch 重置该账本并清掉旧 UI。C# 对应 `world.Reset(2)`。不要跨独立世界复用回执。

## 接入传感器

已有 [Perception](PERCEPTION.zh-CN.md) 时推荐用 [ReviewCoordinator](COORDINATION.zh-CN.md)，保留默认的关闭复核设置也可以。`turns.ask(line, frame)` 接收原始帧，确认和结算各传重新采样的原始帧。协调器会自行读取时钟。

上面的 `LiveCommands` 示例手动构造视图。要给它接上传感器，**每次请求、确认、结算前都重新采样**。先检查 `frame.valid`，再用宿主当前的批次信息调用 `eyes.is_current(frame, actor, epoch, revision, tick, sequence)`。C# 对应 `frame.Valid` 和 `eyes.IsCurrent(frame, actor, epoch, revision, tick, sequence)`。通过后每次重新构造 `room`。

| 步骤 | Godot | C# |
| --- | --- | --- |
| 构造视图 | `{"actor": frame.actor, "revision": frame.revision, "items": frame.items}` | `new TurnContext(frame.Actor, frame.Revision, frame.Items)` |
| 请求 | `stream.ask(line, room, frame.tick)` | `stream.Ask(line, room, frame.Tick)` |
| 确认 | `stream.confirm(token, room, frame.tick, allowed)` | `stream.Confirm(shown, room, frame.Tick, Allowed)` |
| 结算 | `stream.settle(token, room, frame.tick, allowed, record_observation)` | `stream.Settle(shown, room, frame.Tick, Allowed, RecordObservation)` |

Godot 这条路径的视图只能有三个字段。把整帧传给 `ask` 可能得到 `stale / invalid_context`。时钟落后于共享账本可能得到 `invalid_tick`。传模拟时钟，别用采样序号顶替。使用 `smart_object.gd` 时，等节点入树后再读 `generation`，复用节点时也要重读。

**停止单独处理。** 玩家撤回、手动接管或失去权限时，立即调用 `stream.invalidate()` / `stream.Invalidate()`，隐藏确认按钮并停止游戏自己的移动。不要等下一帧或服务响应。采样失败也要撤销旧回执，显示采样原因。`invalid_live` 先查 ID 重复和字段格式，`stale` 先查序号重复和时钟回退。

观察数据应是和请求相关的**稳定快照**。每帧抖动的浮点坐标会让一张正确的回执也失效。需要移动的角色，可用游戏定义的稳定交互距离档并在守卫中另查精确位置与碰撞。物体排序可以变化。选项减少、目标换代或参照位置实质改变都应重新提议。路径失败时主动中止，不能把“已确认”当作“已完成”。

## “左边”是哪个箱子？

左边的箱子只能检查，右边的箱子可以检查和涂色。玩家说“给左边的箱子涂色”时，先弄清“左边”参照哪些物体。

| 策略 | 怎么选 | 上例结果 |
| --- | --- | --- |
| 严格指代（本页示例） | 在角色已获准看见的候选里定位，命中后再查目标的动作表 | 左箱不能涂色，返回 `clarify`，不发确认凭据 |
| 可用动作优先（兼容默认值） | 先筛出支持涂色的箱子，再从中找最靠左的 | 只剩右箱，预览右箱。适合界面明确写了“可涂色的箱子”的场景 |

涉及指向、同名物体时推荐严格指代。Godot 将最后一个参数 `strict_reference` 设为 `true`，C# 用 `new LiveCommands(world, verbs, strictReference: true)`。协调器已经启用这项设置。宿主没提供的箱子，两种策略都看不到。如果玩家比较的范围超出了当前公开视野，就请玩家指明是哪一个。

### 目标消失后，原话可能有歧义

- **核对限定词。** 原先共用一个物名，现在只剩一件匹配时，严格模式会在当前公开名称或别名里查找包含已识别限定词的连续短语。只剩紫色音铃时，请求“金色音铃”可能返回 `clarify / unresolved_modifier`。兼容默认模式在名称只有这个物名，或只通过别名匹配到物名时，会跳过这项核对。多件物品同名仍可能需要追问。
- **只登记宿主认可的同义说法。** [星铃复测](../benchmarks/chimes08/README.zh-CN.md)中，“violet chime by Cygnus”和公开名称“Violet chime in Cygnus”不一致，原本答对的四条请求改成了追问。只有游戏能保证两种说法等价，才把完整短语写入当前可见物品的 `names`。不要从隐藏清单补词，也不要把限定词不匹配的结果交给服务猜。
- **改口后不沿用旧选择。** 只看得见“鸢尾”时，“扫描鸢尾，不对，改成杨柳”可能返回 `clarify / unresolved_reference`。改口提到隐藏物件，宿主又无法核实最终目标时，撤销原回执，清空上次提问提供的动作，再请玩家说清楚。

**仍有误预览。** [移除目标实验](../benchmarks/absence08/README.md)的第 125 条是“桌布？我瞧错了，要叠的是蓝床单。”蓝床单消失后，两端即使开启严格指代，仍预览了桌布。[记录](../benchmarks/results/2026-12-14-absence08/summary.json)显示，每端移除 112 次指定目标，均出现这一次替代。即使物件齐全，109 次预览中也有 2 次本不该给出。实验只观察预览，未确认执行。

## 规模与边界

一个请求最多包含 128 项。先用宿主的空间索引和权限过滤出相关集合。保留可能产生同名或距离冲突的候选。当截断会排除同样可能的目标时，先问清楚。优先处理取消，低优先级角色可分帧。稳定对象的字典及其三个数组都只读时，Godot 才能安全复用记录。

`preview` 只给出建议。`clarify` 适合给出可选目标。`none` 交回对话或其他游戏输入。`cancel` 要求游戏同时停止自己启动的异步导航或动画。`blocked` 和 `stale` 表示不能继续。新输入会使旧回执失效，哪怕这次只是在闲聊。

物件密度测试、自然说法识别率和玩家实际体验各自回答不同问题。先在目标硬件上测最大房间、同名目标、撤销、切图和读档，再使用未参与调试的玩家语句验证。用于具身智能时，可把模拟传感器给出的局部观测传进这个接口，先记录建议及结果做离线回放。真实机器人仍须由独立控制系统决定可执行性。
