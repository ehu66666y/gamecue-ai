# 东侧的灯多闪了一次

[English](README.md)

守灯人能看到北、东两座灯塔。模型预测下一刻的灯光，角色实际只看见东侧多闪了一次。两者差得足够多，就提示角色看向东边。两座一起突变时，没有可靠的首选方向。传感器掉线时，游戏只会收到一条无方向的补证提示。

`ObservationForecast` 是可选的离线比较器。它能接收外部 JEPA 类预测器和配套编码器的输出。包里只有比较逻辑和合成样例，未附加、训练或运行 JEPA。它不访问世界、推理端口、摄像头、存档或动画系统，不发送请求，不改变宿主确认规则。

## 先试一盏灯

Unity 或其他 C# 宿主只需复制 [ObservationForecast.cs](runtime/ObservationForecast.cs)。使用 C# 8 和 .NET Standard 2.1。把 `using LSM.GameAI.Cooperation;` 放在文件头，以下代码放在方法内。

```csharp
var gate = new ObservationForecast(7, 2, 18, 2);
int view = ObservationForecast.NorthMask | ObservationForecast.EastMask;
var ticket = gate.Begin(7, 2, 10, view);
if (gate.Predict(ticket, 7, 2, 18, 10, new float[] { 1, 0, 0, 1 }))
{
    var hint = gate.Observe(ticket, 7, 2, 18, 11, 11, view, new float[] { 1, 0, 1, 0 });
    if (gate.Current(hint, 7, 2, 11, view))
        System.Console.WriteLine($"{hint.Response} {hint.Direction} {hint.Deviation}");
}
gate.Close();
```

Godot 4.8 把 [observation_forecast.gd](runtime/observation_forecast.gd) 复制到 `res://`。

```gdscript
const Forecast := preload("res://observation_forecast.gd")

func sample() -> void:
    var gate := Forecast.new(7, 2, 18, 2)
    var view := Forecast.NORTH_MASK | Forecast.EAST_MASK
    var ticket := gate.begin(7, 2, 10, view)
    if gate.predict(ticket, 7, 2, 18, 10, PackedFloat32Array([1, 0, 0, 1])):
        var hint := gate.observe(ticket, 7, 2, 18, 11, 11, view, PackedFloat32Array([1, 0, 1, 0]))
        if gate.current(hint, 7, 2, 11, view):
            print(hint.response, " ", hint.direction, " ", hint.deviation)
    gate.close()
```

两段都输出 `look 2 1000`。把实际数据改成 `[2, 0, 0, 3]` 会得到 `wait 0 0`。若第 11 刻确定传感器掉线，向 `Observe` 传入可见掩码 0 和空数组，复核时也传 0，结果为 `ask 0 -1`。[灯塔数据表](examples/beacons.tsv) 包含八种情况，`-` 表示空数组。

## 接入自己的预测器

每名玩家的每个角色使用独立实例。在游戏线程调用，保留同一个单调模拟时钟。模型可在别处计算，回调进入游戏线程后再读当前时刻。不要把模型填的时间、用户或权限当成宿主事实。

1. 构造参数依次为 `user, actor, space, width, step=1, ttl=2, threshold=250, margin=50`。用户编号为正整数，角色席位为 1–256。宿主给每一套编码器、预测器、方位定义和预处理分配一个正整数 `space`。无模型时填 0，`Ready` 或 `is_ready()` 为假。相同维度不保证特征可比。
2. 在第 `t` 刻先调用 `Begin(user, actor, t, visible)`，再把角色有权观察的内容送入外部模型。票据保留在宿主的回调上下文里。不可序列化、复制或用编号重建。一个实例只保留一张票据，每刻最多开启一次。新一刻重新开启会作废旧票据和旧提示。
3. 外部预测器为原视野的各个方位预测第 `Due = t + step` 刻的表征。在 `Due` 之前调用 `Predict(ticket, user, actor, space, now, predicted)`。只接受一次，成功后可复用输入数组。给异步模型留足步长，别把迟到结果重贴到新票据上。
4. 在 `Due` 按角色实际视野重新取样，用配套目标编码器得到表征。调用 `Observe(ticket, user, actor, space, sampled, now, visible, observed)`。要求 `sampled == Due` 且 `Due <= now < Due + ttl`。编码可以晚到，取样时刻必须准确。只有宿主确认视野为空或传感器失效，才送 0 和空数组。没有模型输出、回调超时、输入损坏均不产生补证提示。
5. 每次采纳前调用 `Current(hint, user, actor, now, visible)`。可见掩码改变、时钟倒退或到期都会作废该提示。若权限、线索或镜头的对应关系改变，立即 `Revoke(ticket, user, actor)`，即使掩码没变也要撤销。取消任务同样处理。切用户、读档、换场景或换模型时先 `Close()`，再创建新实例。这里没有后台计时器。

`step` 和 `ttl` 均为 1–3600 刻。时刻范围为 0–2147483647，到期时刻也必须在内。无效票据或空结果在 C# 为 `null`，在 Godot 为 `{}`。错用户、错实例、错角色或错版本的结果会丢弃，不会占用正确任务。对当前任务提交坏向量后需重新采样。票据只防本地回调串线，网络身份和权限仍由宿主核实。

## 向量和提示

按北、东、南、西顺序紧密排列可见方位的 `float[]` 或 `PackedFloat32Array`。掩码对应 1、2、4、8，提示方向对应 1、2、3、4。掩码 6 只传东、南两段，每段 `width` 个值。不要给看不到的方向填零，也不要把含隐藏信息的全场向量拆成四份。没有可靠空间对应关系时跳过方向提示。镜头转动后，只有坐标系仍然对齐的方位可以比较。

每段长度 2–4096，分量必须有限且绝对值不超过 1,000,000，向量平方和至少为 10⁻¹²。只给两次均可见的方位计分。偏差为 `1000 × (1 − 余弦相似度)` 四舍五入到整数，范围 0–2000。它无法识别纯幅度变化，也不表示置信度。请用自己的公开开发样本校准 `threshold` 和 `margin`，两者范围均为 1–2000。

| 提示及原因 | 宿主可采用的解释 |
| --- | --- |
| `look / changed` | 最大偏差达到阈值，且没有次选或领先至少 `margin`。只给一个仍可见的方位。 |
| `wait / matched` | 原视野覆盖完整，各处偏差低于阈值。保留原有表演。 |
| `ask / ambiguous` | 最大偏差达标，但与次选太接近。 |
| `ask / partial` | 可比区域没有明显变化，原视野却有缺失。 |
| `ask / lost` 或 `unseen` | 没有可见区域，或两次视野没有交集。偏差为 −1。 |

`wait` 和 `ask` 的方向均为 0。宿主可以忽略任何提示。`ask` 只建议补充角色本来就有权得到的证据。比较耗时随输入长度线性增长，每实例的预测缓冲区最多 64 KiB，另有四个双精度数和少量状态。比较或撤销后清空预测。

## 配合 DevKit 的 Attention

可选示例为 [BeaconDesk.cs](examples/BeaconDesk.cs) 和 [beacon_desk.gd](examples/beacon_desk.gd)。C# 加入 DevKit 的 `ClueJournal.cs` 和 `Attention.cs`，调用 `GameCue.ForecastExample.BeaconDesk.Example()`。Godot 保留 DevKit 的 `addons` 路径，将示例与比较器放在 `res://`，调用 `preload("res://beacon_desk.gd").example()`。

返回值为 `look,skip`。第 11 刻，宿主确认角色亲眼看到了东灯，再调用 `desk.ObserveSight(11, 2, ClueJournal.East, 2)` 或 `desk.observe_sight(11, 2, Journal.EAST, 2)`。保存返回的编号，连同 `desk.Focus.Read` 或 `desk.focus.read` 读到的当前建议一起传给 `CanLook` 或 `can_look`。示例只认可自己登记过的目击编号，最多保留与线索日志容量相同的记录。转述也可能给出 `look`，但转述编号和绕过示例直接调用 `Focus` 登记的编号都无法通过。

检查还要求预测提示和本角色的观察建议仍然有效，且目击时刻与方向一致。观察撤回或到期后不再通过。只有宿主确实核实了角色视野，才可调用目击登记方法。严禁把预测或他人的转述登记为亲眼所见。即使通过，仍由游戏决定是否采用一个可中断的眼神或转头动作。

## 离线复验

在 `Developer` 目录用 Python 3.10+ 标准库运行。只验证一端时删去另一个宿主参数。也可用 `--kit` 指定可信的 DevKit 副本，用 `--scratch` 指定临时目录。`--out` 可省略，若指定，文件名必须尚未使用。

```powershell
python -I -B -S forecast/check.py --engine "$godot" --dotnet (Get-Command dotnet).Source --out forecast-results.json
```

Godot 4.8 无界面运行和 .NET 10 加载 C# 8 的 .NET Standard 2.1 库各验证 1,548 步，逐行相同。覆盖全部 240 种有效源视野与目标视野组合、撤销、过期、错用户、跨实例、重载、坏数据及 Attention 联动。验证使用合成向量，未启动 Unity 编辑器、真实模型或动画渲染。
