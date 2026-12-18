# “离它近的那一把”指的是哪把伞？

[English](README.md) · [雨巷示例](../demo/README.zh-CN.md) · [行走与接管](../control/README.zh-CN.md)

红伞在灯笼旁，蓝伞在盆栽旁。同伴离蓝伞最近。玩家指着灯笼说“递给我离它近的那一把”。直接按同伴的距离排序会拿错。游戏把**本角色有权观察到的物品、采样时刻、位置和可能的指代对象**传给 `ReferencePort`，它只为同一帧中已获准的目标生成预览。

## 宿主需要给什么

- 一条角色独占的 `SpeechReader`，一份该角色的当前观察。多个角色共用同一场景账本。游戏负责过滤视野、权限、场景状态。传感器和最近一次手势可以给出候选参照物。无须把整张地图交给模型。
- 至多 128 个物体，至多 8 个候选参照物。物体 ID、实例代次和位置同时采样。位置均用同一局部坐标系。数组中每行是 ID、代次、x、y、z。二维项目可以将 z 设置为 0。容差用同一距离单位表示，默认 0.001。
- `observed_at` 和 `expires` 用同一单调时钟。有效时刻满足 `observed_at <= tick < expires`。同一份观察可重复读取，采样时刻不随读取刷新。状态、可见性或权限改变时递增 revision。读档时重置账本并重建端口。
- 在需要执行的那一帧，游戏还要检查路径、所有权、资源与剧情条件。检查回调允许时返回空字符串。写入回调只在核对真实结果后返回 true。宿主须将检查和写入放在同一游戏线程，对外部系统使用独立的事务保护。

## 接线

Godot 4.8 的观察回调返回下列结构。`frame` 是已有的 `{actor, revision, items}` 字典。这里的三件物品都在当前可见列表中。角色支持的动词包含 `give`，别名包含“递给我”和“递”。示例实现见 `Godot/samples/umbrella_world.gd`。

```gdscript
var observation := {
    "frame": frame, "observed_at": 100, "expires": 180,
    "references": ["lamp"], "tolerance": 0.01,
    "points": [["lamp", 1, 0, 0, 0], ["red", 1, 1, 0, 0], ["blue", 1, 4, 0, 0]]
}
var port := preload("res://addons/gamecue_reader/reference_port.gd").new(
    reader, func(): return observation, check, apply_and_verify)
var view := port.ask("递给我离它近的那一把", 101)
```

C# 使用 `LSM.GameAI.Cooperation`。观察回调返回 `ReferenceFrame`。可运行的完整示例见 `CSharp/Samples/UmbrellaCounter.cs`。

```csharp
var snapshot = new ReferenceFrame(frame, 100, 180, new[] {
    new ReferencePoint("lamp", 1, 0, 0),
    new ReferencePoint("red", 1, 1, 0),
    new ReferencePoint("blue", 1, 4, 0)
}, new[] { "lamp" }, 0.01);
var port = new ReferencePort(reader, () => snapshot, Check, ApplyAndVerify);
var view = port.Ask("离它近的那一把", 101, "give");
```

## 绑定界面时要保留原来的对象

| 返回 | 游戏的下一步 |
| --- | --- |
| `clarify / which_reference` | 显示当前的参照物选项。用户选择后调用 `Select(view, id, tick)`。 |
| `clarify / which_object` | 目标间距落在容差内。让用户在给出的物品中选一个。 |
| `clarify` 且无选项 | 重新观察、请玩家指明或缩小范围。不要给空选项补默认值。 |
| `preview` | 显示动作和目标。玩家确认后调用 `Confirm(view, tick)` 预约。执行时再用同一个 view 调用 `Settle(view, tick)`。 |
| `cancel`、`none`、`stale` | 不执行。接管、退出和编辑输入时直接调用 `Stop()`。 |

GDScript 对应 `select`、`confirm`、`settle`、`stop`。仅调用一次结算。选项必须由玩家明确点选。界面不可用“当前最新对象”替代旧按钮绑定的对象。没有任何脚本能够替游戏验证传入的物理真值。

多个可能的参照物都选中同一目标时，可以直接预览。结果不一致时先问指的是哪一个。已识别的比较语句不允许缺位置的候选在排序时消失。位置、有效期、代次、视野、权限、账本或输入变化都会使旧操作失效。若名称重合导致普通读句器无法重新核准同一 ID，接口会追问。它只支持受限的中英文最近距离表达式，更复杂的多跳空间推理仍须由宿主补充。

开发包内执行 `python -I -B -S run.py --check` 可在 .NET 上重跑参照、确认与撤销检查。另加 `--engine` 和 `--editor` 选项可以分别运行 Godot 和 Unity 托管测试。
