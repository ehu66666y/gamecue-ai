# 说到重音时，食指怎么抬

[English](README.md) · [训练脚本](authoring/train.py) · [数据来源](NOTICE)

游戏决定在某个重音上使用 `index_raise`。把当时的语气、语速等五个数值交给 `GesturePlayer`，每帧取回一个姿势权重。内置模型负责抬多高、抬多快、停多久、怎样落下。谁能做、何时做、做几次以及怎样绑定骨骼，都由游戏决定。

在游戏主线程上，每名角色的每个姿势通道使用独立实例。食指、眉毛或肩膀可以各用一份训练结果。让动画师设定每个通道的可动范围，同一通道只交给一个写入者。每帧覆盖上次的权重，避免连续相加造成姿势漂移。导航、物品使用、碰撞和命中判定保持独立。

## 连接角色姿势

开发包内，`GesturePlayer.cs` 与 `GestureWeights.cs` 位于 `CSharp/Runtime`，`gesture_player.gd` 与 `gesture_weights.gd` 位于 `Godot/addons/gamecue_reader`。源码树中两组文件都在 `gesture/runtime`。单独使用手势播放器时，无需引入其他 GameCue 组件。

### Godot 4.8

启用 AnimationTree，在混合树里将基础动画和相对中性姿势制作的食指动作接入 Add2 节点，命名为 `IndexRaise`，再接通输出。权重 0 对应中性姿势，1 对应美术制作的完整动作。

```gdscript
extends Node

const Gesture := preload("res://addons/gamecue_reader/gesture_player.gd")
const CHANNEL := "parameters/IndexRaise/add_amount"
@onready var tree: AnimationTree = $AnimationTree
var revision := 7
var finger := Gesture.new(revision, null, 17)

func approved_beat(sequence: int) -> bool:
    return finger.try_start(revision, sequence, Time.get_ticks_msec(),
        0.8, 0.6, 0.1, 0.7, 0.8)

func _process(_delta: float) -> void:
    tree.set(CHANNEL, finger.sample(revision, Time.get_ticks_msec()))

func cancel_pose() -> void:
    finger.stop()
    tree.set(CHANNEL, 0.0)
```

### Unity 2022.3 或 C# 8

下例使用专用的 Blend Shape，权重范围为 0 到 100。两个方法共用同一游戏时钟。每帧在基础动画更新后调用 `Draw`，动作结束时也要把零写回去。

```csharp
using LSM.GameAI;
using UnityEngine;

public sealed class IndexRaise
{
    private readonly GesturePlayer finger = new GesturePlayer(7, seed: 17);

    public bool ApprovedBeat(int sequence, long nowMs) =>
        finger.TryStart(7, sequence, nowMs, .8f, .6f, .1f, .7f, .8f);

    public void Draw(SkinnedMeshRenderer mesh, int channel, long nowMs) =>
        mesh.SetBlendShapeWeight(channel, 100f * finger.Sample(7, nowMs));

    public void CancelPose(SkinnedMeshRenderer mesh, int channel)
    {
        finger.Stop();
        mesh.SetBlendShapeWeight(channel, 0f);
    }
}
```

### 调用约定

- 宿主确认当前说话者、时机和权限后才能触发。迟到的建议直接丢弃。逐帧播放独立运行，无需等待后台对话请求。开始成功只表示通道已接收指令，宿主实际显示动作后才能将其记作已表演。
- 版本号使用非负的 32 位有符号整数，序号使用严格递增的正 32 位有符号整数。时间用整数毫秒，重置前后也不能倒退。需要随游戏暂停时，改用模拟时钟。启动失败会保留原动作和原序号。新动作接替旧动作时，从当前权重开始。
- 五项输入依次为重音、语速、疲劳程度、说话者对听者的熟悉程度、当前说话的精力，均为 0 到 1。语速数值越大表示越快。最后一个可选参数 `repeats` 是本次动作总次数，可取 1 到 3，默认一次。
- `Sample` / `sample` 返回 0 到 1。倒退采样返回零，同时保持原时钟。采样版本不符时立即清空播放。接收动作后 `Active` / `is_active()` 为真，采样确认播完后才变为假。刚开始播放的第一帧也可能为零。
- `Release(revision, nowMs, 90)` / `release` 从当前姿势平滑收回并丢弃余下次数，可指定 1 到 560 毫秒。重复调用不会延长收回时间。需要立刻交还控制权时调用 `Stop()` / `stop()`，同一帧把零写回角色，并让宿主撤销待处理的建议。已用序号仍会被拒绝。
- `Reset(newRevision)` / `reset` 只接受更大的版本号，清空动作后允许从序号 1 重新开始。后续调用须同步更新版本号。时钟从头计时时请新建实例。

## 用自己的示范训练

使用 Python 3.10 或更高版本，只依赖标准库。在本 `gesture` 目录内运行，输出路径需尚未使用。

```powershell
python -I -B -S authoring/train.py data/keyframes.csv --out quiet.bytes
python -I -B -S authoring/train.py data/train.csv --out index_raise.bytes
```

复制[动作参数表](data/train.csv)或[逐帧示范表](data/keyframes.csv)，用自己的示范替换内容，保留表头和列顺序。文件使用 UTF-8 编码，小数点用英文句点。每份文件最多 1 MiB，包含 8 到 512 条示范，量化后至少有八种不同的输入组合。另留一组动作做验收。训练素材应由自己制作或已取得相应授权。

| 列 | 含义与范围 |
| --- | --- |
| `emphasis,pace,fatigue,familiarity,energy` | 与播放器的五项输入顺序一致，每项 0 到 1 |
| `nuance` | 相同语境下的表现差异，0 到 1。典型表现填 0.5，克制和舒展的示范分别靠近两端 |
| `peak` | 最高姿势权重，0.05 到 1 |
| `attack_ms,hold_ms,release_ms` | 抬起、停留、收回的整数毫秒数，依次为 40–360、0–480、60–560 |
| `lean` | 曲线偏向，0 到 1。0.5 为标准平滑过渡，数值越高，在峰值附近停留的时间越长 |

逐帧示范表依次写 `take`、六项输入、`ms,weight`。每个编号含 1 到 64 个英文字母、数字、下划线或短横线，对应 5 到 512 个关键帧。同一次示范的六项输入保持不变。第一帧的时间和权重都为零。各帧毫秒数严格递增，动作先单调上升，随后单调下降至零。若有停留，明确写出峰值起止两个关键帧。升降过程至少补一个中间帧。双抬动作先拆成两段，实录抖动先清理。导入器提取峰值和各段时长，再从 101 个曲线偏向候选值里选取拟合平方误差最小的一项。

创建角色时加载一次。Unity 将 `.bytes` 打包为 TextAsset 后，使用 `new GesturePlayer(revision, profile.bytes, 17)`。Godot 将该文件加入导出过滤器，然后使用 `Gesture.new(revision, FileAccess.get_file_as_bytes("res://quiet.bytes"), 17)`。传入 null 时使用内置模型。显式传入空文件、损坏或格式错误的字节时，`IsReady` / `is_ready()` 为假，通道保持零权重。校验值只能识别损坏，请从可信来源分发模型。

## 模型学到了什么

训练器对六个输入、八个 ReLU 隐藏单元、五个输出的网络执行 160 次全批量 Adam 更新。101 个权重及偏置按比例 64 量化到有符号八位整数，再用训练集校正量化造成的输出均值偏差。模型文件共 141 字节，含 8 字节版本和结构头、101 个系数以及 SHA-256 摘要。内置模型的 SHA-256 为 `86fe7338cf05efbdd0ca47cf53916d38abeeda549d59eef3fe678ba72267fd01`。

宿主提供的五项输入会量化到八位。角色种子的低 16 位、动作序号和本次动作中的重复次序共同生成第六项输入，使每次变化可复现。每抬一次只推理一次。逐帧采样按宿主时钟计算曲线，掉帧后直接到达当前姿势。采样循环不会训练、读文件、请求模型服务或调用随机数生成器。

## 复现检查

```powershell
python -I -B -S check.py
python -I -B -S check.py --engine $godot --editor $unity --dotnet (Get-Command dotnet).Source --out checks.json
```

第一条命令重新训练两份示范，逐字节比对两套内置权重，检查异常输入并评估合成曲线。第二条命令还会运行选定的本机宿主。将 `$godot` 设为 Godot 4.8 控制台程序路径，`$unity` 设为 Unity 2022.3 的 Unity.exe 路径。脚本只调用 Unity 自带的 Roslyn 编译器和 Mono。可选的 .NET 检查使用 SDK 10，包源列表为空。用 `--scratch` 指定已有的临时目录。

[生成脚本](data/synthetic.py)分别使用两个种子生成 192 条训练示范和 96 条留出示范，量化后的输入组合没有重叠。从 0 毫秒起每隔 16 毫秒采样至 1392 毫秒，另加 1400 毫秒终点，计入回落后的零值。8,544 个采样点的平均绝对权重误差为 **0.00501149**。固定曲线取训练集中各时刻的中位数，误差为 **0.05163423**。在这组公开合成示范上误差降低 90.29%。两组示范共用同一套生成规律。该测试只衡量曲线拟合，真人动作的自然程度、触发时机和其他模型骨架上的表现仍需另测。

每个选定宿主都会回放 18,566 次操作并与 Python 参考值比对，覆盖全部留出采样、坏权重、自定义关键帧、动作中断与收回、重复、重放、过期版本和接近整数上限的时间戳。Godot 还检查 Add2 参数绑定。测试未覆盖导入的人物骨骼、Unity 编辑器播放模式、IL2CPP 或移动端构建。

随附的 AI 辅助开发源码、合成数据及内置模型适用 [Apache 2.0 许可证](LICENSE)，详见[来源声明](NOTICE)。
