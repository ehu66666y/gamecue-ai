# GameCue AI

**Ship offline AI with your game.** · **让本地 AI 随游戏一起交付。**

[English](#english) · [简体中文](#简体中文) · [Godot](godot/addons/gamecue_ai/README.md) · [Unity / C#](packages/com.lsm.gameai/README.md) · [Build / 打包](docs/BUNDLING.md) · [API](docs/openapi.json)

**LSM** · [v0.2.1](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.2.1) · [Apache-2.0](LICENSE) · [NOTICE / 署名](NOTICE) · [Partly developed with AI assistance / 部分开发使用 AI 辅助](AUTHORS.md)

## Downloads / 下载

| Windows x64 | What's included / 内容 | ZIP |
| --- | --- | ---: |
| [Full / 即时生成](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.2.1/GameCueAI-Windows-0.2.1.zip) | Qwen2.5 + BGE + scripted lines / 生成、匹配和预写台词 | 551 MB |
| [Light / 语义匹配](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.2.1/GameCueAI-Windows-Intent-0.2.1.zip) | BGE + scripted lines / 语义选句和预写台词 | 73 MB |
| [Scripted / 纯台词](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.2.1/GameCueAI-Windows-Offline-0.2.1.zip) | No model weights / 无模型权重 | 38 MB |

**Developer kits / 开发包** · [Godot addon / 插件](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.2.1/GameCueAI-Godot-0.2.1.zip) · [Godot demo / 示例](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.2.1/GameCueAI-Godot-demo-0.2.1.zip) · [Unity](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.2.1/com.lsm.gameai-0.2.1.tgz) · [CLI & SDK](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.2.1/GameCueAI-tools-0.2.1.zip) · [Source / 源码](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.2.1/GameCueAI-source-0.2.1.zip) · [SHA-256](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.2.1/SHA256SUMS.txt)

## English

GameCue AI gives games one way to request dialogue, short reactions, hints, recaps and decisions. Ship the model with the game, swap it at build time, or play the same scene on a device that can only afford scripted lines. The game owns the story, the available actions and the final decision.

![North Bay Ferry in Godot, with a choice of questions and a free-text field](docs/godot-ferry-en.png)

### Play North Bay Ferry on Windows x64

1. Extract the **entire** `GameCueAI-Windows-0.2.1.zip` and open `GameCueAI.exe`. Keep the DLLs and `Licenses` directory beside it.
2. Ask Cen how much the crossing costs. Try the three buttons or type a question and press Enter. Switch languages at the top right.
3. Watch the response label. You can play while the model loads. The full build runs on the CPU inside the game with no account, service, port, runtime installation or first-run download.

The first launch of the full build caches about 518 MB of embedded weights in the user's game data directory. Later starts verify and reuse the cache. The [source project](godot/) runs without weights. Download the Windows builds from [Releases](https://github.com/ehu66666y/gamecue-ai/releases).

### Three deployment tiers

| Build | What ships | What the player gets |
| --- | --- | --- |
| `generate` · full | Qwen2.5-0.5B-Instruct Q4_K_M + BGE-small-zh-v1.5 Q8_0 | Fresh dialogue. If generation fails, try a reviewed line, then the fallback. |
| `intent` · light | BGE + localized lines | Match a question to an authored answer. Unclear matches use the fallback. |
| `offline` · smallest | Scripted content, no weights | Immediate responses with no inference cost. |

All three builds work offline. The default `auto` policy selects available providers within the game's ceiling. Each event can lower that ceiling. For story-critical decisions, check the returned ID against current game state. Generated dialogue can get facts wrong.

### Integrate a game

Open `godot/project.godot` in **Godot 4.8** and press F5 to run the example. In an existing game, copy `godot/addons/gamecue_ai` into `res://addons/`, enable **GameCue AI** in Plugins and copy `godot/data/ferry.en.json` to `res://data/`. Include JSON files in the export filter.

```gdscript
func ask_ferryman(question: String) -> void:
    if GameCueAI.load_pack("res://data/ferry.en.json") != OK:
        return
    var cue := GameCueAI.get_cue("ferry.ask")
    cue.input = question
    var reply := await GameCueAI.run_cue(cue)
    if not reply.is_empty():
        $Label.text = reply.text
```

- **Bundle a model** with the [Windows export guide](docs/BUNDLING.md). Use `--chat` and `--intent` for compatible replacement files. Use `configure_local` for another inference engine.
- **Unity and C#** share a [managed SDK](packages/com.lsm.gameai/README.md) with `IGameModel`, `ITextEmbedder` and `IBundleRuntime`. The Windows GDExtension is specific to Godot.
- **Other engines** can consume the [JSON contract](docs/openapi.json) through the optional [loopback bridge](src/LSM.GameAI.Bridge/) or implement a native adapter. The [developer tools](TOOLS.md) validate packs, preview lines, bake drafts and measure latency.
- **Localization** uses a stable cue ID and one pack per language. Set `language` on the cue and translate its facts, labels, routes and fallback. Model coverage varies. The included BGE model is primarily for Chinese.

Windows x64 is the tested native target. Android and iOS still need an appropriate native runtime, asset handling and on-device tests. The [test record](docs/VERIFICATION.md) separates real model runs from interface tests.

## 简体中文

GameCue AI 把本地小模型接进游戏。策划给角色写好能知道的事实和保底回答，开发者可以在打包时换模型。游戏用同一个接口处理 NPC 对话、路人短句、解谜提示、日志回顾、意图识别和候选行动。任务推进、物品发放、存档变更仍由游戏判断。

![北湾渡口的 Godot 实机画面，包含预设问题与自由输入框](docs/godot-ferry.png)

### 试玩《北湾渡口》

1. 在 Windows x64 上完整解压 `GameCueAI-Windows-0.2.1.zip`，双击 `GameCueAI.exe`。保留旁边的 DLL 和 `Licenses` 文件夹。
2. 问阿岑「渡一次船要多少钱？」也可以点预设问题，或输入自己的问题按回车。右上角可切换中英文。
3. 留意对话框右上角的回答来源。模型加载期间就能玩，加载完自动接手。完整版在游戏进程内使用 CPU，玩家无需账号、服务、端口、额外安装或首次联网。

完整版第一次启动会在用户游戏数据目录缓存约 518 MB 权重，后续启动校验并复用。仓库里的 [Godot 示例源码](godot/) 不带权重，直接运行会使用预写内容。带模型的玩家包请从 [Releases](https://github.com/ehu66666y/gamecue-ai/releases) 下载。

### 默认三级部署

| 档位 | 默认内容 | 游戏内表现 |
| --- | --- | --- |
| 三级 `generate` | Qwen2.5-0.5B-Instruct Q4_K_M 和 BGE-small-zh-v1.5 Q8_0 | 即时生成，失败后尝试匹配审核台词，最后用保底句 |
| 二级 `intent` | BGE 和本地化台词 | 听懂问法后选一句写好的回答，拿不准时回到保底句 |
| 一级 `offline` | 仅预写内容 | 无推理开销，适合预算极紧的设备 |

三档都可断网使用。默认 `auto` 根据已接入的能力选档，单次调用只能降低上限。剧情关键处建议使用指定 ID 或预写文本，并由游戏再次检查当前状态。小模型可能说错设定。

### 接入自己的游戏

用 **Godot 4.8** 打开 `godot/project.godot`，按 F5 试玩。已有项目可复制 `godot/addons/gamecue_ai` 到 `res://addons/`，在插件页面启用 **GameCue AI**。把 `godot/data/ferry.json` 放进 `res://data/`，导出时包含 JSON 文件。

```gdscript
func ask_ferryman(question: String) -> void:
    if GameCueAI.load_pack("res://data/ferry.json") != OK:
        return
    var cue := GameCueAI.get_cue("ferry.ask")
    cue.input = question
    var reply := await GameCueAI.run_cue(cue)
    if not reply.is_empty():
        $Label.text = reply.text
```

- **随游戏打包**请看[完整导出步骤](docs/BUNDLING.md)。同一运行时支持的权重可用 `--chat` 和 `--intent` 替换。更换推理引擎可用 `configure_local` 接入。
- **Unity 和 C#** 共用[托管接口](packages/com.lsm.gameai/README.md)，包括 `IGameModel`、`ITextEmbedder` 和 `IBundleRuntime`。当前 Windows 原生扩展用于 Godot。
- **其他引擎**可按 [JSON 契约](docs/openapi.json) 实现本地适配器，也可用[开发机回环桥接](src/LSM.GameAI.Bridge/)。[命令行工具](TOOLS.md)支持校验、试玩、预生成草稿和测速。
- **本地化**可保持事件 ID 一致，按语言加载不同内容包。`language` 指定输出语言，事实、标签、台词和保底句由各语言包提供。附带的 BGE 以中文为主，其他语言要另测匹配质量。

原生推理已在 Windows x64 实测。Android 和 iOS 需要相应的原生库、资源读取方式和真机验收。[验证记录](docs/VERIFICATION.md)列出了各项测试的实际范围。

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
