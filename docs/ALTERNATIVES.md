# Local AI for games / 同类项目与取舍

**Choose GameCue when the question is “Will a different model still respect the same game rules?”** A content designer can list legal actions, write examples of when a character must stay put, and run those examples against the exported game. The game owns movement, inventory, save data and the fallback for each event.

**GameCue 适合需要验证“换掉模型，游戏规则还守得住吗”的团队。** 策划写出合法动作、目标和必须停步的反例。开发者把同一套口令交给新模型，再在导出的游戏里复测。移动、背包、存档和保底行为始终归游戏管理。

## Related projects / GitHub 同类项目

Reviewed public README files and repository metadata on 2026-12-13. Star counts are a snapshot. No competing runtime was installed or benchmarked. The table describes documented uses, without treating missing documentation as proof that a feature is absent.

下表依据项目自己的公开资料整理。Star 数为当日快照。没有安装竞品或跑横向速度测试，文档没写明的能力不作缺失判断。

| Project / 项目 | Stars | Documented focus / 公开侧重 | When to consider it / 适合的需求 |
| --- | ---: | --- | --- |
| [LLMUnity](https://github.com/undreamai/LLMUnity#readme) | 1,744 | Unity local dialogue and retrieval-augmented generation / Unity 本地对话与知识检索 | Unity teams building rich chat over documents / 基于大量资料做角色聊天 |
| [NobodyWho](https://github.com/nobodywho-ooo/nobodywho#readme) | 1,727 | Local inference, embeddings, reranking, tools, decision scoring and speech / 本地推理、向量、重排、工具、决策和语音 | Teams needing a broad local inference runtime / 需要通用推理能力 |
| [Local Agents](https://github.com/adammikulis/local-agents#readme) | 79 | In-game Godot inference through llama.cpp and model-selected actions / Godot 内嵌模型与角色行动 | Godot projects centered on local agents / 以 Godot 本地智能体为核心 |
| [BehaviorLLM](https://github.com/faelion/BehaviorLLM#readme) | 6 | Unity object decisions through a local llama-server and a prompt inspector / Unity 对象决策与提示检查 | Designers iterating on scene decisions in Unity / 在编辑器里反复调行为 |
| [AgentArena](https://github.com/JustInternetAI/AgentArena#readme) | 5 | Godot research sandbox, tools, deterministic simulation and replay / 多智能体研究、工具和确定性回放 | Studying agent coordination / 研究多角色协作 |
| [NPCMind](https://github.com/TheAmirMohammad/NPCMind#readme) | 0 | NPC knowledge boundaries, fallback lines, validated actions and evaluations / 角色知识边界、保底、动作校验与评测 | Designing a dialogue service for story-heavy games / 重剧情对话服务 |

## Where the work differs / 本项目把精力放在哪

Offline inference, action choice, evaluation and fallback responses all have precedents. Our focus is the path from **an authored command table to a test inside a packaged game**. For example, a game can cap companion controls at embeddings, allow generation in conversation, and use literal search when the device cannot load a model. All three policies live alongside the same game content.

离线推理、动作选择、评测和保底都有先例。这里重点打通**策划写动作表、模型选 ID、引擎执行、打包后复测**。对白可生成，同伴口令限于语义档，背包没有模型仍可按名字查。开发者可以按事件选择成本和失败策略。

1. [Author a command table](../godot/data/edge/control.en.json) and [label positive and negative cases](../godot/data/edge/checks.en.json). Commands are restricted to actor, revision, option ID, target and pace. The model sees the option IDs and labels, while the game resolves destinations.
2. [Run the same cases](COMMAND-CHECKS.md) in C# or Godot and against a Windows export. Mismatches produce a nonzero exit code. The report singles out an unexpected action, distinguishes a guard from a model answer and omits the input sentences.
3. [Ship only the capabilities needed](BUNDLING.md). Three local Windows builds use identical gameplay assets. The no-weight build keeps manual controls, authored dialogue and keyword lookup. [Verify the distribution](VERIFICATION.md) after extraction.

1. [配置动作表](../godot/data/edge/control.json)，写好[要走和不能走的例子](../godot/data/edge/checks.json)。模型从 ID 和文字中选择，游戏按角色、版本、目标和速度执行。
2. 用 [同一批口令](COMMAND-CHECKS.md) 检查 C#、Godot 和导出程序。误动作单独统计，命中停步词和模型判定分别计数，报告不保存原句，失败可阻止发版流程。
3. [按设备打包](BUNDLING.md)。三个 Windows 版本共用游戏内容。无权重版仍有按钮控制、预写对白和关键词检索。对解压后的实际发行物进行[实测](VERIFICATION.md)。

**Limits / 当前边界。** The working reference export is Godot on Windows x64. Unity includes a C# SDK and NavMesh sample. It has no equivalent turnkey native player export here. Speech, video and image synthesis require separate providers. The 16 commands cover one scene and cannot establish model quality across languages or devices.

已有完整玩家包验证的是 Windows x64 上的 Godot。Unity 提供 C# SDK 与导航组件，尚无同等的原生一键导出。语音、图像和视频生成需要另外接入模型。16 条口令只覆盖一个场景，不能代表其他语言、设备或开放世界地图。
