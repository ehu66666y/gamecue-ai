# GameCue AI

[English](README.md) · [v1.0.0](https://github.com/ehu66666y/gamecue-ai/releases/tag/v1.0.0) · [![构建与验证](https://github.com/ehu66666y/gamecue-ai/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/ehu66666y/gamecue-ai/actions/workflows/ci.yml) · [Apache-2.0](LICENSE) · [作者 LSM](https://github.com/ehu66666y)

“帮我拿红杯子……等等，改拿蓝的。”玩家一开口改主意，旧预览就失效。要是角色已经看不见蓝杯子，可以先追问。**GameCue AI** 为游戏与具身智能仿真提供端侧动作预览，尽量缩短响应时间、减少误选。宿主决定角色看得见什么、能做什么，以及动作是否真正生效。

## 体验 1.0

**[离线试玩《第三声铃》](https://github.com/ehu66666y/gamecue-ai/releases/download/v1.0.0/GameCueAI-1.0.0-ThirdChime-Windows-x64-Local.zip)** · [自带通义千问的剧情版](https://github.com/ehu66666y/gamecue-ai/releases/download/v1.0.0/GameCueAI-1.0.0-ThirdChime-Windows-x64-Story.zip) · [Godot 示例](https://github.com/ehu66666y/gamecue-ai/releases/download/v1.0.0/GameCue-Godot-Example-1.0.0.zip) · [Unity 包](https://github.com/ehu66666y/gamecue-ai/releases/download/v1.0.0/com.lsm.gameai-1.0.0.tgz) · [全部下载](https://github.com/ehu66666y/gamecue-ai/releases/tag/v1.0.0)

把 Windows x64 压缩包完整解压，双击 `ThirdChime.exe`，按**空格**开场。留意阿翎说话时抬手的时机。按 **H** 占用右手，再按 **1** 重说台词，观察动作变化。剧情版会让本地 CPU 模型在后台判断这一次是否适合做手势。[按键说明](v1/chime/PLAY.zh-CN.md)

| 想做什么 | 从这里开始 |
|---|---|
| 接入自己的游戏 | [Godot 4.8 插件](https://github.com/ehu66666y/gamecue-ai/releases/download/v1.0.0/GameCue-Godot-1.0.0.zip) · [Unity 2022.3 与 Godot 接入](v1/engines/README.zh-CN.md) · [改口和撤销](v1/sessions/overlay/sessions/README.zh-CN.md) |
| 让 AI 编程助手协助接入 | [含三个 Skills 的开发包](https://github.com/ehu66666y/gamecue-ai/releases/download/v1.0.0/GameCue-AI-1.0.0-developer.zip) · [如何选择 Skill](v1/README.zh-CN.md) |
| 替换本地模型 | [Windows x64 完整开发包](https://github.com/ehu66666y/gamecue-ai/releases/download/v1.0.0/GameCue-AI-1.0.0-developer-win-x64.zip) · [哪些能复用，哪些要重训](v1/adaptation/overlay/SWAP.zh-CN.md) · [四个模型的实测](v1/evidence/model-swap/README.zh-CN.md) |
| 模拟视野受限的角色 | [感知与决策边界](docs/EMBODIED.zh-CN.md) · [密集场景](v1/density/README.zh-CN.md) · [手势记忆](v1/evidence/acting/EPISODES.zh-CN.md) |
| 核查实测结果 | [报告与图表](v1/release/README.zh-CN.md) · [离线数据附件](https://github.com/ehu66666y/gamecue-ai/releases/download/v1.0.0/GameCue-AI-1.0.0-evidence.zip) · [SHA-256 校验表](https://github.com/ehu66666y/gamecue-ai/releases/download/v1.0.0/SHA256SUMS.txt) |

这些演示只用来帮助理解一个简单交互。接入大型关卡时，请用实际物体密度、遮挡和中途打断重新测试。接入实体设备时，运动限幅和紧急停止仍由独立控制器负责。

## 能听懂玩家最后一句吗？

1.0.0 在两批已用于开发的合成对话中答对 **1,388/1,408 条（98.58%）**，识别了 224/224 次撤销，未发现错误提议或模拟误写。两批题首次作为盲测时，早期候选版分别答对 657/704、609/704。1.0.0 尚未做新一轮盲测。

**请保留玩家确认。** 这些用例里没出现的错误，在陌生关卡里仍可能发生。Godot 部分测试的 P95 超过了 1 毫秒目标。[测试协议](v1/assessment/PROTOCOL.zh-CN.md) · [上个正式版 0.9.7](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.9.7)

<details>
<summary>0.8 兼容资源、雨亭、渡口与历史测试</summary>

[下载兼容资源](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.9.7/GameCue-AI-0.9.7-compatibility.zip) · [原始版本页](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.8.0)

[![竹帘后响起一声铃，玩家看得见红伞，小梅还看不见。点击查看雨亭指南。](docs/brand/shelter-zh.png)](docs/LOOKOUT.zh-CN.md)

**先去雨亭试一下。** 解压[离线试玩包](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.8.0/GameCueAI-Playground-0.8.0.zip)，双击 `index.html`，选「雨亭」。你看得见红伞，小梅却看不见。按 **W** 掀帘、**P** 预览、**C** 确认。趁伞还没撑开，按 **Esc** 让她停下。

> **这里的游戏都是刻意简化的教学示例，方便你理解原理、拆开接入。** 雨亭只用引擎规则演示视线、声音和许可。复杂游戏、新模型和真实设备上的效果，需要[换成你的数据验收](docs/WORLDCHECK.zh-CN.md)。

## 把一个动作接到自己的项目

| 开发环境 | 第一次接入 |
| --- | --- |
| Godot 4.8 | 启用[插件](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.8.0/GameCueAI-Godot-Store-0.8.0.zip)，打开 `addons/gamecue_ai/examples/first_scene/first_scene.tscn` 按 **F6**。想试雨亭，导入[完整工程](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.8.0/GameCueAI-Godot-demo-0.8.0.zip)，按 **F5**。 |
| Unity 2022.3 | 在包管理器中安装[本地包](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.8.0/com.lsm.gameai-0.8.0.tgz)。空白测试工程里选 **Tools → GameCue AI → Studio → Open Rain Shelter**，点 **Play**。[场景说明](docs/UNITY_RAIN_SHELTER.zh-CN.md) · [Windows 模型套件](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.8.0/GameCueAI-Unity-Windows-x64-0.8.0.zip) |
| .NET 或仿真平台 | [注册一个动作](docs/COMMANDS.zh-CN.md)，传入两件可用物体。预览后换掉其中一件。运行[仓储巡检](examples/inspection/README.zh-CN.md)，看看旧确认为什么必须失效。 |
| AI 编程助手 | 用[接入 Skill](skills/gamecue-integrate/SKILL.md)接一个角色、一个可逆动作，再试一次中断。需要第二意见时，使用[模型复核 Skill](skills/gamecue-review/SKILL.md)。 |

## 哪些步骤需要模型

- **每个角色独立感知。** [感知接口](docs/PERCEPTION.zh-CN.md)区分眼前所见、刚听到的声音和记忆。停止和手动接管留在本地。[角色微动作](docs/MOTION.md)可以由事件驱动，无需逐帧询问大模型。
- **能在端侧解决的先在本地处理。** [Fit](docs/SPECIALIZATION.md)可量化兼容的 GGUF 编码器、训练轻量 int8 分类头、对比一至五个模型。选择配置时，同时看改对几次、改错几次和等了多久。
- **有疑问再复核。** [协调器](docs/COORDINATION.zh-CN.md)支持本机 GGUF、局域网服务或兼容的云端 API，默认关闭。复核结果只能建议预览、追问或放弃。实际执行前，宿主必须再次核对现场。[用自己的场景评测复核模型](docs/REVIEW-QUALIFY.zh-CN.md)。

## 换一套场景，还能听懂多少

在四个陌生场景的中英文合成测试中，两个引擎首次都答对 **218/256**，低于 0.7 的 221 条。32 次撤销全部识别，误预览从 6 次降至 3 次。该实验只测建议，未执行动作。

[![首次判定正确率 85.2%，给出的 127 个预览中有 124 个正确，需要动作的 144 条中有 124 条被正确识别。](benchmarks/digest08/commands-zh.svg)](docs/TESTING.zh-CN.md#edge)

单次本地解析的 P95 为 **Godot 0.695 毫秒、Unity Mono 1.475 毫秒**。另一组[六个新环境的测试](benchmarks/digest08/context-zh.svg)里，BGE 配合物体属性与位置答对 **106/192**。多个角色[同时处理密集数据](benchmarks/digest08/batches-zh.svg)还可能超出整帧时间。跨场景正确率 95% 的目标仍未达到。

**[每项测试为何这样设计](docs/TESTING.zh-CN.md) · [下载原始记录、图表和复算程序](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.8.0/GameCueAI-Edge-Study-0.8.0.zip) · [能力与限制](docs/REQUIREMENTS.zh-CN.md) · [后续规划](docs/NEXT.zh-CN.md)**

## 下载与反馈

在 Windows x64 体验随游戏启动的本地模型，解压 [Intent 语义版](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.8.0/GameCueAI-Windows-Intent-0.8.0.zip)、[Review 四线程版](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.8.0/GameCueAI-Windows-Review-0.8.0.zip) 或 [Review 八线程版](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.8.0/GameCueAI-Windows-Review-8T-0.8.0.zip)，运行 `GameCueAI.exe`。[全部下载](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.8.0) · [SHA-256](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.8.0/SHA256SUMS.txt)

</details>

[更新记录](CHANGELOG.md) · [报告问题](https://github.com/ehu66666y/gamecue-ai/issues/new/choose) · [讨论接入](https://github.com/ehu66666y/gamecue-ai/discussions) · [贡献指南](CONTRIBUTING.md)

由 **LSM** 创建，Godot 发布者为 **Ehu Dynamics**。我会在有空时持续更新项目。AI 参与了测试流程优化、绘图和部分代码编写。[使用说明与署名](AUTHORS.md) · [第三方条款](native/THIRD-PARTY.md)
