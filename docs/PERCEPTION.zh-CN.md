# 同伴现在能看见什么？

GameCue AI 0.8.0 · LSM · [English](PERCEPTION.md) · [运行测试](../tests/perception/README.md)

墙后传来一声响，小梅可以再听一听。走到能看清的位置，她才知道面前有个柜子。转过身后，她还记得刚才的方向，但这个方向不能用来打开柜子。

在游戏线程上为每个角色建一个 `Perception`。每次采样提供**同一时刻的两份输入**。第一份是角色实际感知到的线索。第二份由游戏独立核对，只保留角色此刻能看见、获准交互且未被阻挡的物体。移除已销毁、停用或被禁止的目标。两份记录里的实例代次、公开描述、能力和空间数据都要一致。把整张场景清单当作授权清单会破坏这层检查。

## 填写一件物品

下面的柜子只是上手用的简单例子。三次模拟采样不能说明复杂传感器数据或真实机身上的表现。

| 字段 | 允许的值 |
| --- | --- |
| `actor`、`id`、`tags` 和 `verbs` 的每一项 | 各用 1–64 个 ASCII 字符，范围为 `[A-Za-z0-9_.-]`。当前清单中 ID 不能重复。每件物品可有 0–32 个标签、1–32 个动作。 |
| `label`、`names` | 公开名称最多 128 个 UTF-16 码元。最多 16 个公开别名，每个最多 64 个码元。中文物名写在这里。“打开”登记为动作 `open` 的说法。 |
| `generation`、`distance`、`alignment` | 实例代次为正整数，距离为有限非负数，朝向为 −1 到 1 的有限数。Godot 需要三个数组，空的 `tags`、`names` 也要传 `[]`。 |

属性只翻译本轮公开物品的标签。[终端示例](COORDINATION.zh-CN.md)把 `hue.amber` 映射为一组同义词 `["amber", "琥珀色"]`。把“琥珀色”直接写进 `tags`，Godot 采样可能返回 `invalid_live`，C# 构造 `ObservedItem` 时会抛出异常。

## C# 和 Unity

```csharp
using LSM.GameAI;

static class Example
{
    public static void Main()
    {
        var senses = new Perception("mei", epoch: 1, memoryTicks: 4, capacity: 2);
        var cabinet = new ObservedItem("cabinet", 1, "柜子",
            new[] { "open" }, new[] { "furniture" }, new[] { "cupboard", "橱柜" }, distance: 3, alignment: 1);

        var heard = senses.Sample("mei", 1, 0, 10, 0,
            new[] { Percept.Sound("unknown", 40) }, System.Array.Empty<ObservedItem>());
        var seen = senses.Sample("mei", 1, 0, 11, 1,
            new[] { Percept.Sight(cabinet, 90, "front") }, new[] { cabinet });
        if (!seen.Valid || !senses.IsCurrent(seen, "mei", 1, 0, 11, 1))
        {
            System.Console.Error.WriteLine(seen.Valid ? "stale" : seen.Reason);
            return;
        }
        var lost = senses.Sample("mei", 1, 0, 12, 2,
            System.Array.Empty<Percept>(), System.Array.Empty<ObservedItem>());
        // 依次得到 listen、preview、reobserve。只有 seen.Items 里有柜子。
        // 转身一个模拟步后，lost.Confidence 降至 68。
        System.Console.WriteLine(heard.Next + " " + seen.Next + " " + lost.Next + " " + lost.Confidence);
    }
}
```

在 Unity 把 **GameCue AI / Perception Sensor** 挂在视点上，局部 +Z 朝前。遮挡层只包含障碍，排除角色自身和交互点。物理状态同步后调用 `sensor.Scan(senses, actor, epoch, revision, tick, sequence, permitted, targets, soundPositions, proximityPositions)`。获准物体的公开描述与当前 `Transform` 一一对应。替换或复用物体时递增实例代次。目标自身的渲染器被禁用就会被排除，子节点渲染器、隐身规则和游戏权限由宿主检查。声源与近距感应只在实际出现信号时提交位置。

接入现有小屋时，在 `Prepare()` 前设置 `companion.CanPerceive = sensor.CanSee`，并叠加游戏权限检查。如需使用完整感知状态，用 `frame.Items` 构建 `TurnContext`，玩家距离、横坐标和候选选项也只保留这批物体。纯 C# 游戏可以用 `PerceptionCone`，传入以角色为原点的前向、右向、可选上向偏移，以及游戏检测到的遮挡结果。

## Godot 4

```gdscript
extends RefCounted
const P := preload("res://addons/gamecue_ai/perception.gd")
var senses := P.new("mei", 1, 4, 2)

func observe_cupboard() -> Dictionary:
    var cabinet := {"id": "cabinet", "generation": 1, "label": "柜子", "verbs": ["open"],
        "tags": ["furniture"], "names": ["cupboard", "橱柜"], "distance": 3, "alignment": 1}
    var heard := senses.sample("mei", 1, 0, 10, 0, [P.sound("unknown", 40)], [])
    var seen := senses.sample("mei", 1, 0, 11, 1, [P.sight(cabinet, 90, "front")], [cabinet])
    if not seen.valid or not senses.is_current(seen, "mei", 1, 0, 11, 1):
        push_warning("stale" if seen.valid else seen.reason)
        return {}
    var lost := senses.sample("mei", 1, 0, 12, 2, [], [])
    return {"heard": heard.next, "seen": seen.next, "now": lost.next}
```

实机场景里，把 `perception_sensor_2d.gd` 挂在视点的 Node2D 上，局部 +X 指向视野前方。在物理步里调用 `sensor.scan(senses, actor, epoch, revision, tick, sequence, permitted_points, sound_positions, proximity_positions)`。传入获准的 `smart_object.gd` 交互点和两组 Vector2 信号世界坐标。把 `occluders` 设为障碍所在的层，设为零会关闭传感器自己的射线检测。自定义场景可分别调用 `see(item, position, allowed)`、`hear(position)` 和 `nearby(position)`。

`smart_object.gd` **每次**进入场景树都会在 `_enter_tree()` 里分配新的 `generation`，对象池里的节点重新入树也一样。入树前填写的值会被覆盖。等节点入树后再读取、更新缓存，确认和结算都核对当前代次。如果节点一直留在树内却换成了另一件物品，宿主需要给它新的身份。

调用 `interaction.gd` 的 `observe` 时，可见清单只取 `frame.items`。构建 Grounded 上下文时，目标与可用动作也从这些物体中筛选。不要传入隐藏物体的别名、距离或节点。保存提议时的场景修订号。

### Godot 固定视点下复用物件资料

当视点和物件都固定时，可用 `P.Catalog` 一次校验并复制公开字段。下面的例子假定架子不会移动。每次采样都要重新检测视野，得到 `clear_view`。另行核对物件是否仍是同一代、是否在交互范围内、有无权限和遮挡，得到 `live_permission`。

```gdscript
extends RefCounted
const P := preload("res://addons/gamecue_ai/perception.gd")
var senses := P.new("mei", 1)
var room := P.Catalog.new(32)
var shelf := room.prepare({"id": "shelf", "generation": 1, "label": "架子",
    "verbs": ["inspect"], "tags": ["furniture"], "names": [], "distance": 3, "alignment": 1})

func scan(tick: int, seq: int, revision: int, clear_view: bool, live_permission: bool) -> Dictionary:
    var live := []
    var evidence := []
    if not shelf.is_empty():
        if live_permission:
            live.append(shelf)
        if clear_view:
            evidence.append(P.sight(shelf, 90, "front", room))
    return senses.sample("mei", 1, revision, tick, seq, evidence, live, room)
```

- 只有同一份登记表返回的原快照能复用。普通字典、副本、其他登记表的快照、已被替换的旧记录都照常校验。`prepare` 会复制并冻结公开数组。输入无效或新 ID 超出容量时返回空字典，此时停用旧快照。默认容量为 1,024。
- 实例代次、距离、朝向等**任何公开字段**变化后，都要重新登记。角色或物体经常移动时，直接用普通字典。不同视角的距离、朝向不能共用。已有传感器调用保持不变。
- 用 `room.forget(shelf)` 释放这一条登记，卸载房间时用 `room.clear()`。清理登记表不会撤销交互权限。撤权时立即从当前清单移除物件、递增修订号，确认前再核对。若目视和清单都传同一份过期快照，系统无法判断它已失效。

建议只在加载当前房间时准备需要的物件。[Godot 对照测量](../benchmarks/senses08/catalog/README.zh-CN.md)中，一次登记全部 65,536 个静态物件用时 782 毫秒。

## 如何处理采样结果

已有感知采样时，推荐直接用 [ReviewCoordinator](COORDINATION.zh-CN.md)，复核关闭时也适用。`ask` 接收**原始帧**，`confirm` 和 `settle` 各传重新采样得到的原始帧。复制的字典或 `for_signal` 的结果无法通过身份校验。若使用 [LiveCommands](COMMANDS.zh-CN.md)，先用宿主当前的批次信息核对 `valid` 和 `is_current`，只取 `{actor, revision, items}` 三个字段，另传 `frame.tick`。C# 对应 `new TurnContext(frame.Actor, frame.Revision, frame.Items)` 和 `frame.Tick`。

采样失败就禁用确认并显示原因。`invalid_live` 先查重复 ID、字段类型和标签拼写，`stale` 先查时钟回退、序号重复。旧批次被拒时，上一次的快照可能仍通过校验，不能退回去用。玩家撤回时即便采样失败，也要立即调用 `invalidate()` / `Invalidate()`，同时停止游戏自己的移动，不等复核服务返回。

| Next | 界面建议 | 候选物体 |
| --- | --- | --- |
| `preview` | 请求和动词匹配时，显示确认预览 | 1 个 |
| `ask` | 让玩家澄清目标，或等待矛盾的证据消解 | 多个，证据冲突时为零 |
| `listen` | 再听一次 | 无 |
| `reobserve` | 向建议的方向再看一次 | 无 |
| `abstain` | 等待线索或修正无效输入 | 无 |

玩家在问声源或震动来源时，调用 `frame.ForSignal()` 或 `P.for_signal(frame)`。即便眼前有其他物体，结果里也只有匿名建议。常规采样优先使用当前清晰的视野。匿名信号只保留类型、粗略方向和强度。强度为 1–100 的游戏参数，低于 70 的目视只留下轮廓，低于 35 则丢弃方向。最强的匿名线索优先，同强度时取先到的一条。与峰值相差不超过 12 分的线索若指向不同的已知方向，角色会要求澄清。同一条噪声重复出现不会提高强度。

两个引擎的视野角都是以度为单位的完整夹角。目视强度为 100 减去“40 × 距离 ÷ 视距”的向下取整值。听觉和近距感应在各自范围边缘线性降至零，隔墙时强度减半并丢弃方向。范围设为零可关闭对应通道。只有与当前授权清单吻合的清晰目视才会留下记忆。记忆强度线性衰减，结果向上取整，到期即清空。再次看见会刷新这一条，容量不足时淘汰最早的一条。

## 生命周期和上限

- 在观测发生时记录批次信息。迟到的事件不能改用当前时间重新提交。存档代次须为正数，修订号、模拟步、序号从非负数开始。每批的序号都要递增，同一模拟步也一样。旧批次和其他角色或存档的批次无效。当前角色的新批次即使格式错误也会占用序号，并撤销上一帧的有效性。
- 切换房间或权限范围时递增修订号以清空记忆。读档时用更大的存档代次调用 `Reset` / `reset`，同时重置交互记录并取消旧提议。默认记住 8 条、保留 12 个模拟步，可设为 0–32 条和 1–3,600 步。每批上限为 128 个不同的获准物体、128 次清晰目视和 32 条匿名信号。模糊目视计入匿名信号。
- 无效帧直接拒绝。`IsCurrent` / `is_current` 核对原始快照和批次。确认与结算前均须重新采样，并核对角色、存档代次、修订号、目标 ID、实例代次和动词权限。保留撤销机制和玩家明确确认。采样本身没有执行权限。
