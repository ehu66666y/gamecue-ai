# Your first Godot scene / 十分钟接入自己的场景

This small tutorial covers wiring and fallback. Profile your own maps separately. / 这里用极简示例教接线和回退。真实关卡要单独测量。

**Target time** is about ten minutes once a compatible Godot 4.8 build and a fitted kit are available. Model download, training and installing export templates are separate. The scripted path works without a kit.

准备好 Godot 4.8 和本地特化包后，目标是十分钟接通。下载、训练和安装导出模板另计。只想先看到第一句台词，可以不装模型。

## 1 · Install / 安装

Create a new project. Copy `godot/addons/gamecue_ai` into `res://addons/gamecue_ai`, or use the addon from a [fitted kit](SPECIALIZATION.md) from the start. In Project Settings → Plugins, enable GameCue AI. Confirm there is one autoload named `GameCueAI`. Copy `godot/data/ferry.en.json` and `godot/data/ferry.json` into `res://data/`. In the addon ZIP the examples live in `gamecue_examples/`.

新建工程，把插件复制到上述路径，在项目设置中启用插件并检查自动加载项。两个渡口 JSON 文件都放到工程的 `data/` 下。已有工程先比较同名文件，保留原来的内容。

## 2 · Print a line / 显示第一句台词

Create a Label scene and attach this script. Press F6. Switch `english` in the Inspector to change language. Both paths use text from your game.

新建 Label 场景，附上脚本，按 F6。在检查器切换 `english`。第一行立即显示保底台词，模型就绪后再选择对应的船费回答。

```gdscript
extends Label

@export var english := true
var policy := preload("res://addons/gamecue_ai/frame_policy.gd").new()

func _ready() -> void:
    var path := "res://data/ferry.en.json" if english else "res://data/ferry.json"
    if GameCueAI.load_pack(path) != OK:
        text = "Check the JSON path"
        return
    var cue: Dictionary = GameCueAI.get_cue("ferry.ask")
    cue.language = "en" if english else "zh-CN"
    cue.input = "How much is the fare?" if english else "过河多少钱？"
    text = cue.fallback
    if GameCueAI.bundle_status.state == "warming":
        await GameCueAI.bundle_ready
    if GameCueAI.has_specialists():
        var answer: Dictionary = await policy.suggest(GameCueAI, cue)
        if not answer.is_empty():
            text = answer.text

func _exit_tree() -> void:
    policy.clear()
    GameCueAI.cancel_current()
```

## 3 · Switch on semantic matching / 开启语义匹配

Close the editor. From the same trusted kit copy `kit/addons/gamecue_ai/` and `kit/gamecue/` into the corresponding paths under `res://`. Reopen it and run the scene. The reference kit chooses “Two coins” or “两文”. In your own game, create a new recipe for your answer routes. Changing route text invalidates the existing profile.

关掉编辑器，使用同一套产物中的插件和 `gamecue/` 数据，重新打开场景。参考包能选出“两文”。正式接入时将台词、动作和例句换成自己关卡的内容再训练。改过台词后需要重新生成对应配置。

## 4 · Export offline / 打包并断网验证

The bundled native adapter targets Windows x64. In Windows Desktop export options, include `*.json,*.gguf` as non-resource files. Keep the extension, runtime DLLs and notices with the game. Use the reference [Windows exporter](SPECIALIZATION.md#export) for a known-good layout. Test a fresh user data directory and an offline second launch. The first run extracts weights for memory mapping. The game works without Python, PyTorch or a server.

原生包目前实测 Windows x64。导出时加入上面的非资源文件过滤器，保留扩展、动态库与声明。用新用户目录验证首次解包，再在断网环境下启动一次。玩家不需要安装训练工具。项目目录里有多个模型时，只复制选定特化包，不要把整份训练目录打入游戏。

## 5 · Keep control in the game / 让游戏保留决定权

For movement, use the [guide example](../godot/demo/ferry.gd). Check the current scene, actor, revision, destination and navigation permissions again when confirming. On manual input or scene change, clear the policy, cancel the in-flight request and advance the actor revision. Do not call the model in every physics tick.

带路时先展示目的地，确认时重新读取当前角色、版本、目标和通行条件。手动输入或切场景时清理缓存、取消请求并递增角色版本。每个物理帧的实际移动继续交给引擎。
