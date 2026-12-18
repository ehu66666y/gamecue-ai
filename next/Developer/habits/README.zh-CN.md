# 教角色在合适的时机做小动作

[English](README.md)

这个可选评分器从你的表演标注里学习，每句最多提议一个装饰性动作，也可以保持静止。`GestureDirection` 继续检查动作可用性和冷却，剧情模型仍可否决提议。评分器本身不会播放动作、提交任务、读写存档或执行游戏操作。

## 用自己的动作表训练

在本目录使用 Python 3.10+ 标准库运行。输出文件名须尚未使用。

```text
python teach.py fit examples/cues.json examples/preferences.json cast.gch --repeat 2 --margin 100
python teach.py predict cast.gch examples/cues.json predictions.json
```

[六条样例](examples/cues.json)里，引座员和飞行员都在礼貌地欢迎来客，[表演偏好](examples/preferences.json)各不相同。建议跨场景复用描述词，加入静止片段和不同动作历史，留出完整场景供检验。

* 每条唯一的 `id` 对应一个 `intent`，填动作 ID 或 `still`。可选的 `reason` 解释表演意图。编号、场景名和解释都不进入特征表。
* 每条提供 `plot`、`beat`、`tone` 和同一组 1–8 个不重复的 `choices`，顺序不限。可选字段有 `scene`、`role`、`traits`、`words` 和 `played`。角色特征与补充词各允许最多八个不重复标记。
* 标记由 1–32 个 ASCII 字母、数字、点、下划线或连字符构成。动作 ID 区分大小写，保留 `still` 和 `none`。按从旧到新的顺序提供本角色最多 64 条记录。只记实际可见的动作，确认静止可记 `none`。提议和超时都不写入。

## 接入游戏

复制对应的[运行时脚本](runtime)，把训练产物作为文本加载一次。Unity 可以将副本改为 `.txt` 后读取 `TextAsset.text`。Godot 导出时包含数据文件。评分器与动作导演使用同一套动作表。

```csharp
// LSM.GameAI，C# 8。构造一次，每句重新评分。
var habits = new GestureHabits(profileText, catalog);
var scores = habits.Scores(frame.Plot, frame.Beat, frame.Tone, traits, played, role, words);
var ticket = direction.Begin(worker, nowMs, frame, scores);
```

```gdscript
var habits = preload("res://gesture_habits.gd").new(profile_text, catalog)
var scores = habits.scores(frame.plot, frame.beat, frame.tone, traits, played, role, words)
var ticket = direction.begin(worker, now_ms, frame, scores)
```

缺少特征或记录时传空数组。最后两个参数可省略。加载时检查 `Ready` 或 `is_ready()`。数据无效、动作描述与语气及补充词都无匹配、平分或分差不足时返回**空评分表**，原样传给导演以跳过本句。只有明确希望剧情模型从全部合格动作中选择时才传 `null`。后续照常处理票据和动作可见回执。

## 学习与抑制重复

GCH1 保存按序排列的词项、长词前四个字符、上次动作和连续次数的投票结果。程序按标点切词，统一 ASCII 大小写。每项先加一次均匀分布的虚拟观察，再计算超出各类均匀份额的支持度。动作描述、语气和补充词的权重是背景描述的两倍。整数分数上限为 1000，只用于排序。

最近四条记录从新到旧分别给相同动作扣 100、50、25、12 分。`--repeat 1..4` 限制连续次数。设为零可关闭显式扣分与连用上限，仍保留学到的历史偏好和游戏规则。第一名必须比包括静止在内的第二名至少高出 `--margin 1..1000` 指定的分数。训练最多接受 10,000 对标注。产物最多 2,048 个特征和 131,072 个 ASCII 字节。SHA-256 用于检测损坏，请分发可信数据并避开敏感描述。

## 开发集实测

[example.gch](example.gch) 使用**全部 60 条公开开发样例**训练，大小为 8,572 字节，与上面的六条教学数据分开。[评估](results.json)逐次留出五个场景之一，每轮用 48 条训练、12 条预测。每行依次记录编号、作者偏好、模型提议和分数。共命中 **27/60**，其中静止 20/21，应有动作 7/39。漏掉 32 次动作，多提议 1 次动作，错选其他动作 0 次。反转动作表顺序没有改变结果。场景间共用词汇很少，迁移能力有限。这里统计的是剧情模型否决前的本地提议，样例均为虚构。

.NET 10、Unity 2022.3.62f2c1 Mono 和 Godot 4.8 各验证 231 行，结果一致，覆盖损坏数据和历史滚动。测试回调实际走通了跳过、否决和接受。未启动渲染或真实 AI。使用 Godot 控制台与 Unity Editor 路径，运行 `python check.py --kit ../DevKit --engine "$godot" --editor "$unity" --out local.json` 可复验基础 51 行。加 `--direction ../direction` 检查联动。源码目录包含公开数据时，可加 `--study ../direction/transfer` 复验开发集。
