# GameCue AI

[English](README.md) · [v0.7.0](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.7.0) · [构建状态](https://github.com/ehu66666y/gamecue-ai/actions/workflows/ci.yml) · [Apache-2.0](LICENSE) · [作者 LSM](https://github.com/ehu66666y)

**[下载离线试玩](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.7.0/GameCueAI-Playground-0.7.0.zip)　[接入 Godot](docs/GODOT-QUICKSTART.md)　[接入 Unity](packages/com.lsm.gameai/README.md)　[让 AI Agent 帮你接入](skills/gamecue-integrate/SKILL.md)　[具身智能与仿真](docs/EMBODIED.zh-CN.md)**

[![GameCue AI · 离线对白与角色微动作](docs/brand/cover-zh.jpg)](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.7.0/GameCueAI-Playground-0.7.0.zip)

玩家说“帮我拿靠近你的那把伞”，下一秒又说“算了”。同伴应该马上停手。即使后台模型随后才给出答案，上一条命令也不能再生效。

GameCue AI 是面向**游戏和具身智能仿真**的本地推理与交互工具。我们的目标是让端侧应用在使用大模型时也能迅速、准确地回应。先在本机处理明确的请求、撤销和权限检查，难判断的部分再交给模型。宿主决定角色看到了什么、能做什么，以及动作最后有没有成功。

> **这些游戏都是刻意简化的教学示例。** 渡口讲对白，小屋讲改口与确认，雨市讲群体反应。真实关卡的物体密度、玩家习惯和硬件差别很大。请用[自己的语句和物件做回放](docs/PLAYTEST.zh-CN.md)。目前的仿真结果不能用来证明实体设备的安全性。

## 接入自己的项目

| 你的起点 | 第一步 |
| --- | --- |
| Godot 4.8 | 安装[插件](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.7.0/GameCueAI-Godot-Store-0.7.0.zip)，启用 GameCue AI，打开 `addons/gamecue_ai/examples/first_scene/first_scene.tscn`，按 **F6**。也可以直接打开[完整示例](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.7.0/GameCueAI-Godot-demo-0.7.0.zip)按 **F5**。 |
| Unity 2022.3 | 用 Package Manager 安装[本地包](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.7.0/com.lsm.gameai-0.7.0.tgz)。新建空场景，打开 **Tools → GameCue AI → Studio**，选择 **Create demo room in this scene**。需要本地模型时另选 [Windows x64 套件](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.7.0/GameCueAI-Unity-Windows-x64-0.7.0.zip)。 |
| 自己的游戏、.NET 或仿真器 | [接入一个动作](docs/COMMANDS.zh-CN.md)。登记动词和别名，每次传入角色当前能观察到的物件。物件改名、替换或新增都无需重训。[试跑仓储巡检](examples/inspection/README.zh-CN.md)。 |
| AI 编程助手 | 打开 [接入 Skill](skills/gamecue-integrate/SKILL.md) 或下载 [Fit 工具包](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.7.0/GameCueAI-Fit-0.7.0.zip)，让助手先接入一个角色、一条输入和一个可撤销的结果，再复测改口、换场景和模型不可用。 |

## 什么工作留在端上

- **即时判断**　[指令接口](docs/COMMANDS.zh-CN.md)支持空间指代、改口和撤销。显示动作预览，确认和执行前各检查一次物件身份和权限。角色的[习惯与微动作](docs/MOTION.md)可以直接响应游戏事件。
- **选用小模型**　[Fit](docs/SPECIALIZATION.md) 可以量化兼容的 GGUF 编码器、训练独立的 int8 任务头，比较一到五个模型的结果。用实际错误率、耗时和体积选配置，保留预写回退。
- **有选择地复核**　0.7 的小屋可让本地 BGE 和 Qwen 对有限选项补充判断。通用大模型复核与受限感知列在 [0.8 路线图](docs/NEXT.zh-CN.md)。图像和视频生成只提供可选接口，默认关闭。

## 在陌生场景里表现如何

给四个新场景配置各自的词表，再用 256 句未参与调试的中英文合成口令实测。Godot 和 Unity Mono 的整体正确率都是 **90.23%**，还没达到 95% 的目标。132 次动作建议有 129 次正确，另有两次不该建议动作，一次选错目标。该组只测建议。

[![跨场景口令，整体 231/256，动作建议 129/132，动作召回 129/144，撤销 30/32](docs/summary-07-zh.svg)](benchmarks/TRANSFER07C.md)

本机解析 P95 分别为 **0.595 和 0.654 毫秒**。大模型生成、渲染和物理模拟另计。把 16,384 件物品按空间分区后，每人取 128 个候选，八人串行一批的 P95 升至 **19.525 和 2.317 毫秒**。建议先缩小观察范围，保留所有可能混淆的目标。[看完整压力测试](docs/scale-final.svg)

**[每项测试为什么这样设计](docs/TESTING.zh-CN.md) · [下载原始数据、图表和核验脚本](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.7.0/GameCueAI-benchmarks-0.7.0.zip) · [逐项能力与限制](docs/REQUIREMENTS.zh-CN.md)**

## 下载与反馈

Windows x64 解压后运行 `GameCueAI.exe`。先试 [Intent 语义版](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.7.0/GameCueAI-Windows-Intent-0.7.0.zip)。需要本地解码复核时用 [Review 四线程](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.7.0/GameCueAI-Windows-Review-0.7.0.zip) 或 [Review 八线程](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.7.0/GameCueAI-Windows-Review-8T-0.7.0.zip)。三个版本都随游戏启动模型。

[全部下载](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.7.0) · [SHA-256](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.7.0/SHA256SUMS.txt) · [更新记录](CHANGELOG.md) · [报告问题](https://github.com/ehu66666y/gamecue-ai/issues/new/choose) · [讨论接入](https://github.com/ehu66666y/gamecue-ai/discussions) · [贡献指南](CONTRIBUTING.md)

由 **LSM** 创建，Godot 发布者为 **Ehu Dynamics**。我会在有空时持续更新项目。AI 参与了测试流程优化、绘图和部分代码编写。[使用说明与署名](AUTHORS.md) · [第三方条款](native/THIRD-PARTY.md)
