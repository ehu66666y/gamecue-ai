# 让角色提议小动作，由剧情模型决定是否表演

[English](README.md) · [盲测规则](PROTOCOL.md) · [开发记录](development.json)

可选的 [studio.gch](studio.gch) 每句最多提议一次点头或抬指，也可以保持静止。剧情模型结合场景、剧情、当下台词意图、语气、性格与近期动作决定是否接受。游戏掌握动作许可、中断、动画播放和可见回执。这个评分器没有操作游戏的权限。

## 离线试用

在本目录使用 Python 3.10 或更新版本，只需标准库。请选用尚未存在的输出文件名。

```text
python -X utf8 -I -B -S train.py fit --out rebuilt.gch
python -X utf8 -I -B -S ../teach.py predict rebuilt.gch ferry.json ferry-results.json
python -X utf8 -I -B -S train.py verify
```

[渡船示例](ferry.json)改编自训练材料。第一次感谢船夫，评分器提议点头，分数 439。已经连续点过两次头，再说同一句就返回空表。接着解释系泊规则，提议变为抬指，分数 541。静听潮钟时没有提议。分数只用于比较候选，不能当成概率。这个示例无需启动剧情模型。

## 给自己的角色训练

固定配方使用 [dialogue.tsv](dialogue.tsv) 的 240 行和 [situations.tsv](situations.tsv) 的 180 行。每行按动作描述、语气、表演意图排列，以制表符分隔。420 条 AI 编写的样本里，点头、抬指、静止各 140 条，共 418 个动作描述和 150 种语气。两组描述各出现了两种语气。训练器保留完整描述，再给句首英文动词补上规则的第三人称单数形式。模型大小为 34,481 字节，共 1,548 个特征。领先不足 100 分时不提议，同一动作连续完成两次后不能接着重复。

训练自己的动作表时，另存一份[情境样例](../examples/cues.json)和[表演标注](../examples/preferences.json)。给每条唯一的 `id` 配一个动作 ID 或 `still`。把角色身份、跨场景复用的描述、应保持静止的台词、不同动作历史都写进样本。整场留出一部分剧情检验效果。每行使用同一组动作 ID，最多八个。字段和限制见[训练指南](../README.zh-CN.md)。

```text
python -X utf8 -I -B -S ../teach.py fit ../examples/cues.json ../examples/preferences.json cast.gch --repeat 2 --margin 100
python -X utf8 -I -B -S ../teach.py predict cast.gch ../examples/cues.json cast-results.json
```

## 接入游戏

把对应的[习惯评分脚本](../runtime)和[动作导演脚本](../../direction/runtime)放到开发包运行时旁边。按 ASCII 文本加载一次模型，使用 `index_raise` 和 `small_nod` 两个动作 ID。Unity 可把副本改为 `.txt` 导入，Godot 导出时需包含数据文件。启动时检查 `Ready` 或 `is_ready()`。评分器与导演使用相同的角色特征，缺少特征或历史时传空数组。

```csharp
// 只构造一次 habits。每句重新评分。
var habits = new GestureHabits(profileText, catalog);
var scores = habits.Scores(frame.Plot, frame.Beat, frame.Tone, traits, played);
var ticket = direction.Begin(worker, nowMs, frame, scores);
```

```gdscript
var habits = preload("res://addons/gamecue_reader/gesture_habits.gd").new(profile_text, catalog)
var scores = habits.scores(frame.plot, frame.beat, frame.tone, traits, played)
var ticket = direction.begin(worker, now_ms, frame, scores)
```

**空表要原样传递**，这样没有提案就不会调用剧情模型。传 `null` 会把所有合格动作交给剧情模型选择。没有票据时跳过本句。有票据时逐帧更新，及时清除上一层叠加动作，等姿势真正显示再确认。中断和回执规则见[动作导演指南](../../direction/README.zh-CN.md)。

**跨存档保留习惯**时，模型权重保持不变。游戏按世界、存档、角色分别保存导演的 `ExportMemory()`、`ExportTrends()` 和评分器的 `played` 数组。读档调用 `ImportMemory(memory, trends, nowMs)`，动作和场合的顺序要与保存时一致。Godot 使用对应的下划线命名。评分器按从旧到新的顺序接收最多 64 条记录，最近四条影响重复惩罚。只在 `ConfirmVisible` 成功后追加动作，确认静止时可以记 `none`。仅有提议、模型否决或超时都不要追加。游戏负责持久化，模型不会自动重训。

## 如何看成绩

| 已公开的开发题 | 命中 | 多动 | 漏动 | 动作选错 |
|---|---:|---:|---:|---:|
| 旧模型，逐场留出 | 27/60 | 1 | 32 | 0 |
| 原始 420 条 | 33/60 | 4 | 22 | 1 |
| 补充动词词形后 | 42/60 | 1 | 17 | 0 |

这组旧题参与了特征选择。在剧情模型审核前，新模型命中 20/21 条静止和 22/39 条动作。两张训练表不含角色个人历史，英文词形处理也无法理解自由对白。合成偏好题无法证明真人观感或长期学习效果。

## 换五个新场景以后，角色该不该动？

60 句对白中，编写者希望角色动作 37 次、保持静止 23 次。先锁定模型和评分程序，再由独立的 AI 会话编写[情境](open/cues.json)和[动作偏好](sealed/preferences.json)。保存[预测](predictions.json)后才打开答案。这里比较的是合成的表演偏好，真人玩家的感受仍需另测。详见[盲测流程](PROTOCOL.md)和[计分表](scores.json)。

| 选择方式 | 答对 / 60 | 多做动作 | 漏做动作 | 动作选错 | 实测步骤 P95 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 原有偏好文件 | 28 | 1 | 28 | 3 | 21.1 微秒 |
| Studio | 38 | 4 | 18 | 0 | 26.8 微秒 |
| 剧情模型直接选择 | 21 | 6 | 25 | 8 | 672.043 毫秒 |
| Studio 提议，剧情模型复核 | 29 | 0 | 31 | 0 | 335.575 毫秒 |

建议先把 Studio 当作给动画师的候选提示。加入复核后，应该安静的 23 句全都安静了，但希望有动作的 37 句也漏掉了 31 句。默认关闭复核。若想尝试，放在后台异步执行，过了表演时机就丢弃结果，让台词照常播完。

前两行测的是 Python 载入偏好后的打分耗时。后两行只统计 CPU 上 Qwen2.5-0.5B Q4_K_M 的真实调用。动作列表按正序和倒序各跑一遍，直接选择共调用 120 次，复核调用 46 次，另有 74 次直接跳过。交换次序没有改变选择。三个宿主还核对了本地分数和交给剧情模型的输入。这些重复运行都不增加独立样本数。

在本目录运行 `python -X utf8 -I -B -S blind.py verify` 可离线复算已记录的试验。运行 `python -X utf8 -I -B -S test.py --scratch scratch` 可在旧题上演练故障和模拟回复。正式采集锁定了当时的工作进程与 SDK，离线复算无需权重或密钥。
