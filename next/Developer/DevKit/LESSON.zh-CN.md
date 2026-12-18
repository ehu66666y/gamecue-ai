# 用自己的物品和台词做一次离线验收

[English](LESSON.md) · [可编辑的教学题](lesson.json) · [稳定版](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.8.0)

[同伴的有限感知与资源争用](attention/README.zh-CN.md) · [行走与撤回](control/README.zh-CN.md) · [空间指代](reference/README.zh-CN.md)

**GameCue AI 1.0 开发候选版**

打开 [雨巷借伞处](demo/README.zh-CN.md)，说“递给我离它近的那一把”。先显示一个参照物，再显示两个，最后试着在确认前移动它。[参照物接口](reference/README.zh-CN.md)会分清缺少参照物和距离相同。[移动接口](control/README.zh-CN.md)提供可以随时打断的模拟行走。两个接口都使用离线读句器，执行权留在游戏里。

这个版本可以识别部分拆开的短语动词、口头改口和玩家接管。请提供公开名称和别名，多义简称可以单独声明。收到任何新输入都会撤销待处理请求，说“别停”也不会自动恢复上一次预约。用自己游戏的案例决定启用范围。

桌面上只有线轴和灯笼。玩家请你给**线轴架**贴签。线轴架还没搬进屋，角色应该追问。把它搬进来，同一句话才可以给出线轴架的预览。

**这是一个刻意简化的教学例子。** 它让你快速检查接线、词表和时序。14 条教学句子不代表新游戏的正确率。工具只生成建议。常规回放不会调用确认、移动、拾取或其他世界写入。额外测试仅在内存中模拟写入。

## 先跑一遍

准备 Python 3.11 或更高版本。在源码仓库根目录执行以下两行，输出目录必须是新目录。已有构建好的开发包或解压包时，直接进入其中含 `run.py` 的 `DevKit` 目录。

```powershell
python -X utf8 -I -B -S next/build.py --out .artifacts/reader-lab
Set-Location -LiteralPath .artifacts/reader-lab/DevKit
```

选择已安装的宿主。运行时使用一次性目录，使用 .NET 时只依赖本机 SDK，不拉取 NuGet 包。

```powershell
# .NET 10
python -I -B -S run.py
python -I -B -S run.py --prewarm
python -I -B -S run.py --text "给线轴架贴签。"
python -I -B -S run.py --text "给线轴架贴签。" --world open
python -I -B -S run.py --text "灯笼。" --offer label

# 只装了 Godot 4.8
python -I -B -S run.py --engine $engine --skip-dotnet

# 已安装 .NET 10、Godot 4.8 和 Windows 版 Unity 2022.3
python -I -B -S run.py --engine $engine --editor $editor --check --report first.json
```

`$engine` 和 `$editor` 分别指向 Godot 控制台程序和 Unity.exe。Unity 检查只用随附编译器与 Mono。报告路径必须是新文件。报告含顺序号、建议 ID、原因、计时和确认资格，不含原句。原句会短暂出现在本机测试文件中。请用虚构数据，敏感文本也不要直接放在命令行。

## 把桌面换成你的游戏

1. 复制 `lesson.json`。每个 world 都是一个角色被允许看到的局部快照。用你自己的动词 ID、口语说法、角色称呼与物品来替换。每个物品最多 16 个别名，显示名另计。距离和朝向用宿主观测值。物品被替换时升高 generation。工具把每行当成独立请求，真实游戏中的多步交互另用生命周期测试。
2. `public_nouns` 是可选的公开词表，允许写已公开的名词，不要写隐藏关卡、未解锁物品或任何秘密。去掉这一项或使用 `--no-glossary` 测另一组。即使玩家刚改口，提到已经消失的旧名称也可能引发追问。对照时同时统计误替换和漏掉的正确请求。
3. 每行前四项依次是场景 ID、语言标签、原句、上文已经提出的动词 ID（没有就留空）。可追加预期的路由、动词和目标。只有 `preview` 有动词和目标。`clarify` 需要追问，`cancel` 取消，`none` 交还给对话或应用。只有前四项进入运行端，语言标签不作分类依据。
4. 运行 `python -I -B -S run.py --scene mine.json --report mine-result.json`，看 `missedStop`、`falsePreview`、`wrongTargetOrVerb` 和 `rightPreview`。首轮 exact 同时要求路由、动词和目标正确。P95 是 Ask 内的微秒数，包含首次调用和可能的重读。进程启动、编译、观察、渲染、外部大模型与传感器耗时另计。小样本的 P95 很容易落在冷启动那句。
5. `--check` 会测词表边界、改口和旧确认。若标注不符或宿主在路由、目标、动词、凭据状态上不一致，退出码为 1。原因码仍在报告中。保留一套开发时没见过的真实场景，再测遮挡、撤权、改口、读档和多人同时抢占。不要用调试过的题宣称达到生产准确率。

## 预热与首次响应

默认关闭预热。加 `--prewarm` 后，会在加载场景时用一次性角色和八句虚构输入运行读句器，立即撤回每次预览。预热不读玩家指令，不共用游戏的交互记录，也不会确认动作。正式接入时在加载界面调用一次 `ReaderWarmup.Run(sharedHead)`，或在 Godot 里调用 `preload("res://addons/gamecue_reader/reader_warmup.gd").run(head)`。不要每帧重复调用。

报告的 `setupUs` 为加载数据和场景的耗时，`prewarmUs` 是额外的预热时间，`firstUs` 为真实测试的第一句。均使用微秒，不含外部应用启动时间。把三项相加，才能判断总等待是否变短。

## 接入边界

- 在空白 Godot 4.8 工程复制 `Godot/addons`。按 `probes/reader.gd` 加载 `res://addons/gamecue_reader/speech.bin`，导出时包含这个非资源文件。预览令牌属于当前角色。只有玩家同意后才能用当下观察重新确认。
- 在空白 Unity 工程将 `CSharp` 放进 Assets。用 `Resources.Load<TextAsset>("GameCueLab").bytes` 读取数据，用 `probes/reader.cs` 中的类型初始化。已有稳定包时先在副本试用。包里含同名核心程序集，不要重复装载。
- `--check` 的内存模拟展示确认与结算的两次复核。宿主仍须检查权限、视野、物品版本、取消和位置，并提供直接接管通道。不要把预览当作执行许可。仿真里的判定不能代替真实设备的控制与安全系统。

两个 int8 分类器与一个[话语分类器](learning/model.json)共用文本特征，一起判断请求、改口、陈述和撤回。它们没有授权能力，也不能创建物品。保留独立于语言识别的手动停止入口。每次新输入都会使上一张未完成的凭据失效。

作者 LSM，采用 Apache-2.0。AI 参与测试设计与流程优化、双语合成训练样本编写、绘图和部分代码实现。示例和评测题均为合成数据。接入时先用一批来自自己游戏、从未参加调试的对话验收。
