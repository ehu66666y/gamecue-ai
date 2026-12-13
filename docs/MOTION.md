# Reactions and motion / 角色反应与动作

**[Godot example](../godot/demo/guide.gd) · [Unity receiver](../packages/com.lsm.gameai/Samples~/Harbor/HarborMotion.cs) · [Editable rules](../godot/data/edge/personality.json) · [Local fitting](../tools/gamecue_fit/motion.py)**

Open **Guide** in the fitted ferry demo. Click **Style** to replay the greeting. Reserved Lin glances after a blink. Warm Lin leans in and nods. Recorded Lin plays a curve reconstructed from three sample takes. Type a direction to preview a destination. Lin's glance can change while his feet stay planted. Only a new button press starts walking.

在渡口选择**带路**，点上方**反应**切换风格。克制的小林眨眼后才打量来客，亲切的小林会稍稍前倾、点头。选择示范曲线可重播导入的动作。输入去码头的口令时，小林可以先看一眼，脚步仍然停在原地。需要玩家点击按钮才会出发。

Try `GameCueAI.exe -- --inn-closed` to keep the inn in the vocabulary while its door is locked. The game checks the target again when the player presses the button. It never sends Lin to the pier as a substitute.

运行 `GameCueAI.exe -- --inn-closed` 可模拟客栈落锁。小林听懂后会说明为什么去不了。关门发生在预览之后，游戏也会在玩家点击时重新检查。

## Pick the parts you need / 模块按需选用

| Your game already has… | Use | 游戏自己掌握的部分 |
| --- | --- | --- |
| A behavior tree, utility AI, dialogue system or model | Send an approved event with a tag, e.g. `thought.route` and `pier`. No model is required. | 游戏定义事件含义、角色状态、权限和来源 |
| An animation graph or clip player | Subscribe to `MotionTimeline` or the Godot `due` signal. IDs can name your own authored events. | 只接收事件，自定重播、混合、表情、音效或相机响应 |
| A character rig | Optionally use `MicroMotionMixer` to sample a small layer on the game clock. | 选择哪些通道作用于骨骼或形变，决定幅度、坐标系、优先级 |
| Demonstration data | Compile CSV takes to a `MotionClipLibrary`. Sample any named channel at any fractional millisecond. | 直接驱动现成动画、叠加或替换，节奏、增益、循环、过渡由开发者决定 |
| A simulator | Forward the allowlisted event and revision to a simulation-only receiver. | 模拟端按自己的时钟和能力接收，物理控制与安全检查留在设备侧 |

There is no mandatory character database, save file or background learner. Share one catalog across a crowd, instantiate a timeline only for actors in focus, or bypass both the mixer and timeline. The sample's `thought.route` means that the game has a current route suggestion. It is a tag from the host. No internal model reasoning is needed. A developer can derive tags such as `familiar`, `busy` and `tired` from gameplay history and discard them after a scene or keep them in the game's own save.

不要求每个 NPC 单独训练、保存习惯或叠加偏移。可以全城共享一个动作库，只给玩家附近的角色启用时间线。事件可以来自任务状态、环境感知、对话选择或本地分类器。要做长期变化，由游戏自行累计有意义的经历并提供标签。例如多次见面后加上 `familiar`，赶路时加上 `busy`，规则可自动转为简短回应。框架不会擅自保存玩家对话。

## An event with two beats / 一个事件分两拍

```json
{
  "eventId": "encounter.traveler",
  "require": ["familiar"],
  "exclude": ["busy"],
  "repeat": "replay",
  "cooldownMs": 120,
  "beats": [
    {"intentId": "face.soft_smile", "delayMs": 0},
    {"intentId": "voice.greeting", "delayMs": 230}
  ]
}
```

The first matching rule wins. Conditions match exact case-sensitive tags. A rule still cooling down rejects the trigger. Each accepted batch contains 1–8 beats. The local queue holds 32 beats and rejects an entire batch on overflow. The four repeat choices govern **pending** beats. Your downstream player owns clips already running.

| `repeat` | A second event arrives | 重复触发 |
| --- | --- | --- |
| `replace` | Replace pending beats from this event only. Default. | 仅替换同一事件尚未派发的部分 |
| `queue` | Start after the last scheduled beat plus 1 ms, or now if later. | 从同事件最后一个待发时间之后排队，不等待动画结束 |
| `ignore` | Ignore while any beat from this event is pending. | 同事件仍有待发项时拒绝 |
| `replay` | Schedule another copy from the current time. | 立即另开一轮，原定时项保留 |

Godot can drive any game-owned callback. Attach this to a Node after copying the addon. Replace the printed ID with a lookup in your own clip table. Advance the clock on the main thread. Use your own simulation clock if pauses should freeze reactions.

```gdscript
extends Node

var timeline := preload("res://addons/gamecue_ai/motion_timeline.gd").new()
var revision := 1

func _ready() -> void:
    var beats := [{"intentId": "face.soft_smile", "delayMs": 0},
                  {"intentId": "voice.greeting", "delayMs": 230}]
    var rules := [{"eventId": "encounter.traveler", "require": ["familiar"],
                   "exclude": ["busy"], "repeat": "replay", "cooldownMs": 120, "beats": beats}]
    if not timeline.configure("merchant", revision, rules):
        push_error("Invalid reaction rules")
        return
    timeline.due.connect(func(cue): print(cue.intentId))
    timeline.trigger("encounter.traveler", ["familiar"], revision, Time.get_ticks_msec())

func _process(_delta: float) -> void:
    timeline.tick(Time.get_ticks_msec())
```

Use `timeline.reset(revision + 1)` and update your revision when interrupting a scene. Queued work and cooldowns are cleared. Keep the clock monotonic. A catch-up tick dispatches at most 32 events, in due-time order. Each cue records the **scheduled** timestamp, so the consumer can drop stale audio or skip to the correct point in a clip.

Godot 在主线程上派发事件。C# 可用 `new MotionTimeline(actorId, revision, rules, onCue)`，再调 `Trigger` 和 `Tick`。切换场景时递增版本并调用 `Reset`。同一帧到期的事件按插入顺序处理。高延迟时回调拿到原定时间，接收方决定跳过、截短还是补播。

## Rig offsets / 叠加层

[The catalog](../godot/data/edge/motion.json) defines five normalized channels. `gaze`, `nod`, `shift` and `breath` accept −1 to +1. `blink` accepts 0 to 1. A cue carries only the actor, revision, sequence, local issue time and intent ID. The game owns the amount, priority and attack, hold and release times. A smoothstep envelope starts at the current offset when a same- or higher-priority intent wins. Other channels continue independently. Sampling uses elapsed time, so multiple frames at the same time give the same pose. Repeated events are explicit.

- In Godot, configure `micro_motion.gd` and use `try_offer` plus `sample_into`. The example routes received IDs through `_on_motion`. Its drawing offsets do not write to movement, velocity or collision.
- In Unity, attach `HarborMotion` to the actor. Assign its head or spine pivots, paired eyes, or an optional facial blend shape. Try `motion.Trigger("encounter", new[] { "friendly" }, motion.Revision)`. For a delayed choice, capture `var cue = motion.Begin()` before asking the model, fill only `cue.intentId` on a non-null ticket and call `motion.TryOffer(cue)` on the main thread. The sample uses real time. For a game clock use the plain C# mixer directly.
- For a custom rig, use the timeline without the five-channel mixer. The `recorded` sample routes `greet` to the clip bank. It needs a generic timeline or a custom receiver. The strict mixer accepts only IDs explicitly present in its own catalog.

角色版本、单调时间、序号和目标由游戏签发。过期、重放、未来时间、错误角色、错误版本、未注册 ID 都会被拒绝。逐帧偏移以当前动画姿势作为基准。切换装备、布娃娃、过场或接管镜头时可直接取消。模拟接收端已经测试，未接真实机器人、传感器或硬件驱动。

## Fit movement data / 导入自己的动作数据

```powershell
python tools/gamecue_fit/motion.py --takes examples/motion/gestures.csv --check examples/motion/check.csv --hz 60 --tolerance 0.015 --out .artifacts/my-clips
```

Use UTF-8 CSV. The first columns are `clip,take,ms`, followed by 1–64 unique developer-defined channels. Every take starts at 0, strictly increases through at most 60,000 ms, and contains at least two samples. Convert all measurements to finite offsets in [−1,1] in a consistent coordinate convention. Export motion-capture or animation data to these columns using your rig tools. Split at semantic landmarks when two takes contain events in different orders. Keep one set of takes for checking.

Each take gets one vote at each phase. The fitter aligns take durations, interpolates onto a shared grid, takes the median per channel and retains keys at the largest residuals until grid error meets tolerance. It outputs `clips.json` and `fit.json`. There is no gradient update, rig inference or direct FBX/BVH import. The grid tolerance does not guarantee accuracy on another take. A short blink can vanish if demonstrations disagree in time.

每一条示范从零毫秒起算，速度可以不同。不同片段须使用统一的通道名称、方向和单位。算法按动作相位对齐，计算每个通道的中位曲线，再保留必要关键帧。要表现明显不同的节奏或情绪，应分成不同的片段。角色尺寸、骨骼限制、足部接触与逆运动学由引擎处理。导入结果可以供多个角色共用，本地 AI 仅需在事件发生时选择允许的片段。

If one short gesture drifts between takes, add `--align-peak blink` to the command above with a fresh output directory. Each take needs one distinct absolute maximum inside the named channel. The importer maps it to the median phase, moving every channel of that take together. Timing on either side stretches. Leave this off for deliberate pauses or repeated peaks. The bundled three takes already line up and gain no accuracy from this option.

三次眨眼分别发生在 220、300、380 毫秒时，直接取中位数会压低眼睑曲线。可用 `--align-peak blink` 将每条示范的所有通道按同一时钟拉伸。仅当每段都有唯一、位于中间的绝对峰值时才启用。[合成错位测试](../tests/motion.py) 中，峰值从不足 0.5 恢复到 1。另一个错峰测试里，眨眼在 300 毫秒，点头在 450 毫秒。项目自带示范原本就对齐，开启后留出误差没有变化。

Godot uses `motion_clips.gd` with `load_pack` and `sample("greet", "nod", elapsed_ms)`. An absent channel or invalid time returns null. Unity can call `new MotionClipLibrary(JsonUtility.FromJson<MotionClipPack>(asset.text))` then `TrySample("greet", "nod", elapsedMs, out float value)`. If a clip should loop, wrap the clock in the host. Blend the endpoints or supply a seamless take.

### Measured example / 实测边界

The [three authored takes](../examples/motion/gestures.csv) are synthetic. A [fourth hand-authored take](../examples/motion/check.csv) was used only for comparison. The 600 ms clip has 23 keys across 3 channels. The eight reference timestamps yielded mean absolute errors of 0.01338 for nod, 0.03425 for blink and 0.00606 for shift. Blink had a maximum error of 0.15638 despite a grid tolerance of 0.015. [Raw measurements](../benchmarks/results/2026-12-13-specialists/motion.json)

| Actors × 3 channels | 1 | 32 | 128 | 512 |
| --- | --- | --- | --- | --- |
| CPU p95 per frame | 0.002 ms | 0.062 ms | 0.244 ms | 0.980 ms |

Godot 4.8 headless on the same Windows desktop, 20 warm-up and 240 measured frames per size. Only the clock arithmetic and three interpolated samples per actor are timed. Model inference, rendering, character controllers, skinning, scene updates and bone writes are excluded. Verify offline with `python benchmarks/motion.py --check`.

这是手写示范的数值拟合和取样计时，没有真人动作捕捉，也没有证明 512 个完整角色能同时流畅渲染。要判断动作是否自然，请用自己角色的动画做对照，单独检查视线、接触点、节拍、过渡与动作被打断的帧。
