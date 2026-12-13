# GameCue AI

[![Build and verify](https://github.com/ehu66666y/gamecue-ai/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/ehu66666y/gamecue-ai/actions/workflows/ci.yml) · [v0.5.0](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.5.0) · [Apache-2.0](LICENSE) · [LSM](https://github.com/ehu66666y) · [AI assistance / AI 辅助开发说明](AUTHORS.md)

**Ship local AI with your game and test what it makes characters do.** GameCue AI lets Godot and Unity developers keep movement, inventory and story rules in the engine. The Windows demo runs on the CPU with no account, server or extra downloads.

**让本地小模型随游戏出货，发版前就能查出角色有没有走错。** 支持 Godot 和 Unity / C#。游戏保留移动、背包和剧情的控制权。Windows 示例解压即玩，无需登录、搭建服务或另下权重。

**[Play on Windows / 下载试玩](#downloads--下载)** · **[10 minutes with Godot / 10 分钟接入](docs/GODOT-QUICKSTART.md)** · [English](#english) · [简体中文](#简体中文) · [Feedback / 反馈](https://github.com/ehu66666y/gamecue-ai/issues/new/choose)

## 0.6 preview · Follow-up questions / 插话与指代

**[Try the new scene / 接入与试玩](docs/COMPANIONS.md)** · [CPU timings and mistakes / 实测与错例](benchmarks/TURNS.md) · [Feature audit / 逐项核验](docs/FEATURE-AUDIT.md)

Ask for an umbrella. Ask about breakfast. Then say “Closest to you”. Mei answers the aside, remembers the original offer and checks the positions of the umbrellas. Switch the layout or interrupt a delivery before the gate. Windows downloads below still refer to the published 0.5 release.

先说“递给我一把伞”，中途问“明天早上吃什么”，再说“递给我离它近的那一把”。小梅记得你还在选伞，按现场距离重新判断。新题首测 29/32，修正后同题 32/32。以下公开下载仍对应 0.5。

## [0.5.0 · Rain House / 雨夜小屋](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.5.0)

Give a new object a name, an interaction point and a few capabilities. Ask for an umbrella, choose the red one, then lock its case before confirming. Mei waits and explains why. Swap the layout to give both umbrellas new IDs without retraining. Open **Ferry** for the earlier scene.

给物体挂组件，填用途、名字和支持的动作。说“递给我一把伞”，选红伞，再把柜门锁上。小梅会解释为什么拿不到。还可以在她走向门口时放下木箱，看引擎如何回报未能到达。点“去渡口”还可以试玩上一版的场景。

**[Integrate / 接入动态物体](docs/INTERACTIONS.md)** · [中文实机画面](docs/rain-house-zh.png) · [Headless replay / 无头回放](examples/cabin/replay.json) · [Results and misses / 成绩与错例](benchmarks/CABIN.md)

![Rain House, an offline Godot interaction demo](docs/rain-house-en.png)

On the second set of 32 bilingual requests, **28 matched** and **two incorrectly suggested a concrete action**. Both require player confirmation. Adding local retrieval made no difference on that set. The [24 simulated interactions](benchmarks/CABIN.md) cross-check each receipt against inventory, stove state and position.

第二批 32 句中命中 28 句，两次误建议、两次遗漏。本批加入向量检索没有提高命中率。确认权保留在玩家手中。物理测试使用 24 个状态与任务组合，逐一核对实际效果。

## [0.4.0 · Fitted reactions / 场景特化与角色反应](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.4.0)

Fit local encoders to your own scene. Give the tool examples of **when to act**, **which target to suggest** and **when to stay quiet**. The game still supplies every destination and answer. In Guide, Lin waits for a button press before moving.

用游戏自己的例句训练小分类器，分别判断该不该行动、该去哪个目标、该选哪句回答。模型只提建议。示例要等玩家点击按钮才移动。

**[Fit a model / 特化流程](docs/SPECIALIZATION.md)** · [Agent Skill](skills/gamecue-integrate/SKILL.md) · [Harness input](examples/fit/query.json) · [Godot](godot/addons/gamecue_ai/README.md) · [Unity / C#](packages/com.lsm.gameai/README.md)

**[Import your own motion / 导入角色动作](docs/MOTION.md)** · [Transfer across four encoders / 四个模型交叉测试](benchmarks/results/2026-12-13-specialists/transfer.svg) · [CPU and CUDA measurements / 资源占用](benchmarks/RESOURCES.md) · [0.4–0.6 roadmap / 三版路线](docs/INTERACTION-ROADMAP.md)

The ferry can play a glance, nod or blink on an event, with no per-frame model call. A closed inn stays the intended destination. The [later replay](benchmarks/SPECIALISTS.md#runtime-follow-up--运行时复测) caught 15 of 20 inn requests and never redirected a player to the pier. The chart below preserves the original 16 ms comparison.

游戏可以直接触发注视、点头和眨眼，多个角色可共用一份动作示范。客栈关门时，系统能保留玩家原意。后续回放认出 15/20 条去客栈的请求，剩余 5 条未给建议。下图保留原始 16 毫秒实验。独立验收的 Qwen3 在这一预算下没完成一次 Fast 模型推理，放宽到 250 毫秒后共命中 93/104。

![72 navigation commands and 32 questions, including missed actions, false suggestions and response time](benchmarks/results/2026-12-13-specialists/specialists.svg)

On 72 new guide requests, **Fast matched 67**, with five misses and zero false moves proposed. Requiring both models to agree missed 22. A second pass recovered 16 of those misses. On 32 questions, review fixed five votes and broke two. [Protocol and limitations](benchmarks/SPECIALISTS.md) · [1,776 measured calls](benchmarks/results/2026-12-13-specialists/decisions.csv)

72 条新口令里，快速路径答对 **67 条**，漏走 5 条，没有误建议移动。双模型一致才放行时漏走 22 条，第二轮纠回其中 16 条。32 条问答里，复核纠正了 5 条，也改错了 2 条。[查看测试边界和原始数据](benchmarks/SPECIALISTS.md)

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/godot-ferry-en.png">
  <img src="docs/north-bay-ferry.gif" width="760" alt="North Bay Ferry in Godot. Cen answers in English and Chinese using generation, semantic matching and scripted lines. 北湾渡口实机演示，阿岑用三种方式回答玩家的问题。">
</picture>

*North Bay Ferry · Godot on Windows. Each question has a preset tier limit. Pauses are edited for readability.* [Still image](docs/godot-ferry-en.png)<br>
*《北湾渡口》Godot 实录。每次提问预设了可用档位上限，画面停留时间经过调整。* [静态截图](docs/godot-ferry.png)

## 0.3.0 · Would your NPC stop? / 玩家说“别去码头”，角色会停吗？

<img src="docs/godot-guide-en.png" width="760" alt="Lin walks along the pier in the Godot demo. Manual stop remains available while an AI command is pending.">

**[GameCue AI 0.3.0](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.3.0)** · [Open the Godot project](godot/) · [Unity package](packages/com.lsm.gameai/) · [中文实机截图](docs/godot-guide.png)

The ferryman understood a fare question. The same embedding model sent a guide to the pier even when asked **not** to go. Game-defined stop phrases and [a check inside the exported game](docs/COMMAND-CHECKS.md) now catch those examples. The guide still makes mistakes on new wording.

同一个向量模型能答对船费，却会把“别带我去码头”听成“去码头”。现在游戏先拦截停步词，再交给模型。你可以用自己的指令替换样例，[在导出的游戏里复测](docs/COMMAND-CHECKS.md)。

![Correct decisions, missed directions and wrong movements. 48 条调校口令由 22 条命中提升至 35 条，另写的 30 条中 23 条符合预期。](benchmarks/results/2026-12-13-windows-x64/commands.svg)

**23 of 30 new commands matched.** Six missed movements and one wrong destination remain. “Who runs that hotel?” sent Lin to the inn. The 16 known release checks pass. [Raw decisions](benchmarks/results/2026-12-13-windows-x64/commands.csv) · [Methods and limitations](benchmarks/)

**另写的 30 条新口令中，23 条符合预期。** 6 条该走却停下，1 条询问旅馆经营者的英语问题触发了误走。已知的 16 条发版检查全部通过。[查看原始结果与测试方法](benchmarks/)

| Try it / 试一试 | Where to start / 入口 |
| --- | --- |
| Stop a guide mid-walk or ignore a late reply after switching scenes / 行走中叫停，切场景后拒绝旧指令 | [Character control / 角色控制](docs/CONTROL-MEDIA.md#control) |
| Find an umbrella without knowing its name / 不知道物品名也能找出挡雨的东西 | [Bag and journal search / 背包和日志检索](docs/CONTROL-MEDIA.md#search) |
| Give a crafting hint or locate the subtitle setting / 提示缺少的材料，定位字幕设置 | [English events](godot/data/edge/gameplay.en.json) · [中文事件](godot/data/edge/gameplay.json) |
| Request a postcard or short clip from your own local adapter / 接入自有图像、视频模型，未接入时用预置素材 | [Media adapters / 媒体接口](docs/CONTROL-MEDIA.md#media) |
| Plan an offline RPG or open world / 规划大型单机游戏的端侧功能 | [72 use cases / 72 项端侧清单](docs/ON-DEVICE.md) · [Related projects / 同类项目](docs/ALTERNATIVES.md) |

## 0.3.0 · Windows measurements / Windows 实测

![Windows CPU benchmarks. 12 paired launches per tier. 每档 12 对启动记录，首次模型准备中位数为语义版 90 ms、生成版 1393.5 ms。](benchmarks/results/2026-12-13-windows-x64/performance.svg)

0.3.0 Windows release on one desktop. [72 launches](benchmarks/results/2026-12-13-windows-x64/runs.csv) · [1,008 events](benchmarks/results/2026-12-13-windows-x64/events.csv) · [Rebuild the charts](benchmarks/)

以上为同一台开发机上的 0.3.0 Windows 正式版。首次模型准备时间从场景启动后计起，未测手机。[原始数据、硬件和模型摘要](benchmarks/)

## Downloads / 下载

**[Play on Windows x64 / 下载 Windows 试玩](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.5.0/GameCueAI-Windows-Full-0.5.0.zip)** · **[Edit the fitted Godot project / 下载带模型的 Godot 工程](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.5.0/GameCueAI-Windows-Fitted-Kit-0.5.0.zip)**

Extract **Full** and launch `GameCueAI.exe`. Import **Fitted Kit** in Godot 4.8 to edit both scenes. Rain House combines game rules with optional local object retrieval. The ferry uses classifiers for answers and directions. Both packages run offline and include the two BGE encoders. No generative model is included.

完整解压 **Full** 后打开 `GameCueAI.exe`。用 Godot 4.8 导入 **Fitted Kit** 可编辑两个场景。小屋用游戏规则和可选的本地向量检索筛选物体，渡口用分类器选台词和目的地。两个包均可离线运行，含中英文 BGE 向量模型，不含生成式模型。


| Windows x64 | What's included / 内容 | ZIP |
| --- | --- | ---: |
| [Full / 玩家版](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.5.0/GameCueAI-Windows-Full-0.5.0.zip) | Rain House and North Bay Ferry, CPU runtime and models / 雨夜小屋、北湾渡口、CPU 运行库和模型 | 100.1 MB |
| [Fitted Kit / 开发版](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.5.0/GameCueAI-Windows-Fitted-Kit-0.5.0.zip) | Editable scenes, addon and fitted models / 可编辑场景、插件和同一套模型 | 62.6 MB |

[North Bay Ferry 0.4.0 / 旧版渡口](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.4.0) · [Earlier Windows builds with generation, matching or scripted lines / 旧版生成、匹配和纯台词下载](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.3.0)

| Developer kits / 开发包 | Download / 下载 | Start here / 接入指南 |
| --- | --- | --- |
| Godot 4.8 · no weights / 不含权重 | [Addon / 插件](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.5.0/GameCueAI-Godot-0.5.0.zip) · [Demo / 示例工程](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.5.0/GameCueAI-Godot-demo-0.5.0.zip) | [First dialogue / 第一句对白](godot/addons/gamecue_ai/README.md) · [Bundle models / 打包模型](docs/BUNDLING.md) |
| Unity / C# | [Unity package / Unity 包](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.5.0/com.lsm.gameai-0.5.0.tgz) | [Managed SDK / 托管接口](packages/com.lsm.gameai/README.md) |
| Other engines / 其他引擎 | [CLI & SDK](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.5.0/GameCueAI-tools-0.5.0.zip) · [Source / 源码](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.5.0/GameCueAI-source-0.5.0.zip) | [Tools / 工具](TOOLS.md) · [OpenAPI](docs/openapi.json) |
| Training / 训练 | [Fit](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.5.0/GameCueAI-Fit-0.5.0.zip) | [Specialization / 场景特化](docs/SPECIALIZATION.md) |
| Measurements / 实测 | [Benchmarks](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.5.0/GameCueAI-benchmarks-0.5.0.zip) | Open `index.html` offline / 解压后离线打开 `index.html` |

The eight tested packages use the code at [eaecb7c](https://github.com/ehu66666y/gamecue-ai/commit/eaecb7ca0f3f95633820cbf909f5fcff28e67c7b). The [source ZIP](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.5.0/GameCueAI-source-0.5.0.zip) tracks the release tag, which adds only release documentation. Check all nine archives against the SHA-256 list below.

8 个验收包对应上面的代码提交。源码包与 v0.5.0 标签一致，额外改动仅涉及首页、更新记录和验收记录。下方校验表覆盖全部 9 个压缩包。

[SHA-256 checksums / 文件校验](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.5.0/SHA256SUMS.txt) · [Help / 使用帮助](SUPPORT.md) · [Report a bug / 报告故障](https://github.com/ehu66666y/gamecue-ai/issues/new?template=01-bug.yml)

## English

Write what an NPC knows and what they should say if a model can’t answer. The same call can generate dialogue, match a question to a line you wrote, or return a scripted reply. You can change models at build time without rewriting the scene. Use the same interface for hints, reactions, recaps and choices. Your game decides which actions are allowed.

### Play Rain House and North Bay Ferry on Windows x64

1. Extract `GameCueAI-Windows-Full-0.5.0.zip`. Keep the DLLs and `Licenses` directory next to `GameCueAI.exe`.
2. In Rain House, ask “Bring an umbrella”. Pick red, lock the case and confirm. Mei should leave both umbrellas where they are.
3. Ask Mei to go to the door. Once she starts, click the aisle to block her path. Check the result before moving the crate.
4. Select Ferry to visit the earlier scene. Ask Cen about the fare, preview a direction in Guide or search for a ticket in Bag.

On first launch the game caches about 54 MB of encoder weights in the user’s game data directory. Later launches verify and reuse them. The [source project](godot/) runs with scripted lines until you add a provider.

### Three deployment tiers for custom builds

| Build | What ships | What the player gets |
| --- | --- | --- |
| `generate` | Qwen2.5-0.5B-Instruct Q4_K_M + BGE-small-zh-v1.5 Q8_0 | Fresh dialogue. If generation fails, try a reviewed line, then the fallback. |
| `intent` | BGE + localized lines | Match a question to an authored answer. Unclear matches use the fallback. |
| `offline` · smallest | Scripted content, no weights | Immediate responses with no inference cost. |

All three builds work offline. The default `auto` policy selects available providers within the game's ceiling. Each event can lower that ceiling. For story-critical decisions, check the returned ID against current game state. Generated dialogue can get facts wrong.

### Integrate a game

Open `godot/project.godot` in **Godot 4.8** and press F5 to run the example. In an existing game, copy `godot/addons/gamecue_ai` into `res://addons/`, enable **GameCue AI** in Plugins and copy `godot/data/ferry.en.json` to `res://data/`. Include JSON files in the export filter. This example expects a child named `Label`. Call `ask_ferryman` with the player’s question.

```gdscript
func _ready() -> void:
    if GameCueAI.load_pack("res://data/ferry.en.json") != OK:
        push_error("Could not load North Bay Ferry")

func ask_ferryman(question: String) -> void:
    var cue := GameCueAI.get_cue("ferry.ask")
    if cue.is_empty():
        return
    cue.input = question
    var reply := await GameCueAI.run_cue(cue)
    if is_inside_tree() and not reply.is_empty():
        $Label.text = reply.text
```

- **Bundle a model** with the [Windows export guide](docs/BUNDLING.md). Use `--chat` and `--intent` for compatible replacement files. Use `configure_local` for another inference engine.
- **Unity and C#** share a [managed SDK](packages/com.lsm.gameai/README.md) with `IGameModel`, `ITextEmbedder` and `IBundleRuntime`. The Windows GDExtension is specific to Godot.
- **Other engines** can consume the [JSON contract](docs/openapi.json) through the optional [loopback bridge](src/LSM.GameAI.Bridge/) or implement a native adapter. The [developer tools](TOOLS.md) validate packs, preview lines, bake drafts and measure latency.
- **Localization** uses a stable cue ID and one pack per language. Set `language` on the cue and translate its facts, labels, routes and fallback. Model coverage varies. The included BGE model is primarily for Chinese.

Windows x64 is the tested native target. Android and iOS still need an appropriate native runtime, asset handling and on-device tests. The [test record](docs/VERIFICATION.md) separates real model runs from interface tests.

## 简体中文

先写清楚角色知道什么、答不上来时说什么。游戏调用同一个接口，既能让模型临场生成对白，也能按玩家的意思选一句写好的台词，还能在没有模型时直接给出保底回答。换模型时无需重写场景。这个接口也能用于路人短句、解谜提示、日志回顾和行动选择。能否推进任务、发放物品或改动存档，由游戏判断。

### 试玩《雨夜小屋》和《北湾渡口》

1. 完整解压 `GameCueAI-Windows-Full-0.5.0.zip`。保留 `GameCueAI.exe` 旁边的 DLL 和 `Licenses` 文件夹。
2. 在小屋输入“递给我一把伞”。选红伞，给柜门上锁，再点确认。小梅应说明原因，两把伞都留在原处。
3. 让小梅走到门口，等她出发后点击过道放下木箱。先看行动结果，再挪走木箱。
4. 点“去渡口”，问阿岑船费，试试让小林带路，再到“行囊”里搜船票。

首次启动会在当前用户的游戏数据目录缓存约 54 MB 向量模型，后续启动校验并复用。仓库里的 [Godot 示例源码](godot/) 不带权重，直接运行会使用预写内容。

### 自行打包时可选的三级部署

| 档位 | 默认内容 | 游戏内表现 |
| --- | --- | --- |
| 三级 `generate` | Qwen2.5-0.5B-Instruct Q4_K_M 和 BGE-small-zh-v1.5 Q8_0 | 即时生成，失败后尝试匹配审核台词，最后用保底句 |
| 二级 `intent` | BGE 和本地化台词 | 听懂问法后选一句写好的回答，拿不准时回到保底句 |
| 一级 `offline` | 仅预写内容 | 无推理开销，适合预算极紧的设备 |

三档都可断网使用。默认 `auto` 根据已接入的能力选档，单次调用只能降低上限。剧情关键处建议使用指定 ID 或预写文本，并由游戏再次检查当前状态。小模型可能说错设定。

### 接入自己的游戏

用 **Godot 4.8** 打开 `godot/project.godot`，按 F5 试玩。已有项目可复制 `godot/addons/gamecue_ai` 到 `res://addons/`，在插件页面启用 **GameCue AI**。把 `godot/data/ferry.json` 放进 `res://data/`，导出时包含 JSON 文件。下面的示例需要名为 `Label` 的子节点。把玩家的问题传给 `ask_ferryman` 即可。

```gdscript
func _ready() -> void:
    if GameCueAI.load_pack("res://data/ferry.json") != OK:
        push_error("无法加载《北湾渡口》内容包")

func ask_ferryman(question: String) -> void:
    var cue := GameCueAI.get_cue("ferry.ask")
    if cue.is_empty():
        return
    cue.input = question
    var reply := await GameCueAI.run_cue(cue)
    if is_inside_tree() and not reply.is_empty():
        $Label.text = reply.text
```

- **随游戏打包**请看[完整导出步骤](docs/BUNDLING.md)。同一运行时支持的权重可用 `--chat` 和 `--intent` 替换。更换推理引擎可用 `configure_local` 接入。
- **Unity 和 C#** 共用[托管接口](packages/com.lsm.gameai/README.md)，包括 `IGameModel`、`ITextEmbedder` 和 `IBundleRuntime`。当前 Windows 原生扩展用于 Godot。
- **其他引擎**可按 [JSON 契约](docs/openapi.json) 实现本地适配器，也可用[开发机回环桥接](src/LSM.GameAI.Bridge/)。[命令行工具](TOOLS.md)支持校验、试玩、预生成草稿和测速。
- **本地化**可保持事件 ID 一致，按语言加载不同内容包。`language` 指定输出语言，事实、标签、台词和保底句由各语言包提供。附带的 BGE 以中文为主，其他语言要另测匹配质量。

原生推理已在 Windows x64 实测。Android 和 iOS 需要相应的原生库、资源读取方式和真机验收。[验证记录](docs/VERIFICATION.md)列出了各项测试的实际范围。

## Feedback / 反馈

[Troubleshooting / 常见问题](SUPPORT.md) · [Search issues / 搜索已有问题](https://github.com/ehu66666y/gamecue-ai/issues) · [Report a security issue privately / 私下报告安全问题](https://github.com/ehu66666y/gamecue-ai/security/advisories/new)

| Open an issue / 提交反馈 | What helps / 建议附上 |
| --- | --- |
| [Bug report / 报告故障](https://github.com/ehu66666y/gamecue-ai/issues/new?template=01-bug.yml) | Build, steps and actual reply / 版本、复现步骤和实际回答 |
| [Setup or integration / 运行与接入求助](https://github.com/ehu66666y/gamecue-ai/issues/new?template=02-integration.yml) | Platform, engine and the step that failed / 目标平台、引擎和卡住的步骤 |
| [Feature request / 功能建议](https://github.com/ehu66666y/gamecue-ai/issues/new?template=03-feature.yml) | A game scenario and the behavior you want / 一个游戏场景和你期待的表现 |

Public issues welcome in English or Chinese. Please use made-up examples.<br>
公开反馈支持中英文。请用虚构示例，避免泄露玩家数据、密钥或未公开的剧情。

## Reference / 资料索引

| Topic / 主题 | Files / 入口 |
| --- | --- |
| Shipping a game / 游戏交付 | [Bundle guide / 模型打包](docs/BUNDLING.md) · [Godot](godot/addons/gamecue_ai/README.md) · [Unity](packages/com.lsm.gameai/README.md) |
| Events and models / 事件与模型 | [API](docs/API.md) · [Integration / 开发接入](docs/INTEGRATION.md) · [Models / 模型选型](docs/MODELS.md) · [Python](examples/python/game_ai.py) |
| Decisions / 选型依据 | [GitHub & YouTube / 对标调研](docs/RESEARCH.md) · [Licensing / 授权详解](docs/LICENSE-GUIDE.md) |
| Maintenance / 维护 | [Build / 构建](CONTRIBUTING.md) · [Security / 安全](SECURITY.md) · [Changes / 版本](CHANGELOG.md) |

## License / 许可

Copyright 2026 LSM. Starting with v0.2.1, GameCue AI's original code, examples and documentation are licensed under the [Apache License 2.0](LICENSE). You may use, modify and distribute them in commercial and closed-source games. Include the license, preserve applicable attribution from [NOTICE](NOTICE) and mark modified files. Third-party models, libraries and engine components retain their own licenses.

版权所有 © 2026 LSM。自 0.2.1 起，GameCue AI 的原创代码、示例和文档采用 [Apache-2.0](LICENSE) 许可，可用于收费和闭源游戏，也可修改、再分发。发行时请附许可原文，保留 [NOTICE](NOTICE) 中适用的署名信息，在修改过的文件中明确标注改动。第三方模型、运行库和引擎组件继续遵循各自的许可。详见[发行核对表](docs/LICENSE-GUIDE.md)。
