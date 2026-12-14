# 在自己游戏里接入一个动作

这是一段刻意简化的教学示例。玩家请向导记录一棵红杉。玩家确认后，游戏等角色走到跟前，才把这条观察写入日志。示例用一个布尔值代替日志，省去了移动、动画、存档和传感器。真实游戏中这些都交给宿主。

把示例换成自己的关卡时，只换三处。给动作登记常用说法，在每次请求时提供当前角色能看见且有权操作的物件，最后用游戏自己的规则检查并执行。新增一个实例、改名或换地图不需要重新训练。中英文短指令直接在本地解析，不需要联网、模型下载或 API 密钥。陌生说法、剧情前提和长对话需要游戏补充上下文或另行复核。

## 安装与第一次预览

- Godot 4.8 把插件里的 `addons/gamecue_ai` 放到项目根目录下的 `addons` 内，保留 `res://addons/gamecue_ai/` 这一级。给空场景的 Node 挂上下方脚本，运行后输出 `preview observe tree_27`。此时日志仍为空。
- Unity 2022.3 使用 Package Manager 从本地 tarball 安装 Unity 包。把 C# 示例保存为 `FieldNotes.cs`。其他 .NET 主机可以引用 GameCue AI 的 .NET Standard 2.1 SDK，代码相同。

## Godot

保存按钮按下时显示的 `offer.token`，松开时连同当前游戏时钟传给 `on_confirm`。仅在它返回真时启动导航。到达时将同一个令牌交给 `on_arrival`。把文本框回车和确认按钮分开。玩家手动接管、切场景或取消导航时，立即调用 `stream.invalidate()`。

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
	# Connect confirmation to a separate button, not to on_text.


func view() -> Dictionary:
	var items := []
	if not logged:
		items.append({"id": "tree_27", "generation": 1, "label": "Redwood",
			"names": ["redwood", "红杉"], "verbs": ["observe"], "tags": [],
			"distance": 2.0, "alignment": 0.99})
	return {"actor": "guide", "revision": revision, "items": items}


func on_text(line: String, tick: int) -> Dictionary:
	return stream.ask(line, view(), tick)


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
        stream.Settle(displayed, View(), tick, Allowed, action =>
        {
            if (Allowed(action) != "") return false;
            logged = true;
            revision++;
            return logged;
        });

    public void OnTakeover() => stream.Invalidate();
}
```

## 接入真实关卡

| 宿主负责的输入 | 怎么填，什么时候重查 |
| --- | --- |
| 动作 | 稳定 ID 对应 1–32 个字面别名。最多 128 个动作。声明的别名只用于匹配文本，脚本仍通过 ID 做分派。 |
| 角色与物件 | 每个角色一个输入流。在游戏线程上给同一世界的角色共用账本。视线、遮挡、阵营和权限过滤由宿主完成。物件的 verbs 只列此刻允许申请的动作。内部 ID 不作为别名。 |
| 参照系 | distance 从角色出发，player_distance 从玩家出发，horizontal 越大越靠右。C# 的后两项按 ID 写入 TurnContext 的两个字典。无明确主语的远近默认从角色算起。相差不超过 0.001 个场景单位或缺少关键坐标时需澄清。 |
| 承接上文 | 宿主刚问过“记录哪一棵”时才传 `offeredVerb` / `offered_verb` 为 `observe`。用户改口、切话题或选项到期后清空。 |
| 失效 | 相关状态或授权改变时增加 revision。同 ID 的物件销毁重建后增加 generation。默认 300 个模拟 tick 过期。所有角色共享单调时钟。 |
| 写入 | 在允许执行和实际落地两个时点分别重查。回调须同步完成，不可重入。只有宿主可以验证成功。已发生的真实效果需要游戏另做补偿，取消只会阻止后续步骤。 |

Godot 共享账本可先 `var ledger = preload("res://addons/gamecue_ai/interaction.gd").new()`，调用 `ledger.reset(1)`，再把同一个账本作为 `configure(verbs, [], 300, ledger)` 的第 4 个参数。读档时用更大的 epoch 重置该账本并清掉旧 UI。C# 对应 `world.Reset(2)`。不要跨独立世界复用回执。

观察数据应是和请求相关的**稳定快照**。每帧抖动的浮点坐标会让一张正确的回执也失效。需要移动的角色，可用游戏定义的稳定交互距离档并在守卫中另查精确位置与碰撞。物体排序可以变化。选项减少、目标换代或参照位置实质改变都应重新提议。路径失败时主动中止，不能把“已确认”当作“已完成”。

## 避免指错物体

左边的箱子只能检查，右边的箱子可以检查和涂色。玩家说“给左边的箱子涂色”时，先弄清“左边”参照哪些物体。

| 策略 | 怎么选 | 上例结果 |
| --- | --- | --- |
| 严格指代（本页示例） | 在角色已获准看见的候选里定位，命中后再查目标的动作表 | 左箱不能涂色，返回 `clarify`，不发确认凭据 |
| 可用动作优先（兼容默认值） | 先筛出支持涂色的箱子，再从中找最靠左的 | 只剩右箱，预览右箱。适合界面明确写了“可涂色的箱子”的场景 |

玩家指着实物说“那个”、场景里有相邻同名物体，推荐开启严格指代。Godot 使用 `configure(verbs, [], 300, ledger, true)`，C# 使用 `new LiveCommands(world, verbs, strictReference: true)`。两种策略的上限都是宿主提供的观测。如果游戏已经把左箱从输入中删掉，解析器无法得知它存在。权限检查仍需在确认和结算时重做。

## 规模与边界

一个请求最多包含 128 项。先用宿主的空间索引和权限过滤出相关集合。保留可能产生同名或距离冲突的候选。当截断会排除同样可能的目标时，先问清楚。优先处理取消，低优先级角色可分帧。稳定对象的字典及其三个数组都只读时，Godot 才能安全复用记录。

`preview` 只给出建议。`clarify` 适合给出可选目标。`none` 交回对话或其他游戏输入。`cancel` 要求游戏同时停止自己启动的异步导航或动画。`blocked` 和 `stale` 表示不能继续。新输入会使旧回执失效，哪怕这次只是在闲聊。

物件密度测试、自然说法识别率和玩家实际体验各自回答不同问题。先在目标硬件上测最大房间、同名目标、撤销、切图和读档，再使用未参与调试的玩家语句验证。用于具身智能时，可把模拟传感器给出的局部观测传进这个接口，先记录建议及结果做离线回放。真实机器人仍须由独立控制系统决定可执行性。
