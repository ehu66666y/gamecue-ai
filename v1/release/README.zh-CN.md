# GameCue AI 1.0.0 实测

[English](README.md) · [下载原始数据和复算工具](https://github.com/ehu66666y/gamecue-ai/releases/download/v1.0.0/GameCue-AI-1.0.0-evidence.zip) · [逐组 CSV](replays.csv) · [1.0.0 下载](https://github.com/ehu66666y/gamecue-ai/releases/tag/v1.0.0)

**1,388/1,408 条符合预期（98.58%）。** 这些中英文合成对话都曾用于开发。4A、4B 在首次独立评测时由 RC1 作答，[657/704，5 个错误预览](../evidence/4ab/charts/INDEX.zh-CN.md)。4C、4D 首次由 RC2 作答，[609/704，13 个错误预览](../evidence/4cd/charts/INDEX.zh-CN.md)。1.0.0 回放了两批原题，尚未做新的盲测。

| 正式包，每端分别统计 | 符合预期 | 需要注意 |
|---|---:|---|
| 首轮输入 | 1,007/1,024 | 每组 256 条。目标消失与预热对照不重复计分 |
| 带上文的末句 | 381/384 | 有两次开场没有建立预览，另行记录 |
| 需要预览的指令 | 749/768 | 19 次漏选，含 1 次误判成撤销 |
| 明确撤销 | 224/224 | 对象和动作均不得保留为可执行预览 |
| 误提议、错误配对、模拟误写 | 0、0、0 | 仍要在玩家确认时复查目标、权限和世代 |

动作和撤销都是前两行的子集。其余 1 个错误是把无需动作的输入判成了需要澄清。三端的非计时输出一致。重复主机、预热、物体移除和 16 种确认时序都不会增加独立对话数。这里没有玩家存档、真实机器人或手机真机。

## 延迟

![四组正式包首轮 P95 耗时，虚线为 1 毫秒](latency-zh.svg)

**没有通过全部预设门槛。** 在 Windows x64 上，4A 的 .NET 和 Godot、4B 的 Godot 和 Mono 超过了 1 毫秒。Unity 使用 2022.3 附带的 Mono，在编辑器外执行。每组取原始顺序前 256 条的第 244 个有序耗时，包括第一条。这个时间只覆盖本地命令读取。模型初始化、可选剧情推理、玩家确认、寻路和物理执行另计。

定版前同题回放的 Godot P95 为 0.899、1.092、0.943、1.151 毫秒。正式包回放时有其他本机任务并行，无法把差异单独归因于构建版本或机器负载。两轮的时间都列在 [CSV](replays.csv) 中，`before` 是开发包，`release` 是发行包。[完整协议](../assessment/PROTOCOL.zh-CN.md)

## 独立复算

完整解压[数据包](https://github.com/ehu66666y/gamecue-ai/releases/download/v1.0.0/GameCue-AI-1.0.0-evidence.zip)，在含 `v1` 的目录用 Python 3.11+ 运行以下命令。只读本地数据，不启动模型。

~~~sh
python -ISB -X utf8 v1/release/check.py
~~~

校验程序核对原始清单、输入投影、72 份轨迹、各组计分和 CSV。程序成功退出表示复算一致。输出中的 `protocol passed False` 如实保留了超标结果。要用自己的构建重测，请看[接入说明](../README.zh-CN.md)和[开发用例](../development/relay/README.md)。

[本地换模](../evidence/model-swap/README.zh-CN.md) · [多模型投票的误判](../evidence/operator-votes/README.zh-CN.md) · [可选手势记忆的得失](../evidence/acting/EPISODES.zh-CN.md)
