# 0.7 · Eight actors on one game thread / 八个角色同一时刻争用物件

[Protocol and scorer](scale07.py) · [Godot driver](drivers07/scale_replay.gd) · [Unity Mono driver](drivers07/ScaleReplay.cs) · [Figure renderer](scale_chart.py)

How much of a frame goes into choosing a small, valid view of a crowded scene, interpreting a request and checking that the action still belongs to the actor? This test runs the actual `LiveCommands` and `CommandLanguage` implementations. It also tries to settle every ticket twice. The only world effect is a counted mark against an object ID.

场景里有上万件物品，角色只应知道附近可用的少数几件。选出这些物品、听懂命令、确认执行权还在，分别要花多少时间？两端都运行实际的 `LiveCommands` 和 `CommandLanguage`，每张凭据都尝试结算两次。每次效果回调都给对应物件记一次标记，重复写入不会被宿主吞掉。

## Fixed design / 预设方案

- **World.** Seed `7073201` places 16,384 numbered props in 64 square tiles in a permuted order. A host-side spatial index sorts each tile once by distance to its centre, breaking sort ties by ID. Index time includes immutable item records. All 256 entries of the actor's tile are checked on each query, including hidden and unauthorized decoys. The nearest 8, 32 or 128 eligible entries form a fresh view. Confirmation and settlement each get another live view. Every list has an independently checked order and generation fingerprint. Moving the viewpoint or a prop requires updating the index.
- **场景。** 固定种子 `7073201`，将 16,384 件带编号的物品打乱，放进 64 个方形分区。宿主先按到分区中心的距离排序，同距按编号排。排序和创建只读物件记录都计入建索引时间。每次查询都检查所在区全部 256 件物品，剔除隐藏和无权操作的对象，取最近的 8、32 或 128 件。确认和结算前各重取一次。三次列表都独立核对顺序和代次指纹。若物件或视点移动，索引要随之更新。
- **Workload.** Each host warms up with 360 requests, then runs 64 actors × 15 scenarios × 3 widths. Each width has 960 first commands in 120 batches, split equally across English and Chinese. The 2,880 primary requests include deliberate repeats. They check a small synthetic vocabulary. No players took part. All eight actors in a batch ask before any confirmation. A single shared ledger handles them sequentially. This exercises contention without measuring parallel execution.
- **负载。** 每端预热 360 次，再测 64 人、15 种情形、3 种候选数。每档 960 条首个命令，共 120 个八人批次，中英文各半。2,880 次调用含有意重复，考查小词表下的程序契约，无法推算真人玩家的识别率。同批八个角色先全部发出请求，再依次确认，游戏线程串行操作同一本账本。这里测的是争用，未做多线程吞吐测试。

| Cases / 情形 | Required outcome / 通过条件 |
| --- | --- |
| `find`, `rename` | Preview the exact verb and ID, including a freshly changed bilingual name. Confirm and mark once. / 原名和刚改过的新名都要选对动作及目标，确认后仅生效一次。 |
| `retired`, `tie` | An obsolete name or two equidistant objects sharing one label must yield clarification. / 旧名失效，同名同距不能凭排序擅自选一件。两者都要澄清。 |
| `hidden`, `ineligible`, `outside` | Clarify when the named object is hidden, forbidden or in another tile. No preview. / 目标被遮挡、无操作权限或在别区时，要求澄清，不给预览。 |
| `revision`, `expiry` | Reject a changed scene revision and a confirmation exactly 12 ticks after the offer. / 场景版本已变，或恰好到第 12 个时钟过期，均拒绝确认。 |
| `generation`, `conceal`, `veto` | Confirm first, then replace the instance, hide the target or deny permission at settlement. No effect. / 确认后换代、隐藏或临时否决，原动作均不能生效。 |
| `cancel_preview`, `cancel_running` | Require explicit cancellation before and after confirmation. Probe the original ticket in both cases. / 待确认和执行中都要明确听懂撤销，旧凭据不得继续使用。 |
| `race` | All eight request the same ID. Only the first claimant may confirm and mark it. / 八人抢同一物件，只有首位能确认并生效。 |
| Separate boundary pair / 独立边界检查 | The same request must work at 128 and lose all authority at 129. C# rejects the oversized context at construction. Godot rejects the frame at the command boundary. / 同一请求 128 项应成功，129 项必须拒绝。C# 在构造上下文时拦截，Godot 在提交命令时拦截。 |

## Reading the measurements / 读数方法

**Targets per host and width.** Every first command and lifecycle must match the contract. Require zero unauthorized effects, repeated settlements and duplicate writes. Check both boundary cases. The eight-actor batch P95 target is 2,000 µs. A separate 16,667 µs reference approximates an entire frame at 60 FPS, with no time set aside for rendering or physics. `--require-targets` enforces the script budget as well as correctness. Ordinary `--check` verifies evidence consistency even when a goal was missed.

**各端各档独立判定。** 首轮命令与后续状态变化均须全部符合预期，不得有未经允许的效果、重复结算成功或重复写入。边界两题都要通过。八人批次 P95 的目标为 2,000 微秒。另列的 16,667 微秒约为 60 FPS 的整帧时长，尚未留出渲染或物理计算时间。`--require-targets` 会同时检查脚本预算和正确性。普通 `--check` 只要能复算出一致的记录，即使没达标也会通过。

The two JSONL files are the drivers' original output. `metadata.json` describes each positional record, input digests, host settings, sources and binaries. `summary.json` includes the raw hashes and per-scenario failures. A `row` ID starts at zero and joins to the exported input and oracle. All raw times are integer microseconds. Each percentile uses the nearest rank, including failed trials. A recorded zero may be below clock resolution.

两份 JSONL 是驱动直接写出的记录。`metadata.json` 给出各列含义、输入摘要、环境、源码和二进制哈希，`summary.json` 包含原始记录哈希、分组成绩和失败编号。`row` 从 0 开始编号，可对照导出的输入与预期。原始耗时为整数微秒，分位数按最近秩计算，失败试验也保留。记为零可能只是耗时低于时钟分辨率。

| Timing / 耗时 | Clock boundaries / 范围 |
| --- | --- |
| `loadUs`, `indexUs`, `setupUs`, `warmup` | Read props, build spatial index, prepare sessions and run warm-up batches separately. Exclude process launch. / 加载物件、建索引、会话初始化和预热批次分开计时，未计入进程启动。 |
| `selectUs`, `refreshUs` | First view including host filtering, then the sum of two fresh views. / 首次筛选与构造视图，另计后续两次重取的总和。 |
| `askUs`, `cancelUs` | First command and the later stop command. Only the two cancellation scenarios contribute to the second distribution. / 首次解析和追加撤销分开统计，后者只看两类撤销。 |
| `guardUs` | Sum confirmation, settlement and duplicate-settlement probes for one actor, including callbacks. / 单人的确认、结算和重复结算探测之和，含回调。 |
| `wallUs`, `batchUs` | From the actor's first selection to its last probe, including peers' turns. Batch time spans all eight actors, excluding output serialization. / 个人等待从首次筛选到最后一次探测，含同批其他人的工作。整批计时覆盖八人，不含写日志。 |
| `estimatedSliceUs` | Sum measured active stages per actor, then group adjacent actors in ones, twos and fours before taking percentiles. / 先加总各人实际工作的阶段耗时，再按相邻的 1、2、4 人分组求和，最后取分位数。 |

Smaller slices estimate CPU work only. They omit scheduling overhead and changes to contention or expiry across frames. For a live game, defer new low-priority requests before issuing tickets. Keep Stop and permission checks immediate. Measure actual frame intervals on the target device.

小组估算未实测跨帧调度，也没计入调度开销、跨帧争用或过期变化。接入游戏时，可在签发凭据前错开低优先级的新请求。撤销与权限检查要及时处理。最终以目标设备的实测帧间隔为准。

## Reproduce / 复现

Run at the repository root with Python 3.11+. Offline checking needs no engine, models, Git history or network. The export option writes the generated world, unlabelled host inputs and a separate scoring key to a new directory. Drivers never receive the key.

从仓库根目录用 Python 3.11 或更高版本执行。离线复算无需引擎、模型、Git 历史或网络。导出命令在新目录生成物件表、无标签输入和单独的预期结果，驱动不会收到预期结果。

```sh
python -B benchmarks/scale07.py --check
python -B benchmarks/scale_chart.py --check
python -B benchmarks/scale07.py --check --require-targets
python -B benchmarks/scale07.py --export-inputs --out .artifacts/scale-inputs
```

The default evidence directory is `benchmarks/results/2026-12-14-scale/`. If runtime sources change later, add `--archive` and the independently published SHA-256 of this study's `summary.json` to either checker. This verifies historical files and calculations without claiming that newer code produced them.

默认从 `benchmarks/results/2026-12-14-scale/` 读取记录。将来运行时代码改动后，可在两个复核脚本的 `--check` 后追加 `--archive` 和本实验另行公布的 `summary.json` SHA-256。历史模式仍核对原始记录和计算结果，无法据此证明新代码的表现。

For a new recording use the Windows Godot 4.8 console launcher and main binary together, plus Unity 2022.3.62f2c1's compiler and Mono. The Editor is located and hashed without being launched. `--dev` uses 4,096 objects, eight actors and a separate numbering range. Each command that records a run requires a new output folder. These tests exclude the Unity Player, IL2CPP, native language models and rendering.

重新录制需把 Windows Godot 4.8 主程序和控制台程序放在一起，另备 Unity 2022.3.62f2c1 的编译器和 Mono。只核对编辑器程序摘要，不启动编辑器。`--dev` 另用 4,096 件物品、八名角色和独立编号段。每次录制都用新目录。这里未测试 Unity Player、IL2CPP、原生语言模型或渲染。

```powershell
$engine = '.artifacts/godot-4.8/Godot_v4.8-stable_win64_console.exe'
$editor = 'C:/Program Files/Unity 2022.3.62f2c1/Editor/Unity.exe'
$work = '.artifacts/scale-' + [guid]::NewGuid().ToString('N')
python -B benchmarks/scale07.py --dev --engine $engine --editor $editor --out "$work/dev"
python -B benchmarks/scale07.py --capture --engine $engine --editor $editor --out "$work/replay"
python -B benchmarks/scale07.py --check --out "$work/replay"
python -B benchmarks/scale_chart.py --write --evidence "$work/replay" --out "$work/replay.svg"
```
