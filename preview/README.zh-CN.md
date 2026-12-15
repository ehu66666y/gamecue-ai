# GameCue AI 0.9.5 · 1.0 提前测试版

[English](README.md) · [测试数据与已知问题](TESTING.zh-CN.md) · [模型适配 Skill](Developer/skills/gamecue-models/SKILL.md) · [接入 Skill](Developer/skills/gamecue-field/SKILL.md)

**本版仅用于提前测试 1.0，后续会发布更完善的 1.0 正式版。** 原有 [0.8.0 稳定版](../README.zh-CN.md)继续可用。两个版本的示例请分别放进独立工程。

| 想体验什么 | 下载后从这里开始 |
| --- | --- |
| [离线试玩 · Windows x64](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.9.5/GameCue-Studio-0.9.5-win-x64.zip) | 整包解压，运行 `GameCueStudio.exe`。在灯下拾遗按 1–4 观察角色手势，按 F2 切到调音台，试试“把钢琴调高”“不，换成鼓组”，按 Esc 打断。试玩含本地 Qwen2.5 0.5B，程序未签名。 |
| [完整开发包 · Windows x64](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.9.5/GameCue-AI-0.9.5-developer-win-x64.zip) | 解压到可写的短路径。准备 Python 3.11+，把可信单文件模型放进 `Developer/Models`，双击 `adapt.cmd`。先检查报告和候选文件，再复制到测试工程。[支持的模型与重算条件](Developer/ADAPT.zh-CN.md) |
| [轻量开发包](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.9.5/GameCue-AI-0.9.5-devkit.zip) | 含本项目的口令和动作数据，不含原生工具或通用大模型。Godot 4.8 导入 `Developer/DevKit/Godot/project.godot`。Unity 2022.3 将 `DevKit/CSharp` 复制进空工程的 `Assets`。[场景与样例](Developer/DevKit/README.zh-CN.md) |
| [独立报告与原始数据](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.9.5/GameCue-AI-0.9.5-evidence.zip) | 解压后打开 `REPORT.html`，选 G、H 查看本次候选的错误和延迟。其他轮次是较早的实现。 |

编码器首次适配使用驿站样例。要在自己的游戏里工作，请提供 `Project/recipe.json` 和任务样本。内容不变时复用缓存，只变验证文本时无需重新拟合。工具只生成候选文件，不会修改游戏。口令头与手势检查需要 .NET 10 SDK。

## 从源码构建

在仓库根目录运行以下命令，使用新的输出目录。构建会从公开样例重建小型口令头并核对运行时代码。无需下载权重。

```powershell
python -I -B -S preview/build.py --out .artifacts/preview095
python -I -B -S .artifacts/preview095/DevKit/run.py --check
```

演示场景只为帮助接入。请让玩家确认目标，并在执行前检查最新状态。请在 [Issues](https://github.com/ehu66666y/gamecue-ai/issues) 标明 0.9.5、平台、最小复现、预期与实际结果，省去私密对话、存档、密钥和模型。

LSM · Ehu Dynamics · [Apache-2.0](../LICENSE) · [AI 辅助说明](../AUTHORS.md)
