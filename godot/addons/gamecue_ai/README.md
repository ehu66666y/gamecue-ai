# GameCue AI for Godot

## 0.6 · Conversations / 话题切换

Keep one `side_dialogue.gd` instance per actor. Load `side_dialogue.json` from `gamecue_examples/` (addon ZIP) or `data/` (demo). Feed complete utterances to `turn`. Only the host can confirm. Resolve live distances with `spatial_choice.gd`. See `demo/room_turns.gd` in the demo.

每位说话者单独建立会话。选项只匹配完整回答。闲聊记录最多 32 条，默认不留原文。环境变化后调用 `invalidate()`，用新的事实表重新配置。图省事可以从示例工程的 `demo/room_turns.gd` 接入。

## 0.5 · Dynamic objects / 动态物体

Attach `smart_object.gd` to an interaction point. Assign a unique object ID, public description, names, tags, verbs and an occlusion mask. Sample on the physics step after filtering access. Share one `interaction.gd` ledger per world. Start a new epoch on load. Match a goal with `affordances.gd`, show a preview and verify generation and permission at both confirmation and settlement. Never send hidden objects to search. Use `data/cabin.json` from the sample or `gamecue_examples/cabin.json` from the standalone addon.

按交互点设置组件，宿主先过滤感知和权限。遮挡层默认为空，按地图指定墙体。每次动作都要重新核对目标代次与当前状态。内置的语义检索只帮助玩家选物品，不能自行执行。接入示例见完整工程的 `demo/cabin_world.gd`。

## 0.4 · Fitted specialists / 场景特化

Use one `preload("res://addons/gamecue_ai/frame_policy.gd").new()` per scene. Call `await policy.suggest(GameCueAI, request)` with a fitted kit. It returns a proposed action or an authored answer. Call `policy.clear()` and `GameCueAI.cancel_current()` when leaving the scene. See the source guide at `docs/SPECIALIZATION.md`.

每个场景单独创建策略对象。收到建议先检查角色、场景版本和目标，再由游戏确认。调用 `GameCueAI.specialize(request, "review", 34)` 可强制复核，预算单位为毫秒。

## 0.3.0 · Guide, Bag and local assets / 带路、行囊和素材

Use `res://gamecue_examples/edge/` from the addon ZIP or `res://data/edge/` in the demo. Use a separate request for each event. [API guide / 接口示例](https://github.com/ehu66666y/gamecue-ai/blob/main/docs/CONTROL-MEDIA.md)

```gdscript
func check_guide() -> Dictionary:
    var base := "res://gamecue_examples/edge/"
    var request: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(base + "control.en.json"))
    var checks: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(base + "checks.en.json"))
    return await GameCueAI.check_control(request, checks, "offline")
```

Use `decide_control` for live actions, `search` for visible entries and `generate_media` for an optional image or clip worker. Check actor and revision before applying movement. Cancel a request on teardown with `cancel_current()` or `cancel_media()`. The command check does not emit `control_ready`.

插件包的样例在 `gamecue_examples/edge/`，示例工程在 `data/edge/`。中文文件省略 `.en`。`decide_control` 只返回动作，应用前核对角色和版本。`search` 查询可见条目，`generate_media` 调用可选图像或视频适配器。退场分别调用 `cancel_current()` 和 `cancel_media()`。口令检查不会把结果发给实时控制信号。

[English](#english) · [简体中文](#简体中文) · Godot 4.8 · LSM · [Apache-2.0](LICENSE.md) · [NOTICE / 署名](NOTICE.md)

## English

Commercial and closed-source games can use the addon under Apache-2.0. Include the license and applicable notices with your distribution, mark modified files and check third-party models and runtimes separately.

Copy `addons/gamecue_ai/` into your project, then enable **GameCue AI** in **Project Settings → Plugins**. The plugin registers the `GameCueAI` autoload. To run without the editor plugin, register `client.gd` as that autoload yourself. Keep a single owner for the bundled native runtime.

The plugin ZIP includes two sample packs in `gamecue_examples/`. Copy them to a new folder if that name is already used. The full demo project uses `res://data/` instead. Include `*.json` in export filters.

```gdscript
func _ready() -> void:
    if GameCueAI.load_pack("res://gamecue_examples/ferry.en.json") != OK:
        push_error("Could not load North Bay Ferry")

func speak(question: String) -> void:
    var cue := GameCueAI.get_cue("ferry.ask")
    if cue.is_empty():
        return
    cue.input = question
    var reply := await GameCueAI.run_cue(cue, "auto")
    if is_inside_tree() and not reply.is_empty():
        $Label.text = reply.text
```

- `load_pack` replaces the active pack only on success. `get_cue` returns a copy. Use a different language pack for each locale, keeping IDs stable.
- `run_cue` returns a dictionary with `text` or `choiceId`, `tier`, `reason`, `routeId`, `generationFailure` and timing. Invalid input and cancellation return an empty dictionary. `cancel_current()` cancels the active request. Recheck game state before using any choice.
- `offline` uses authored content, `intent` permits matching, `generate` permits generation and `auto` selects available providers. Each call can lower the ceiling. The addon runs without a model.
- To use another native provider, call `configure_local(generator, embedder)`. Both parameters are optional Callables. They must return promptly and call `deliver.call(value)` once when ready. The generator receives `(query: Dictionary, deliver: Callable)` and returns one line. The embedder receives `(texts: PackedStringArray, deliver: Callable)` and returns one vector per string in order. Connect `provider_cancelled(kind)` to your backend. The addon defers completion to the main thread.
- The Windows export in the source repository adds `res://gamecue/bundle.json` and the `GameCueNative` GDExtension. The autoload checks and warms the local files in the background and emits `bundle_ready(status)`. Check `bundle_status` for the current state. No model, native library or downloader is in the plugin ZIP.
- For development only, `configure_bridge(19771, token)` uses a separately started loopback service. Never ship private tokens. The normal player build runs in-process.

## 简体中文

本插件按 Apache-2.0 授权，可集成到收费和闭源游戏。发行时随附许可与适用的署名声明，标明修改过的文件，另行核对第三方模型和运行库的条款。

将 `addons/gamecue_ai/` 复制到工程，在项目设置的插件页启用 **GameCue AI**，由插件注册 `GameCueAI` 自动加载节点。也可以手动把 `client.gd` 注册为同名节点。内置原生运行时应当只由一个节点管理。

插件 ZIP 另附 `gamecue_examples/` 中英文内容包。若原项目已有同名目录，请单独放置并改路径。完整示例工程使用 `res://data/`。导出时包含 `*.json`。

```gdscript
func _ready() -> void:
    if GameCueAI.load_pack("res://gamecue_examples/ferry.json") != OK:
        push_error("渡口内容包读取失败")

func speak(question: String) -> void:
    var cue := GameCueAI.get_cue("ferry.ask")
    if cue.is_empty():
        return
    cue.input = question
    var reply := await GameCueAI.run_cue(cue, "auto")
    if is_inside_tree() and not reply.is_empty():
        $Label.text = reply.text
```

- `load_pack` 成功后才替换当前包，`get_cue` 返回副本。中英文包可复用相同 ID。
- `run_cue` 返回 `text` 或 `choiceId`，以及实际档位 `tier`、原因 `reason`、路由 `routeId`、生成失败原因 `generationFailure` 和耗时。输入无效或取消时返回空字典。`cancel_current()` 取消当前请求。游戏执行候选动作前要复查状态。
- `offline` 仅读预写内容，`intent` 开启语义匹配，`generate` 允许即时生成，`auto` 按已接入能力选择。单次调用可降低档位。没有模型也能运行。
- 自定义本地运行时用 `configure_local(generator, embedder)`。两个参数均为可选 Callable。生成回调收到 `(query: Dictionary, deliver: Callable)`，完成时调用一次 `deliver.call(单行文本)`。向量回调收到 `(texts: PackedStringArray, deliver: Callable)`，按原顺序交回向量数组。不要在主线程阻塞计算。插件将完成通知延迟到主线程。后端应连接 `provider_cancelled(kind)` 停止计算。
- 源码仓库的 Windows 导出脚本会加入 `res://gamecue/bundle.json` 和 `GameCueNative` 原生扩展。游戏启动时在后台校验并预热，完成后发出 `bundle_ready(status)`。当前状态可查 `bundle_status`。插件 ZIP 本身不含模型、原生库或下载器。
- 开发机可选用 `configure_bridge(19771, token)` 连接另行启动的回环服务。不要把私密令牌写进游戏。正常玩家包使用进程内推理。

Author / 作者 **LSM** · Partly developed with AI assistance / 部分内容使用 AI 辅助。
