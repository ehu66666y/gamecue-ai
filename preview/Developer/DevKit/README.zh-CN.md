# GameCue AI 0.9.5 · 1.0 提前测试版

**仅供提前测试，后续会发布更完善的 1.0 正式版。** 请在测试工程中使用，保留动作确认。

[English](README.md) · [动手测试物品与指令](LESSON.zh-CN.md) · [在空工程接入](START.zh-CN.md) · [换模型与快速验证](SWAP.zh-CN.md) · [Agent 技能](../skills/gamecue-field/SKILL.md) · [用同一组动作对照两个剧情模型](BEATS.zh-CN.md) · [放入模型并自动适配](../ADAPT.zh-CN.md)

先把 `Godot` 文件夹复制到工作区，再用 Godot 4.8 导入副本的 `project.godot`。按 F5 从失物铺开始，按 **F2** 切换到调音台。Windows 玩家也可直接启动独立试玩包。两处场景都为接入教学设计。实际游戏里的正确率要用自己的词表、空间关系和未参与开发的口语测量。

## 两条独立路径

| 想试的事 | 从这里开始 | 如何判断成功 |
| --- | --- | --- |
| 同一对象临时换动作，再换对象 | [深夜调音台](mixing/README.zh-CN.md) | 依次输入“把钢琴调高”“把它调低”“换成鼓组”。只应出现调低鼓组的待确认预览。 |
| 玩家撤回 | [动作回执](reversible/README.zh-CN.md) | 生效前一句“算了”就丢弃建议。生效后“撤回上一步”仅打开恢复预览，再确认且状态仍匹配才能恢复。 |
| 改变语气时保留角色习惯 | [灯下拾遗](acting/README.zh-CN.md) · [Unity 示例](acting_unity/README.zh-CN.md) | 选择 1–4，观察动作与静止。按 Esc 中断，动作回到原姿势。按 S 存档，按 L 读档。 |
| 开发自己的动作 | [剧情选择](story/README.zh-CN.md) · [八周趋势](recollection/README.zh-CN.md) · [训练动作曲线](gesture/README.zh-CN.md) | 局部剧情决定什么时候抬指。小模型算出幅度和时间。可见回执只记一次。 |
| 换模型或多个角色排队 | [随包工作器](stage/README.zh-CN.md) · [本机推理服务](local_story/README.zh-CN.md) · [调度](cast/README.zh-CN.md) | 共用后台资源，保留每名角色独立的记忆与中断权。 |
| 接入自己的关卡 | [参照物](reference/README.zh-CN.md) · [行走与撤回](control/README.zh-CN.md) · [有限感知](attention/README.zh-CN.md) | 让目标消失再点旧按钮，不能写入游戏。 |

命令路径从当前可见对象中提出建议，按输入开始的时刻取消旧凭据。短期指代到期即清除。姿态路径在后台用剧情标记和记忆做选择，不能确认命令、发出位移或修改存档。每条台词都能在模型缺席时开始。

本包附带小型分类器和手势参数。剧情建议需要匹配的 Windows x64 试玩包中的整个 `GameCueStory` 目录，或开发者显式选择的可信本机服务。未配置时可以按空格手动试演。权重不会自动下载。把 C# 示例放入独立 Unity 2022.3 工程，避免同时加载旧版本。

保留开发包原件便于复核。在本目录用 Python 3.11+ 运行 `python -I -B -S turns/sequences.py --kit . --out check.json` 可在 .NET 10 上验证三轮改口。传入 `--engine` 和 `--editor` 分别加测 Godot 4.8 和 Unity 2022.3 自带编译器与 Mono。计分和实际执行测试的分母应分开，重复运行不增加独立样本数。

LSM · Ehu Dynamics · [Apache-2.0](LICENSE) · [声明](NOTICE)。测试流程优化、绘图、部分代码与文档使用了 AI 辅助。
