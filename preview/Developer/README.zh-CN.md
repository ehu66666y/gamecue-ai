# GameCue AI 0.9.5 · 1.0 提前测试版

**仅供提前测试，后续会发布更完善的 1.0 正式版。** 请在测试工程中使用，保留动作确认。

[English](README.md) · [自动适配](ADAPT.zh-CN.md) · [换模型 Skill](skills/gamecue-models/SKILL.md) · [按功能选示例](DevKit/README.zh-CN.md) · [给 AI 助手的 Skill](skills/gamecue-field/SKILL.md) · [用自己的关卡验收](field/README.zh-CN.md) · [只跑新模型](REFERENCE.zh-CN.md) · [检查物体叫法](CATALOG.zh-CN.md)

**第一次换本地模型**　解压 Windows x64 完整开发包，准备 Python 3.11+。把可信的单文件模型放在 `Models`，双击 `adapt.cmd`。看本次重做了什么，再按[适配指南](ADAPT.zh-CN.md)把候选复制到测试工程。口令和动作检查另需 .NET 10 SDK。轻量包不含原生工具。没有自己的例句时，只能用随包示例验证流程。

## 你今天想改什么？

| 用手头的材料做一次验证 | 从这里开始 |
| --- | --- |
| 我有自己的角色和引擎 | 复制一份 `DevKit/Godot` 导入 Godot 4.8，或把 `DevKit/CSharp` 的运行时与所选示例放进 Unity 2022.3。先运行[调音台](DevKit/mixing/README.zh-CN.md)，让一个按钮产生可撤销的效果。 |
| 我有另一款模型 | 用[换模型清单](DevKit/SWAP.zh-CN.md)快检本机剧情服务或动作权重。指令回放只测随包分类器。自定义分类器、语义检索编码器和外部审阅服务各有独立的验收步骤。 |
| 我有一批常说的句子 | 复制 [32 条单句](field/collection.json)或 [87 个双轮样例](field/episodes.json)，用你自己的道具和问法改写，再[分开录入、预测和计分](field/README.zh-CN.md)。 |
| 我想让角色记住近期的表演习惯 | 看[灯下拾遗](DevKit/acting/README.zh-CN.md)。先试手动动作，再选择接入后台剧情建议。存档和模型参数分开管理。 |

小场景用来展示接法。它们没有为你的关卡提供准确率保证。在复杂场景中，先用角色有权感知的物体做局部候选，单独验证同名、消失、遮挡、玩家改口和运行时成本。真实设备需要独立的控制与保护机制。

保留这一份原件，另建工作副本给编辑器。`SHA256SUMS.txt` 校验整个开发包。`DevKit/SHA256SUMS.txt` 单独校验 SDK。没有内置第三方生成模型或 API 密钥。只有显式指定本机模型服务时才会向它发送测试请求。

LSM · Ehu Dynamics · [Apache-2.0](DevKit/LICENSE) · [声明与 AI 辅助范围](DevKit/NOTICE)
