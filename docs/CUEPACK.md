# One gesture, two games · 跨项目复用一段迎客动作

[雨中迎客](../examples/cuepack/rain.cuepack) 只保存台词、反应规则、归一化曲线、回放检查和一个可选的示例分类头。
在渡口，`lean` 控制小林的 `shift`。在小屋，同一条曲线控制小梅的 `accent`。角色实例、动画幅度、地图权限和游戏状态都留在各自工程。

The same file drives two cosmetic slots. Each game supplies its own [ferry](../examples/cuepack/ferry.json)
or [cabin](../examples/cuepack/cabin.json) binding. The optional two-dimensional head is synthetic.
No encoder, tokenizer, executable code, actor reference or save file travels in the pack.

## Try it in Godot 4.8 · 先试装再启用

Copy `addons/gamecue_ai/` and `examples/cuepack/` into the project root. Include `*.json,*.cuepack`
in the non-resource export filter, retaining `*.gguf` if your game uses it. Attach this script to a Node.
For the other project, change `ferry.json` to `cabin.json` and read the `accent` slot.

```gdscript
extends Node

const Pack := preload("res://addons/gamecue_ai/cuepack.gd")
var player: RefCounted

func _ready() -> void:
    var binding: Dictionary = JSON.parse_string(
        FileAccess.get_file_as_string("res://examples/cuepack/ferry.json"))
    player = Pack.new(binding)
    var report: Dictionary = player.stage("res://examples/cuepack/rain.cuepack")
    print(report)
    if not report.ok or "arrive" not in report.enabled or not player.activate():
        return
    if player.trigger("arrive", ["rain"], player.revision, Time.get_ticks_msec()):
        print(player.wording("arrive", "zh-CN").prompt)

func _process(_delta: float) -> void:
    var frame: Dictionary = player.sample(Time.get_ticks_msec())
    if frame.has("shift"):
        print(frame.shift.action, " ", frame.shift.value)
```

每个角色使用独立的接收器。游戏在每帧的基础动画上叠加本帧偏移，空帧、切包和退出时回到基础姿势。
只把固定的本地槽位接到表现层，不能把包内的名字传给 `call()`、`set()` 或资源加载器。
`trigger` 和 `sample` 共用一个单调毫秒时钟。雨天且不忙时，`arrive` 在 50 ms 和 500 ms
发出 `welcome` 和 `settle`，900 ms 内不重复。首条符合标签的规则生效，同一通道的新片段接替前一段。
内置的 [motion_timeline.gd](../godot/addons/gamecue_ai/motion_timeline.gd) 按原定时刻派发，
晚到的帧直接采样对应进度。示例接线见 [两张地图的测试](../godot/tests/cuepack.gd)。

| 试装结果 | What stays usable |
| --- | --- |
| `stage(path)` returns `ok` | Review `sha256`, `license`, `enabled`, `ignored` and `head` before calling `activate()`. |
| Missing action or channel | All variants of that event stay disabled. Other mapped events can play. No mapped events means full import fails. |
| Role, rig or unit mismatch | Full import fails. Explicitly call `stage(path, "curves")`, then `activate()` and `curve("welcome", "lean", 160)` to read 0.75. No timeline, text or head runs in this mode. |
| `absent`, `disabled_no_encoder`, `disabled_encoder`, `disabled_binding` or `disabled_event` | Text and compatible events remain available. `suggest()` returns an empty string. |
| Failed import or failed self-check | The active version keeps playing. A failed attempt clears any earlier staged candidate. |

同一接收器只接受同 ID、递增版本号的升级。`rollback()` 可以在内存中回到上个可用包一次。
切换和回滚会清除延迟动作并递增接收器的 `revision`，旧请求失效。`status().revision` 才是内容版本号。
需跨重启回滚时，由游戏另外保留已核验的旧文件和摘要。

## Build and verify · 制作与核验

From the repository or Fit kit, use Python 3.11+. The builder refuses to overwrite a file.
The engine test needs the repository or Fit kit layout, including both scenes.

```powershell
python -B tools/gamecue_fit/cuepack.py build examples/cuepack/source --out rain-local.cuepack
python -B tools/gamecue_fit/cuepack.py check rain-local.cuepack
python -B tests/cuepack.py --engine "C:\Godot\Godot_v4.8-stable_win64_console.exe" -v
```

测试为渡口和小屋各建一个临时工程与独立的用户目录。两边加载同一摘要的文件，在五个时刻读取实际场景槽位，
预期依次为 `0, 0.5, 0.75, -0.125, 0`。测试还检查角色位置、小屋库存和炉火、损坏输入、错配与回滚。
这是脚本驱动的无窗口回放，未给两个试玩界面添加导入按钮。省略 `--engine` 只运行 Python 检查。

## Format v1 · 格式与限制

Edit a copy of the [source directory](../examples/cuepack/source). Its file and field names are fixed.
Keep bindings and encoder declarations supplied by the host outside this directory.

| File | Limits |
| --- | --- |
| `manifest.json` | Version 1, positive 32-bit revision, pack ID, author, license, role, rig, unit `normalized`, capabilities `["timeline","curves"]`, 1–8 languages. Supported licenses are Apache-2.0, MIT, CC0-1.0 and CC-BY-4.0. |
| `vocabulary.json` | 1–32 events. Each declared language supplies a prompt and 1–8 terms per event. Missing translations have no fallback. |
| `reactions.json` | 1–64 ordered rules. Up to 16 required and 16 excluded tags, 0–60,000 ms cooldown, repeat policy `ignore`, `queue`, `replace` or `replay`. Each of 1–8 beats references a declared clip with 0–4,000 ms delay. |
| `clips.json` | 1–64 clips, 1–60,000 ms each. Each of 1–64 channels has 2–1,024 strictly increasing keys from zero to duration, with values in [−1, 1]. |
| `checks.json` | 1–64 isolated timeline checks. Each event needs a positive case. Expected clip IDs must match their order at the given time. |
| `head.json` (optional) | 2–16 known labels, one weight row per label, bias and positive score margin. Model and tokenizer SHA-256, pooling, width (1–2,048), L2 normalization and content binding must match. |

ID 以英文字母开头，最长 48 个字符，其余限英文字母、数字、下划线和连字符。文本最长 160 个字符，
限常用汉字（U+4E00–U+9FFF）、英文字母、数字、空格和 `'!?,，。！？、-`。格式只接受白名单字段，
拒绝多余文件、重复键、路径、脚本、插件、网址和可执行表达式。

The uncompressed UTF-8 stream is at most 256 KiB. Every line ends in LF. Line one is
`CUEPACK/1 <sha256-of-manifest-line>`. The manifest adds the ordered `files` array of names,
byte lengths and SHA-256 digests for the payload lines in table order. Line digests exclude LF.
Each JSON record is at most 192 KiB, with sorted keys, depth ≤12, no layout whitespace and decimal
numbers with 1–9 fractional digits, no exponents, no trailing fractional zeros except `.0`.
The reader never extracts files. Compare the whole-file digest against a trusted source separately.

修改词表、规则或曲线后，`bindingSha256` 会改变。它覆盖这三行的规范编码和各自的 LF。
用 `check` 查看新摘要。移除旧头，或在相同内容上重新拟合并核验后再提供匹配的头。
实际游戏应由宿主独立核对编码器与分词器指纹并传给 `Pack.new(binding, encoder)`。
示例 [example-encoder.json](../examples/cuepack/example-encoder.json) 只供单测使用。
合成向量 `[1,0]` 和 `[0,1]` 分别建议 `arrive`、`wait`。向量无效或分差不足时返回空字符串。
建议不会自己触发动作。
