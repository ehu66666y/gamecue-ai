# GameCue AI 的命名与同类项目调研

游戏本地 AI 的最新专项调研见[同类项目与取舍](ALTERNATIVES.md)，包含竞品能力、实际验证方式和 GameCue 的差异。下文保留早期命名调研。

**建议仓库名为 `gamecue-ai`，展示名为 GameCue AI。** “Cue” 在剧本里表示给表演者的提示。在游戏里，一次过场结束、一个问题或一条任务线索都能触发一个 cue。这个名字适用于对白、提示、回顾和意图识别。保留原有的 `LSM.GameAI` 命名空间与 `com.lsm.gameai` 包 ID，已有工程无需批量改引用。

Suggested GitHub description — **Bundle small local AI models with games for offline NPC dialogue, intent matching and authored fallbacks. Godot and C# / Unity.**

仓库地址为 [ehu66666y/gamecue-ai](https://github.com/ehu66666y/gamecue-ai)。建议 Topics 为 `game-ai`、`godot`、`gdscript`、`unity`、`csharp`、`offline-ai`、`npc-dialogue`、`llama-cpp`、`gguf`、`embeddings` 和 `apache-2-0`。项目名称尚未进行商标核查。

## GitHub 高 Star 样本

于 2026-12-13 通过 GitHub 公开仓库数据记录 `stargazers_count`，结合 README、功能入口和示例梳理。数据会变动，下面是按相关性挑出的样本。通用运行时的受众比单引擎插件大，Star 数不能代表移动端速度或模型质量。

| 仓库 | Star 快照 | 命名和主要内容 | 对本项目的影响 |
| --- | ---: | --- | --- |
| [Ollama](https://github.com/ollama/ollama) | 190,028 | 短品牌名。把模型管理、命令行、API 与示例放在统一入口 | 开发者调试保留简明的 CLI，玩家包直接启动推理 |
| [llama.cpp](https://github.com/ggml-org/llama.cpp) | 139,028 | 模型家族配技术后缀。GGUF、本机 CPU/GPU 推理、库、服务与示例 | 在游戏内直接调用库，把文件格式和运行时放在适配器层 |
| [Godot](https://github.com/godotengine/godot) | 122,027 | 品牌名。下载、文档、构建说明、扩展机制与生态入口清晰 | 主 README 给出可玩的场景和接入路径，构建细节独立成文 |
| [MLC LLM](https://github.com/mlc-ai/mlc-llm) | 23,441 | 技术名加用途。编译部署、多平台接口与端侧运行 | 将构建目标、模型文件、平台原生库分开管理 |
| [Generative Agents](https://github.com/joonspk-research/generative_agents) | 22,477 | 用研究主题直接命名。角色记忆、规划、互动与模拟回放 | 把角色已知事实和当前事件分开，长期记忆交由游戏管理 |
| [AI Town](https://github.com/a16z-infra/ai-town) | 10,923 | 把 AI 和具体场景组合。角色自主活动、对话、世界模拟及可运行模板 | 用同一个小场景演示多种能力，让玩家看得出区别 |
| [Godot demo projects](https://github.com/godotengine/godot-demo-projects) | 9,922 | 直接点明引擎和用途。独立工程、按主题归类、可直接导入 | 同时提供完整示例和适用于已有项目的插件 |
| [LiteRT-LM](https://github.com/google-ai-edge/LiteRT-LM) | 7,060 | 运行时品牌加模型类别。边缘设备推理、多平台后端、设备示例 | 保留平台适配接口。桌面结果不能代替手机实测 |

## 与游戏直接相关的对照组

| 项目 | Star 快照 | 主要内容 | 借鉴与区别 |
| --- | ---: | --- | --- |
| [LLMUnity](https://github.com/undreamai/LLMUnity) | 1,744 | 模型加引擎名，本地角色、对话历史、检索和输出约束 | 保留可选 Unity 接入示例。主品牌跨引擎，兼容性体现在包名和文档 |
| [NobodyWho](https://github.com/nobodywho-ooo/nobodywho) | 1,727 | 品牌名，本机聊天、向量与 Godot 等引擎集成 | 优先做游戏进程内加载，模型与引擎分离。其 EUPL 授权需单独审查 |
| [Mantella](https://github.com/art-from-the-machine/Mantella) | 429 | 品牌名，连接语音识别、角色对话、上下文与语音合成 | 角色使用受限场景事实。当前版只处理文本和 ID，未实现语音链路 |

以上项目用于研究。玩家包实际用到的第三方组件以 `Licenses/`、[来源清单](../native/sources.json)和[许可核对表](LICENSE-GUIDE.md)为准。未把研究项目的品牌、代码或演示素材直接搬进游戏。

## YouTube 的标题与展示顺序

按公开索引可见的播放、点赞和关联性取样。YouTube 没有统一的项目评分，以下数字为检索时显示的快照，索引可能滞后或取整。材料来自标题、简介与公开元数据，未逐帧观看视频。没有把本表视作全平台排行。

| 标题与来源 | 发布日 | 播放 / 点赞 | 命名和内容的启发 |
| --- | --- | ---: | --- |
| [Mantella 发布预告 · Art from the Machine](https://www.youtube.com/watch?v=FLmbd48r2Wo) | 2023-08-19 | 84,841 / 1,200 | 先讲玩家能与 NPC 交谈，再列语音和生成工具。首页先让人试玩 |
| [Mantella 语音与长期记忆更新](https://www.youtube.com/watch?v=fJPY6sD527A) | 2023-06-18 | 42,916 / 1,100 | 用两个能被玩家感知的变化命名版本，便于理解更新价值 |
| [Leon van Zyl 的 Ollama 本地运行教程](https://www.youtube.com/watch?v=Lb5D892-2HY) | 2024-07-08 | 45,172 / 1,000 | 标明结果、工具和步骤。把开发机教程与玩家说明拆开 |
| [Royas Godot 的 NobodyWho 对话教程](https://www.youtube.com/watch?v=UjbYQrA3dwc) | 2025-03-14 | 10,807 / 318 | 从会回答的 NPC 切入，再交代用什么插件和引擎，降低接入门槛 |
| [Unity 动态 NPC 对话与本地语音](https://www.youtube.com/watch?v=T7sd8_pNj4E) | 2026-08-30 | 2,600 / 59 | 标题让人直接看到用途和技术范围。语音可作为以后独立模块，不写进当前功能承诺 |

建议演示标题 **《玩家不用装 AI，摆渡人就能离线回答｜GameCue AI × Godot》**，英文 **Offline NPC Dialogue in Godot with GameCue AI**。开场完整展示解压、启动和第一次问价，再用同一问句比较即时生成、匹配台词和保底。接着切换语言，最后展示替换一个文件和重新导出。录制时标明设备、权重版本和模型是否已预热。

## 与成熟方案仍有的差距

1. 已有双语场景和 Windows CPU 实测，手机端仍缺真实 ABI 构建、低内存和温控数据。优先补 Android 实机的第二档。
2. 当前向量匹配适合 2–8 条候选。长记忆、数百段知识检索和语音需要独立的索引、权限与性能设计。
3. 当前通过构建参数切换模型。批量设备评估、可视化导出面板、签名和商店交付仍需单独建设。
