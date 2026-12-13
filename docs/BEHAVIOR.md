# Optional help and wording / 可撤销提示与措辞调制

The four small heads run locally in Godot. They offer an optional UI prompt or cosmetic
values. The host owns visibility, consent, action selection and movement. All examples
are hand-labeled teaching data. No player sessions were sampled.

一次求助预测只允许显示「需要帮忙吗？」。玩家的回答和后续操作由游戏处理。三轴可用于调整已经获准的演出，如动作幅度、语速与站位偏好。数值不代表速度、距离或移动授权。

## Godot 4

每个独立的观察对象使用一个实例。加载随示例提供的模型，插件包里的数据位于 `res://gamecue_examples/behavior.json`，可显式传入路径。导出游戏时把使用的 JSON 加入导出资源。

```gdscript
var heads := preload("res://addons/gamecue_ai/behavior_heads.gd").new()

func _ready() -> void:
    if not heads.load_profile("res://data/behavior.json"):
        push_warning("Optional behavior profile unavailable")

func update_help(observations: Array, now_ms: int, prompt: Control) -> void:
    heads.suggest(observations, now_ms)
    prompt.visible = heads.pending(now_ms)

func decline_help(prompt: Control) -> void:
    heads.cancel()
    prompt.hide()
```

游戏用同一单调毫秒时钟提交最近 3 秒内、按时间排序且可见的观察。例如 `now_ms = 500` 时传入

```json
[
  {"ms":100,"visible":true,"subject":"guest","cue":"need"},
  {"ms":500,"visible":true,"subject":"guest","cue":"look_back"}
]
```

- `suggest(events, now_ms, cooldown_ms = 10000)` 仅在新提示出现时返回真。每次至多 32 条，窗口内至少两条同对象观察。对象 ID 允许 1–64 个 ASCII 字母、数字、点、短横线或下划线。用整数毫秒，Godot 读取 JSON 后需把合法的时间值转换为 `int`。
- 游戏将观察映射为 `need`（遇到困难）、`look_back`（回头）、`pause`（停顿）、`retry`（重试）。`leave`、`resolved` 或 `cancel` 撤销提示。时间倒退、未来记录、窗口中混入其他对象或不可见的新观察也会撤销。丢失视野时可直接调用 `cancel()`。
- `pending(now_ms)` 在显示后 1,800 毫秒内有效。撤销保留冷却，已消费的观察不会再次触发。静默时设置 `silent = true`，继续传入当前时刻以丢弃静默期间的观察。换对象或新会话时清空宿主的窗口并调用 `reset()`，它保留静默设置与已载入的模型。实例仅保留计时和提示状态，不保存原始文本或事件。
- `modulate("慢慢靠近")` 返回 `intensity`、`urgency`（均为 0 到 1）和 `spatialDelta`（−1 到 1，正值偏近，负值偏远）。未加载、无命中、文本超过 160 个 UTF-16 单元或不满足 `Rules.plain` 时返回中性值 0.5、0.5、0。短语匹配可能遗漏否定、引语及反讽。宿主应先判定意图。

## Fit and replay / 本地复算

Python 3.11+，仅需标准库。在仓库根目录运行，最后一行的 `$engine` 指向 Godot 4.8 控制台程序。

```powershell
python tools/gamecue_fit/behavior.py --check
python tests/behavior.py
& $engine --headless --path godot --script res://tests/behavior.gd -- --validation
```

自定义数据请用 UTF-8 CSV（支持 BOM）。保留两个文件的表头、`train` 与 `validation` 两个分组。重复输入会被拒绝。先按会话或玩家分组再切分，避免同一场景的近似片段泄漏到留出集。

- [events.csv](../examples/behavior/events.csv) 的 `events` 是 2–32 个 `毫秒:观察`，以 `|` 分隔，从 0 开始，非递减，最后一个时间不超过 3000。每组都要有 `wantHelp` 为 0 和 1 的标注。
- [phrases.csv](../examples/behavior/phrases.csv) 的 `text` 为短句，三个轴的数值范围与输出相同。英文按 ASCII 词序列匹配，中文按子串匹配。

指定新输出路径，已有文件会被保留。

```powershell
python tools/gamecue_fit/behavior.py --events examples/behavior/events.csv --phrases examples/behavior/phrases.csv --out my-behavior.json
```

求助头对观察种类、相邻转移、结尾、窗口跨度及短于 150 毫秒的突发标记做逻辑回归，按原始得分 ≥ 0.5 提示。另三个头分别使用 11 组措辞特征和 4 个程度与方向交互项做正则化线性回归。训练只读取训练分组做拟合，每个头独立量化到有符号整数 −127 至 127。JSON 保留浮点缩放系数与偏置。复算和 Godot 都使用量化后的权重，三轴输出截取到合法范围。

| 手写示例 | 行为窗口 | 正确提示 / 误提示 / 漏提示 / 正确静默 | 短句 | 三轴平均绝对误差，按上文顺序 |
| --- | ---: | --- | ---: | --- |
| 训练 | 30 | 14 / 0 / 0 / 16 | 44 | 0.018243 / 0.018144 / 0.014907 |
| 留出 | 10 | 4 / 1 / 0 / 5 | 12 | 0.023775 / 0.014000 / 0.032215 |

留出例 `0:need|830:look_back|1330:retry` 标注为自行重试，模型仍提示求助。样本很小且使用相同的词表，结果只检验这组示例及两端实现能否复现。上线前需用目标游戏中经授权的独立样本重新评估误提示、漏提示和各轴误差。
