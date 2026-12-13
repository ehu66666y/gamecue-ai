# Rain Market / 北湾雨市

**GameCue AI 0.6 · 100 pedestrians, four awnings, one spare umbrella · 13 December 2026**

![One hundred pedestrians caught by rain, in the middle of a real Godot replay / 百人雨市实机回放，第 84 帧](../benchmarks/results/2026-12-13-crowd/crowd.png)

Ring a bell on either side of the street. People who can hear it turn briefly. As rain starts, some open their own umbrellas. Those near the spare compete for it. Everyone else walks toward a free place under an awning. The red umbrella marks the successful claimant.

试着在街道两侧敲铃。能听见的行人会短暂转头。落雨时，有伞的人原地撑伞。附近的行人争用一把备用伞，其他人走向仍有空位的屋檐。红伞标出了领取者。

## Try it / 试玩

Open [crowd.tscn](../godot/demo/crowd.tscn) in Godot or run from the repository root. Replace `$engine` with your Godot 4.8 executable path. Use `--en` for English.

在 Godot 中打开场景，或从仓库根目录运行。将 `$engine` 设为本机 Godot 4.8 程序路径。中文用 `--zh`。

```powershell
& $engine --path godot res://demo/crowd.tscn -- --zh
```

| Control / 操作 | Effect / 效果 |
| --- | --- |
| Left click / 左键 | Ring at the pointer. 在点击处敲铃。 |
| Right click / 右键 | Stop the nearest pedestrian within 28 pixels. 停住点击处 28 像素内最近的人。 |
| Space / 空格 | Start rain early. 提前落雨。 |
| Tab | Replay with a broadcast, individual events or four staggered groups. 切换广播、独立事件、四批错峰并重演。 |
| Esc · R | Stop everyone · Reset. 全体停步 · 重新开始。 |
| L · Home | Switch language · Return to the cabin in the main project. 切换语言 · 在完整工程中回屋。 |

## What runs on each tick / 每个时钟如何处理

The [simulation](../godot/addons/gamecue_ai/crowd.gd) is a scene-owned `RefCounted`. [The scenario](../godot/demo/crowd_scenario.gd) supplies positions and numeric cues. [The scene](../godot/demo/crowd.gd) draws the resulting positions. There is no prompt, model, bridge, microphone or language input on this path. All changes run on the main thread. An actor is a simulated point in a clear courtyard. Paths may cross. This example does not include dynamic collision avoidance, a navigation mesh or skeletal animation.

模拟、场景输入和绘制分开实现。主线程直接消费结构化事件，不调用语言模型、网络桥或麦克风。角色按固定步长在空旷庭院移动，可以交叉穿行。此处未测动态避碰、导航网格、骨骼动画或多人联网同步。

1. **Perception / 感知** — Each cue has a positive, globally increasing sequence, kind, source, radius, strength, birth tick, lifetime and optional recipient. At most 256 cues enter one tick. Duplicate or out-of-order sequences are ignored. A rain signal above the local threshold triggers a response. A bell uses relative signal strength after squared-distance attenuation, divided by the actor’s noise floor. Rain adds 0.15 to that floor. Across the acoustic divider at x = 500, sound strength is multiplied by 0.22. A ratio below one is masked. Only a left/right direction and expiry enter the pending reaction.
2. **Arbitration / 仲裁** — Stopping takes effect immediately. A new rain task takes priority over a glance. A bell cannot interrupt the route. One glance lasts 24 ticks with a 45-tick cooldown. A bounded update budget can defer decisions by actor ID with a rotating cursor. Expired cues do not start movement.
3. **Contention / 争用** — One in nine actors brings an umbrella. Within 192 pixels, the closest eligible bidder this tick wins the spare, with the lower actor ID breaking a tie. The others reserve the nearest awning with space, one slot per pedestrian. Staggered dispatch can change who gets the spare because a claim is already held when later bidders arrive.
4. **Arrival / 结果** — The winner must reach the spare while still holding the reservation. Only then does the scene record the single pickup. Stopping the winner releases an uncollected reservation. Withdrawing the spare redirects a pending winner to shelter. Pickup happens synchronously in the movement step. This scene owns its own reservations and delivery counter, separate from the [cabin interaction ledger](COMPANIONS.md).

每条事件带递增序号、类型、来源、范围、强度、起始时钟、有效期和可选接收者。每步最多接收 256 条。铃声按距离衰减，跨越街心隔音带后强度乘 0.22。雨天噪底增加 0.15。信噪比低于 1 时听不见，高于阈值只保留左右方向和时效。数值是场景参数，没有换算成物理分贝。

停步立即生效，避雨优先于转头，行进中不会被铃声叫走。一次转头持续 24 个时钟，冷却 45 个时钟。限额不足时轮转处理，过期请求作废。同一时钟内，192 像素范围内最近的人先取得备用伞预约，等距时按较小角色编号裁决。到达后才记一次领取，途中取消会释放预约。撤掉伞后，原预约者改去屋檐。错峰可能改变赢家，先到的一批可以提前取得预约。雨市使用本场景独立的预约和领取计数。

## Measurements / 实测

[Raw simulation / 模拟原始记录](../benchmarks/results/2026-12-13-crowd/crowd.jsonl) · [Rendered frames / 图形帧](../benchmarks/results/2026-12-13-crowd/frames.json) · [Summary / 复算结果](../benchmarks/results/2026-12-13-crowd/summary.json) · [Runner / 回放程序](../benchmarks/crowd.py) · [Behavior checks / 行为测试](../godot/tests/crowd.gd)

Windows 11 x64, Ryzen 9 9950X3D2, RTX 5090, Godot 4.8 stable, no applied CPU cap. All tests used an isolated project with only the crowd scripts. The headless probe simulates 60 ticks per second without sleeping. Each row has four warm-up launches and 100 measured launches with deterministic position jitter. Each launch starts with a newly created crowd outside the timer. Timed work includes creating inputs, sensing, choosing a behavior, allocating targets and taking the first movement step. No rendering or scene setup enters this timer.

每档预热 4 次，正式记录 100 次，初始位置按固定序列轻微变化。无界面测试按每秒 60 步的逻辑推进，不等待真实帧。计时从构造事件到完成第一步移动，包含感知、选择、分配与争用，不含角色初始化及绘制。未给 CPU 额外限速。

**Shared** broadcasts one rain cue. **Individual** creates one independently addressed cue per actor with a local position and strength. Both modes run perception and behavior for every actor. **Staggered** spreads those addressed cues over four updates, or one for the single-person control. The launch column sums the work of these updates, excluding pauses. Peak tick is the P95 of each launch’s slowest update. Selection covers only the arbitration stage. Percentiles use nearest rank. Times below are **microseconds**.

广播只构造一条降雨事件。独立模式给每个人各建一条带局部位置与强度的定向事件。两种方式都逐人处理感知和行为。错峰将定向事件分四批，单人对照只需一步。整批耗时是各步脚本工作的总和，不含等待间隔。最忙步取每批中最慢一步再算 P95。选择列仅含行为仲裁。百分位按最近秩计算。下表单位为**微秒**。

| Actors 人数 | Input 输入 | Select P95 选择 | Batch P95 整批 | Batch P99 | Batch max | Peak tick P95 最忙步 | Arrival tick 全员完成 |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Shared 广播 | 1 | 5 | 5 | 7 | 5 | 22 |
| 1 | Individual 独立 | 1 | 5 | 7 | 7 | 5 | 22 |
| 1 | Staggered 错峰 | 1 | 6 | 7 | 7 | 6 | 22 |
| 32 | Shared 广播 | 18 | 62 | 70 | 72 | 62 | 124 |
| 32 | Individual 独立 | 21 | 109 | 144 | 146 | 109 | 124 |
| 32 | Staggered 错峰 | 34 | 144 | 154 | 181 | 43 | 128 |
| 100 | Shared 广播 | 50 | 175 | 186 | 189 | 175 | 142 |
| 100 | Individual 独立 | 50 | 306 | 315 | 339 | 306 | 142 |
| 100 | Staggered 错峰 | 85 | 380 | 436 | 449 | 105 | 156 |
| 256 | Shared 广播 | 115 | 405 | 463 | 491 | 405 | 135 |
| 256 | Individual 独立 | 114 | 761 | 874 | 946 | 761 | 135 |
| 256 | Staggered 错峰 | 273 | 1,087 | 1,309 | 1,312 | 318 | 160 |

Each row also includes **one separate 420-tick replay** through arrival with three bells during the rain. All 12 finished with one pickup, zero duplicate shelter slots, zero deferred updates and zero unfinished actors. At 100 actors, 88 reached shelter and 12 opened umbrellas. The simultaneous modes gave actor 29 the spare after 31 other bids. The staggered run gave it to actor 28 after seven competing bids. Only the separate behavior tests force deferral, expiry and cancellation.

每行另录一次 420 步完整移动，雨中敲铃三次。12 场均只领走一把伞，未发生重复占位、延期处理或未完成任务。百人场景 88 人到檐下，12 人开伞。同步模式由 29 号领取，另有 31 人让位。错峰时由 28 号领取，另有 7 人让位。预算延迟、过期和中断另有强制触发的行为测试。

### Rendered replay / 图形回放

The OpenGL 3.3 compatibility run used a 1000 × 600 Windows window positioned off the desktop, VSync disabled, 60 FPS cap, 15 warm-up frames and 240 recorded frames. One simulation tick ran per rendered frame. Two bell events preceded the shared rain event on tick 55. Its update cost **234 μs**. There were 55 glances, 55 repeats suppressed by cooldown and 90 masked observations. Mean frame rate was **60.003 FPS**. The picture above comes from a separate run, so image readback is outside the timing.

图形测试用独立的 OpenGL 3.3 窗口，位于桌面外，分辨率 1000 × 600，关闭垂直同步，上限 60 FPS。预热 15 帧后记录 240 帧，每帧一步。先响两次铃，第 55 步广播降雨，该次更新 **234 微秒**。共触发 55 次转头，冷却抑制 55 次，掩蔽 90 次。实测平均 **60.003 FPS**。截图来自独立运行，不影响计时。

| Milliseconds 毫秒 | Median 中位数 | P95 | P99 | Max 峰值 |
| --- | ---: | ---: | ---: | ---: |
| Update script 行为更新 | 0.035 | 0.071 | 0.103 | 0.234 |
| Canvas draw calls 绘制指令 | 3.019 | 3.603 | 3.725 | 4.087 |
| Process start → post draw 至绘制回调 | 8.062 | 9.465 | 9.831 | 10.413 |
| Frame start interval 完整帧间隔 | 16.666 | 16.725 | 16.784 | 16.825 |

These intervals overlap. Post-draw timing is a host callback measurement, with no GPU completion fence. Frame intervals include pacing. The sub-millisecond result applies to these structured, non-text CPU decisions and first steps on this desktop. Character collisions, path planning, text interpretation, model inference and other game systems require their own measurements.

以上区间相互重叠。绘制回调记录主机时间，没有使用 GPU 完成栅栏。完整帧间隔含帧率控制。百人低于 1 毫秒的结论限于本机这组结构化事件的 CPU 决策与首步移动。碰撞、寻路、文本理解、模型推理及其他游戏系统要单独实测。

## Verify / 复核

Use Python 3.11+ from the repository root. The first command verifies the archived data and checksums offline. The next command exercises the 19 headless checks. The last creates fresh measurements in a new directory on Windows. It uses a disposable project under `.artifacts/crowd06` with isolated application data.

在仓库根目录运行。第一条只用 Python 3.11 以上版本离线复算，第二条跑 19 项无界面行为检查，第三条在 Windows 重新采集到新目录。临时工程和应用数据隔离在 `.artifacts/crowd06`。

```powershell
python benchmarks/crowd.py --check
python benchmarks/crowd.py --engine $engine --test
python benchmarks/crowd.py --engine $engine --out .artifacts/crowd06/my-run
python benchmarks/crowd.py --check .artifacts/crowd06/my-run
```
