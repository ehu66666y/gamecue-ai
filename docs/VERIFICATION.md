# Verification record / 验收记录

[Recount the files](TESTING.md#audit) · [离线复算命令](TESTING.zh-CN.md#audit) · [Test a build](TESTING.md#lab) · [从源码验收](TESTING.zh-CN.md#lab)

<a id="evidence-08"></a>

## 0.8 · Partial observation and optional review / 有限感知与按需复核 · 2026-12-15

[Why each test exists](TESTING.md#edge) · [各项测试如何设计](TESTING.zh-CN.md#edge) · [Recount the measurements](EDGE-PACK.md) · [自己复算](EDGE-PACK.zh-CN.md) · [0.8 downloads](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.8.0)

**Rain Shelter and the other games are deliberately simple teaching examples.** Their checks exercise particular contracts. They cannot establish the accuracy of another game's commands or the performance of physical hardware. Most captures are dated December 14 UTC. The release work continued on December 15 in Singapore.

**雨亭等小游戏只用于教学，刻意简化了世界和规则。** 下表列的是接口与交付检查。项目换了词表、观测密度、设备或模型，都要用相应的场景重新验收。原始记录按 UTC 命名，本地验收跨到新加坡时间 12 月 15 日。

| Check / 检查 | Observed / 实测 | Scope / 范围 |
|---|---|---|
| .NET 10 and C# 8 | 52/52 SDK groups, 185 coordinator and 82 perception checks. Unity 2022.3 managed compiler and bundled Mono also ran the shared tests. | [Commands](COMMANDS.md) · [协同](COORDINATION.zh-CN.md) · [感知](PERCEPTION.zh-CN.md) |
| Godot 4.8 | 363 Rain Shelter checks, 192 coordination and 86 catalog checks. Fresh plugin activation, standalone scenes, bridge and both Cuepack actors passed. | [遮挡、权限、中断](LOOKOUT.zh-CN.md) · [Managed example](UNITY_RAIN_SHELTER.md) · Mono 模拟宿主另有 63 项雨亭检查。 |
| Host references and command guards | Godot and .NET agreed on seven fields across 764 cases. A separate command check ran 275 base, 192 strict, 344 discourse cases and 5,180 controls. | [Reference tests](../tests/scene_reference/run.py) · [指令测试](../tests/command_language.py) · Controlled regressions, not independent player data. |
| [WorldCheck](WORLDCHECK.md) | .NET, Godot and Unity Mono each reproduced ten cases and detected both injected withdrawal errors. | [用自己的状态变更复测](WORLDCHECK.zh-CN.md) · Simulated host, no hardware. |
| [Review broker](REVIEW.md) | 347 loopback and synthetic checks. Client transport checks numbered 74 on .NET, 74 on Mono and 88 on Godot. A published local host passed disabled, authenticated, native and replay tests. | [复核接口](REVIEW.zh-CN.md) · No commercial provider credentials or external network used in these tests. |
| [Cross-runtime review](../tests/review_bridge/run.py) | 346 checks across the three runtimes. A real local GGUF ran six requests per native client. Stale, failed and cancelled cases were retained. | [本机推理](LOCAL-REVIEW.zh-CN.md) · The effects were in a test host. They demonstrate authorization checks, not model quality. |
| [Qualification](REVIEW-QUALIFY.md) | 15 scoring and eight recording tests. Ran the two-row example twice against a local GGUF broker. The scorer rejected the small sample as designed. | [换位实测流程](REVIEW-QUALIFY.zh-CN.md) · Only an explicitly enabled recorder can contact a loopback broker. |
| [Unity Windows overlay](NATIVE-REUSE.md) | Rebuilt with current notices, rechecked the pinned 0.7.0 runtime hashes and ran the Mono native suite twice, 23 checks per pass. Seven kit tests passed. | [复用边界](NATIVE-REUSE.zh-CN.md) · Queued and active cancellation can emit backend abort diagnostics. Recovery and stale-client checks passed. No Editor Play or IL2CPP result. |
| [Offline playground](PLAYGROUND.md) | All five scenes in both languages ran in local Edge with zero external requests or browser errors. Bell samples and state transitions were checked. | 本地浏览器交互和音频样本检查，未测物理扬声器。No native inference in this teaching ZIP. |
| [Evidence archive](EDGE-PACK.md) | Six packaging tests, 533 files, 19 offline recounts. Identical builds used fixed ordering, permissions and timestamps. | [逐项追溯](EDGE-PACK.zh-CN.md) · Checksums and recomputation do not imply a passing model. |

### Windows teaching builds / Windows 教学包

[Check the three players](../benchmarks/results/2026-12-14-windows08/players.json) · [Full and Fitted Kit](../benchmarks/results/2026-12-14-windows08/specialists.json) · [Verify downloaded bytes](../benchmarks/windows08/check.py)

- Intent, Review and Review-8T each passed 847 checks in clean Windows x64 extractions. Across five modes and three builds the same scripted command checks ran 240 times with zero wrong actions. These repetitions test packaging, not accuracy on unfamiliar requests. Full passed its six built-in modes. Running an extra external script directly on Full produced no result in 150 seconds. We kept that failure and loaded the same executable with Godot 4.8 `--main-pack` and its 22 bundled libraries. That probe and the Fitted Kit each passed the 363 shelter checks.
- 三个试玩包逐个解压后各通过 847 项检查。合计 240 次指令检查是重复验收，不能算 240 条新口令。Full 内置六种模式直接运行通过。直接给 Full 传入额外脚本时，150 秒内没有返回测试结果。改用同版引擎加载原始 EXE 与 22 个随包库，雨亭检查通过 363 项。Fitted Kit 也通过同样的检查。这些是无窗口测试。
- The five Godot Windows ZIPs use inputs from [ac48192](https://github.com/ehu66666y/gamecue-ai/commit/ac481929aa51c57da97e2b4579115b8f5d550718). The release subsequently fixed a C# review deadline race seen in [Linux CI](https://github.com/ehu66666y/gamecue-ai/actions/runs/49367801934). The original adapter and coordinator bytes stay with the earlier measurements. A transport timeout now closes the job even when the host stopwatch has not yet reached the same millisecond. Sixty fresh processes passed the expanded coordinator tests.
- 五份 Godot Windows 包的输入保留原构建提交。之后修复的 C# 复核超时问题不影响它们。等待已超时，即使宿主秒表暂未跨过同一毫秒，也不能接受后续预览。早期实验保留当时的源码快照，60 个独立进程通过新增回归。

**Limits.** G had 218/256 exact decisions, 124/144 correct requested previews and 32/32 withdrawals. Both hosts made three unwanted proposals. The strict missing-target condition still substituted one object in 112 cases. In a separate set, T, 82 of 120 requested targets were missed. The [reviewer diagnostic](../benchmarks/providers08/README.md) and [order replay](../benchmarks/order08/README.md) did not justify turning review on by default.

**边界。** G 组两个引擎都答对 218/256，正确响应 124/144 次动作请求，撤销识别 32/32，各有 3 次多余预览。严格模式在 112 次指定对象消失后仍有一次误替代。另一个 T 组漏掉 82/120 次动作请求。[复核对照](../benchmarks/providers08/README.zh-CN.md)和[候选换位](../benchmarks/order08/README.zh-CN.md)都不足以支持默认开启复核。未验证手机真机、跨机器局域网、付费云端模型、真实传感器或执行器。

## 0.7 · Release packages / 发布包

- **Windows x64.** [Recorded package checks](../benchmarks/results/2026-12-14-windows-07/summary.json) cover three separately extracted builds, five policies each, both languages and a clean, warm and repaired model cache. The tests ran the headless exported executables and mounted the game packs for 1,407 assertions on known inputs. These are regression checks. Windows model review was exercised separately from the Scene and Grounded paths. No decoder was used for those two policies.
- **Offline browser.** The local WebGL ZIP ran in Edge with networking disabled. Four scenes in English and Chinese loaded without external requests. This path carries game rules and a small habit classifier.
- **Engines.** The Godot 4.8 checks include actual UI inputs, the standalone project and the authenticated loopback bridge. The .NET 10 inspection example and the local command checker also run without an editor. The Unity package is checked with the Unity compiler and Mono. Editor Play, Unity player exports, IL2CPP, mobile hardware and physical robots are unverified.
- **Windows 实测。** 三个版本分别解压，以无界面方式运行，每包各测五种策略和两种语言，另测首次加载、缓存复用与损坏重建。挂载资源后的 1,407 项断言使用预设输入。解码复核另测，Scene 与 Grounded 两种策略的测试没有调用解码器。
- **离线网页与引擎。** Edge 在断网模式下加载四个网页场景的中英文版，无外部请求。Godot 4.8 验证了界面操作、独立项目与带认证的回环桥接。.NET 10 巡检示例和本地命令检查无需编辑器。Unity 的编译器和 Mono 路径有实测，尚未验证编辑器 Play、Unity 导出、IL2CPP、手机或实体机器人。

Use `python benchmarks/player07.py --check` for the archived counts. To verify the three local player ZIPs, add `--downloads DIRECTORY`. To launch an extracted build, see [the player verifier](../tests/verify_player.py). [Text overlap](../benchmarks/OVERLAP07.md) and [source-tree tests](TESTING.md#lab) cover different checks.

<a id="evidence-07"></a>

## 0.7 · Evidence by experiment / 分实验核验 · 2026-12-14

Use the table to find the protocol, recorded inputs and outcomes, and the corresponding figure. The lettered series use separate test sets. Compare two versions on the same rows within a host. A successful `--check` establishes that the evidence can be recounted. Use `--require-targets` on the study script to enforce its criteria. Preserve the study-specific `--archive` digest in the linked commands.

按下表查实验方案、逐次记录和图表。雨夜小屋与跨游戏迁移分别编号。比较两个版本时固定宿主和题集。`--check` 通过说明能从记录复算，实验脚本加 `--require-targets` 才会按门槛判定。上方命令中标有 `--archive` 的实验要保留各自的摘要。

| Study / 实验 | What it checks / 核验内容 | Evidence / 证据 | Figure / 图表 |
| --- | --- | --- | --- |
| [Rain House A](TESTING.md#adaptive) | First planner / 第一版规划器 | [Runs](../benchmarks/results/2026-12-14-adaptive/) | [A](adaptive-results.svg) |
| [Rain House B](TESTING.md#refined) | Remove the learned profile / 移除分类器 | [Runs](../benchmarks/results/2026-12-14-refinement/) | [B](refinement.svg) |
| [Rain House C](TESTING.md#responsive) | Worker wait, repeats and threads / 后台等待、复用与线程 | [Pairs](../benchmarks/results/2026-12-14-responsive/paired.csv) · [Retests](../benchmarks/results/2026-12-14-cadence/) | [C](responsive.svg) |
| [Rain House D](TESTING.md#scope) | Cost of decoding / 解码代价 | [Pairs](../benchmarks/results/2026-12-14-scope/paired.csv) | [D](scope.svg) |
| [Rain House E](TESTING.md#grounded) | Grounding and interrupted actions / 目标与打断 | [Runs](../benchmarks/results/2026-12-14-grounded/) | [E](grounded.svg) |
| [Rain House F](../benchmarks/SCENE07.md) | Grounded versus Scene / 场景策略对照 | [Summary](../benchmarks/results/2026-12-14-scene/summary.json) | [F](scene.svg) |
| [Rain House G](../benchmarks/REVISION07.md) | Revised Scene and interruption C / 修订前后与中断 C 组 | [Summary](../benchmarks/results/2026-12-14-revision/summary.json) | [G](revision.svg) |
| [Rain House H](../benchmarks/FOCUS07.md) | Focus and interruption D / 发布候选与中断 D 组 | [Summary](../benchmarks/results/2026-12-14-focus/summary.json) | [H](focus.svg) |
| [Transfer A](../benchmarks/TRANSFER07.md) | Catalog commands / 更换游戏词表 | [Summary](../benchmarks/results/2026-12-14-transfer/summary.json) | [A](transfer.svg) |
| [Transfer B](../benchmarks/TRANSFER07B.md) | Reader changes on B / B 组新旧版逐句比较 | [Summary](../benchmarks/results/2026-12-14-transfer-b/summary.json) | [B](transfer-b.svg) |
| [Transfer C](../benchmarks/TRANSFER07C.md) | Leave one world out / 每次去掉一个场景重算 | [Summary](../benchmarks/results/2026-12-14-transfer-c/summary.json) | [C](transfer-c.svg) |
| [Scale · first](../benchmarks/SCALE07.md) | Shared claims and batch time / 争用与整批耗时，首轮 | [Summary](../benchmarks/results/2026-12-14-scale/summary.json) | [First](scale.svg) |
| [Scale · final](../benchmarks/SCALE07.md) | Same workload on final sources / 最终版同负载复测 | [Summary](../benchmarks/results/2026-12-14-scale-final/summary.json) | [Final](scale-final.svg) |

**First-pass decisions / 首轮判断**

The launch candidates missed **95% exact** on both H and Transfer C. For H the gate was 304/320 per host. For Transfer C it was 244/256. A wrong preview is an error even if a later guard blocks execution.

H 轮和迁移 C 组的候选版都未达到 **95% 完全正确**。每个宿主分别要求 H 轮至少答对 304/320，迁移 C 组至少答对 244/256。即使执行前能拦住，错误预览仍计错。

| Comparison / 对照 | Godot 4.8 | Unity Mono | Per-host finding / 每端观察 |
| --- | ---: | ---: | --- |
| [Rain House G](TESTING.md#revision) · [中文](TESTING.zh-CN.md#revision) | 274 → 278 / 320 | 272 → 276 / 320 | 6 gained, 2 lost. Wrong previews 8 → 9 / 改对 6，改错 2，错误预览多 1 次 |
| [Rain House H](TESTING.md#focus) · [中文](TESTING.zh-CN.md#focus) | 285 → 292 / 320 | 283 → 290 / 320 | 9 gained, 2 lost. Five wrong targets and three unsolicited previews / 改对 9，改错 2，选错目标 5 次，非动作误预览 3 次 |
| [Transfer A](TESTING.md#transfer-a) · [中文](TESTING.zh-CN.md#transfer-a) | 212 / 256 | 212 / 256 | 114/144 actions found / 动作召回 114/144 |
| [Transfer B](TESTING.md#transfer-b) · [中文](TESTING.zh-CN.md#transfer-b) | 197 → 217 / 256 | 197 → 217 / 256 | 4 false attempts on 112 non-actions / 112 条非动作输入误触发 4 次 |
| [Transfer C](TESTING.md#transfer-c) · [中文](TESTING.zh-CN.md#transfer-c) | 223 → 231 / 256 | 223 → 231 / 256 | 9 gained, 1 lost. Two false previews, one wrong target / 改对 9，改错 1，非动作误预览 2 次，选错目标 1 次 |

**Interruptions and effects / 打断与执行**

- **H and interruption D.** On each host Focus executed 0/320 turns without confirmation. It recognized 62/64 first-turn withdrawals and 93/96 explicit cancellations at each of the pending and active stages, below the 95/96 interruption gate. In 272 interruption trials, zero old tickets were accepted and zero old effects occurred.
- **H 轮与中断 D 组。** 每端 Focus 未确认执行 0/320，首轮撤销识别 62/64。待确认和执行中的明确撤销分别识别 93/96，都没达到每阶段 95/96 的目标。272 次中断试验中，旧凭据获准和旧动作生效均为 0 次。
- **[Scale](TESTING.md#scale).** In both runs each host made exactly one write in each of 24 contested groups. At 128 objects per actor, eight-actor batch P95 changed from 14.605 to 19.525 ms on Godot and 1.343 to 2.317 ms on Unity Mono. Both final times exceed the 2 ms budget. These timings include authorization and simulated effects.
- **[规模实验](TESTING.zh-CN.md#scale)。** 两轮每端的 24 组争用均只写入一次。每人 128 件候选时，八人整批 P95 在 Godot 从 14.605 变为 19.525 毫秒，在 Unity Mono 从 1.343 变为 2.317 毫秒。最终版两端这一档都超过 2 毫秒预算。计时包含权限检查和模拟效果。

**Local replay / 本地回放**

[Run your own file](TESTING.md#local-replay) with [check_commands.py](../scripts/check_commands.py) and its [test suite](../tests/check_commands.py). This uses .NET 10 or Godot 4.8. The two-world example has eleven teaching turns. [Regression tests](TESTING.md#command-tests) replay 275 standard and 192 strict-reference rows in both object orders. Replays add no new independent observations.

[用自己的文件回放](TESTING.zh-CN.md#local-replay)可选择 .NET 10 或 Godot 4.8。两个场景、11 句输入只用于教学。[回归测试](TESTING.zh-CN.md#command-tests)把 275 条常规用例和 192 条严格指代用例各按物件原序、倒序回放，两种顺序不能重复计为独立样本。

**Scope / 范围**

Rain House F–H, Transfer and Scale use Godot 4.8 headless and the Unity 2022.3 managed Mono environment. Transfer ends at the preview decision. Scale checks effects through a counted callback. The [shared development tests](TESTING.md#command-tests) exercise known cases. The teaching examples cannot establish player behavior, rendered performance or reliability in an external project. Use [project-specific acceptance](TESTING.md#acceptance) before deployment. [Inspection](../examples/inspection/README.md) checks host receipts in memory. Comparing two advisory policies in a new simulator remains [a proposed evaluation](TESTING.md#advisory).

雨夜小屋 F 至 H 轮、迁移与规模实验使用 Godot 4.8 无界面模式和 Unity 2022.3 自带的 Mono 托管环境。迁移实验只测到预览，规模实验用回调计数核查效果，[共用开发用例](TESTING.zh-CN.md#command-tests)用于回归。教学示例无法推算外部应用的真人体验、渲染帧率和可靠性。接入前请做[项目验收](TESTING.zh-CN.md#acceptance)。[巡检示例](../examples/inspection/README.zh-CN.md)已在内存仿真里核查回执。新仿真器中[两种建议策略对照](TESTING.zh-CN.md#advisory)属于后续方案。


## 0.7 development · Fourth build / 第四轮 · 2026-12-14

- **Unity 2022.3.62f2c1 on Windows x64.** The Unity compiler built the SDK, scene components, editor panel, Harbor and editor test. Mono ran the managed checks and 71 scoped checks. In a separate host using Unity's 64-bit embedded Mono, 23 checks exercised the [native bridge](../native/unity_binding.cpp) with local BGE and Qwen, including cancellation, recovery and disposal. One final run took 3,208 ms to open, 9 ms to select the price intent and 180 ms for the generated ferry reply. These are single observations. The editor stopped before importing the test project because no valid license was available. Play, Player, IL2CPP and mobile remain unverified.
- **Godot 4.8.** 140 scope checks, 94 adaptive checks, 65 Studio checks and 278 scoped session checks passed. After fresh extraction, Intent 4T and Review 4T/8T passed 69 standard, 69 responsive and 71 scoped checks per ZIP. The three exports have matching digests for 51 compiled scripts and 21 data files. The [320-input study](SCOPE.md) used four threads. See [raw rows](../benchmarks/results/2026-12-14-scope/). No quality gate has been relaxed.
- **Unity 实测边界**。五个程序集编译通过。Mono 跑过 71 项指令检查和一套托管回归。另用 Unity 自带的 64 位嵌入式 Mono 跑过 23 项真实模型与原生桥检查。末次加载 3,208 毫秒，船费意图选择 9 毫秒，生成「船票两文钱。」180 毫秒。单次记录无法代表稳定延迟。编辑器因许可在导入前退出。尚未验证 Play、导出游戏、IL2CPP 或手机。
- **Godot 实测边界**。单 BGE 四线程和完整双模型四、八线程三个 Windows 压缩包逐个解压，每档通过 209 项检查。三档中的 51 个编译脚本和 21 份数据摘要一致。[第四轮新题](SCOPE.md#中文)单独以四线程测量，准确率目标仍未达到。

## 0.7 development · Third build / 第三轮 · 2026-12-14

- Windows x64, Godot 4.8 headless. The clean store project passed 75 checks. The session tests passed 179 standard and 278 experimental checks. The latter include the former. Studio passed 65 checks. The in-game trace test includes a mode change and stale-click rejection.
- Local Windows Review exports with four and eight CPU threads passed the model-backed room checks in both modes. The packaged model manifests differ only in thread count. The same 49 compiled scripts and 21 runtime data files were compared in both exports.
- [Third study](RESPONSIVE.md) covers 320 new synthetic cases. The two-phrase repetition test and post-disclosure thread comparison answer separate performance questions. No mobile or rendered-frame claim follows from these runs.

Windows x64 上用 Godot 4.8 无头验证。商店包空项目通过 75 项，标准会话 179 项，实验会话 278 项（包含前者），Studio 65 项。4、8 线程 Windows Review 成品都跑过标准和实验模式的真实模型检查，两份包内的 49 个编译脚本与 21 份运行数据一致。详见[新题与延迟](RESPONSIVE.md#中文)。本轮未测手机或实际渲染帧率。

## [0.6.1](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.6.1) · 2026-12-14

- Windows x64, Godot 4.8 stable. The store archive passed **74** checks in a fresh project with graphical replay. The 68 headless checks are a subset. The existing scene and bridge suite passed. The two isolated cue pack runs checked 543 and 544 assertions.
- In the [habit scene](https://github.com/ehu66666y/gamecue-ai/tree/v0.6.1/examples/habits), three fixed pairs yielded scores of **2.692, −1.527 and −1.387** against a 0.50 cutoff. Only the first offered help. Both language runs compare the exposed decision to the uninstrumented classifier. Tests cover veto, occlusion, prompt expiry, cooldown, interruption and reset. Scores are decision values. Three deterministic inputs cannot estimate accuracy.
- [Offline browser test](https://github.com/ehu66666y/gamecue-ai/blob/v0.6.1/tests/playground.py) ran the packaged HTML from disk in headless Microsoft Edge with software WebGL support, offline mode and request logging. Four scenes × two languages loaded with no external request or console error. The test clicks the umbrella and help controls and compares fixed UI regions. The native Godot tests separately assert state. No browser speed claim follows from this test.
- .NET Release passed 50/50 groups. Python integration passed 15/15. The charts use the original v0.6.0 observations. No new Windows inference build, mobile hardware, commercial game integration or physical robot was tested in this release.

在 Windows x64 的 Godot 4.8 空工程里，商店包通过 74 项图形检查，包含 68 项无头检查。浏览器包实测四个场景各两种语言，离线运行期间未向外发出请求。三组模拟行为的得分用于确认模型和宿主的判断过程，不能用来估算真实玩家准确率。本版没有重测 Windows 大模型、手机、商业游戏或实体机器人。

## [0.6.0](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.6.0) · Release / 正式版 · 2026-12-13

- .NET Release built without warnings or errors. All 50 groups passed. Unity 2022.3 managed compilation and Mono checks passed. Unity Editor play mode could not run because the local editor reported no valid license. No physical phone tests.
- Godot 4.8 ran the bilingual UI, 237 existing checks, 230 interaction checks and 52 new [companion checks](../godot/tests/companions.gd). The latter include 100 concurrent claimants processed on the game thread and one verified handoff.
- Windows Full, Fitted Kit and Review passed fresh extraction tests. Review used the Chinese BGE encoder and Qwen2.5-0.5B Q4_K_M. Its isolated verifier reported 1,435 ms on first load, 1,222 ms on cache reuse and 1,318 ms after intentional model-cache damage. These are startup observations from one sequence.
- Additional Godot checks passed for the session and saves (52), navigation (57 per physics backend), learned help and modifiers (42), and the crowd (19). Isolated projects ran 543 and 544 cue pack assertions, including malformed inputs. The two gameplay archives and editable kit were re-exported after a leaked popup during early scene changes was fixed.
- [110 句独立口语测试](SESSION.md)首轮 79/110，早期适配器同题 42/110，误提议一次，未确认执行零次。三档的 1,980 条观测可复算。另有[百人实机帧时间](CROWD.md)、[行为数据](BEHAVIOR.md)和[导航适用范围](NAVIGATION.md)。常规 CI 对记录做复算，未重跑 Windows 图形与模型。
- [新题首测](../benchmarks/TURNS.md)严格命中 29/32。修正后同题 32/32。仅凭预写逻辑为 24/32。无附加权重时仍可回答预设早餐问题和处理明确指代。参见[接入](COMPANIONS.md)。

## [0.5.0 · Release / 正式版](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.5.0) · 2026-12-13

Eight packages use the code at [eaecb7c](https://github.com/ehu66666y/gamecue-ai/commit/eaecb7ca0f3f95633820cbf909f5fcff28e67c7b). The source archive adds only release documentation. 8 个验收包对应上述代码，独立源码包只另含三份文档的发布更新。

- 49 managed test groups, 15 process tests, five bundle tests, seven fit tests, six motion tests, three draft tests and nine reference packaging tests passed. The .NET build had no warnings. Unity 2022.3 compilation and the existing Mono smoke suite passed. The new Unity scene component has not been tested in Editor play mode.
- Godot 4.8 passed 237 existing project and bridge checks including the return link, 230 [interaction checks](../benchmarks/CABIN.md) and a separate bilingual UI scenario. The 21-step save and obstruction replay produced identical logs across two runs.
- Fresh extractions of both Windows bundles exercised the local BGE shortlist using “给我拿件雨具” and “Hand me some rainwear”. The original ferry, first launch, cached launch, repair and blank-project tests passed. Those two model phrases were used during development.
- [第二组语句](../benchmarks/cabin-followup.json)的新口令命中 28/32。两次误建议、两次遗漏。Windows 玩家包使用 CPU。未验证手机或主机性能。2D 小屋演示受阻和交付，尚未验证大型关卡导航、跨进程存档事务或真实设备。

## [0.4.0 · Release / 正式版](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.4.0) · 2026-12-13

- .NET Release build had no warnings or errors. 48 managed test groups, 15 integration tests and five bundle tests passed. Unity 2022.3 compilation and Mono managed checks passed. Unity Editor play mode was not exercised.
- Godot 4.8 headless passed 236 checks across eight groups. Separately, the [night replay](../benchmarks/SPECIALISTS.md#runtime-follow-up--运行时复测) checked 72 recorded suggestions. A locked door retained its identity. The demo rechecks access at confirmation.
- Python checks passed for fitting (7), motion (6), Windows CPU limits (3) and reference packaging (8). The transfer protocol still verifies 33 frozen inputs. [Resource data](../benchmarks/RESOURCES.md) includes failures.
- Windows x64 Full and Fitted Kit passed fresh extraction checks with local BGE encoders. The player tested bilingual requests, same-vector fallback, blocked inn, manual movement and recorded gestures. The kit ran in a blank project and the included scene.

8 个发行包对应 [5b9075e](https://github.com/ehu66666y/gamecue-ai/commit/5b9075ef0401485e34d3fa152642602ed081dd3a) 的代码。源码包仅增加三份文档的发布说明，验收数据均来自开发机。玩家端 CPU 推理，显卡仅用于开发期训练。尚未验收手机、Unity 编辑器实玩、真实机器人或开放环境交互。现有示范动作数据为人工构造的曲线。[三版规划与十二项架构评审](INTERACTION-ROADMAP.md)中的后续功能均待验证。

## [0.3.0 · Release / 正式版](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.3.0) · 2026-12-13

The three Windows x64 ZIPs match the hashes in the [benchmark archive](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.3.0/GameCueAI-benchmarks-0.3.0.zip). All were tested after fresh extraction. The media contract used deterministic in-process and loopback providers. These tests did not run image or video generation models, a phone build or a Unity editor play session.

以下为本地源码导出结果。三个 Windows ZIP 都在独立临时目录解压实测。媒体只测了进程内和回环适配器，未运行图像或视频生成权重。未实测手机或 Unity 编辑器内移动。

| Check / 检查 | Observed / 结果 |
| --- | --- |
| .NET 10, Python and Unity | 32 managed groups, 15 process integration tests, 5 bundle tests. Unity 2022.3 compiler + Mono verified the SDK and compiled the NavMesh sample. |
| Godot 4.8 | Fresh plugin install, authenticated bridge, character physics, stop before completion, target removal, late callback, English and Chinese UI. |
| Windows offline / 纯离线 | Manual movement and item-name search work. Automatic control chooses stationary fallback. |
| Windows intent / 语义版 | BGE small zh v1.5 Q8_0 returned umbrella, lamp and ticket IDs. A stable-upgrade query had no inventory match. Quest menu, captions, missing material and letter hint matched. |
| Windows generate / 生成版 | Qwen2.5 0.5B Q4_K_M answered the fare question in both languages. Movement and search were capped at intent. Both model builds passed cache reuse and repair. |
| [Stop regression / 停步对照](COMMAND-CHECKS.md) | Current guide, 4 wrong moves without the phrases, 0 with them on 16 known cases. On the 30 later examples, 23 matched, 6 missed movement and 1 triggered an unintended move. [Raw data / 原始记录](https://github.com/ehu66666y/gamecue-ai/tree/main/benchmarks) |

## 0.2.1 · Published / 公开版

**GameCue AI 0.2.1 · 2026-12-13 · Windows x64 · Godot 4.8 stable · llama.cpp b13171, CPU, 4 threads**

The Windows builds were exported and tested from fresh ZIP extractions. Both reference GGUF files ran inside Godot. No separate inference service was started for the player tests. The test harness created disposable data directories. Timings below measure background model preparation after the scene is ready, excluding OS process startup. They describe one run on this development desktop, not a mobile benchmark.

Windows 玩家版已从新解压的 ZIP 实测。两种默认 GGUF 都在游戏进程内运行，玩家验收没有启动独立推理服务。以下为本机一轮结果，时间从测试场景开始等待后台模型到就绪为止，未计入系统启动进程和创建游戏窗口的时间。开发机 CPU 为 AMD Ryzen 9 9950X3D2，实际结果随硬件和磁盘状态变化。

### Windows player builds / 玩家包

| Package / 版本 | ZIP bytes / 字节 | First / 首次准备 | Cached / 再次准备 | Repair / 破坏缓存后 |
| --- | ---: | ---: | ---: | --- |
| `GameCueAI-Windows-0.2.1.zip` | 551,032,045 | 1,401 ms | 1,222 ms | 1,290 ms，生成模型复用，向量模型重新提取 |
| `GameCueAI-Windows-Intent-0.2.1.zip` | 73,446,071 | 97 ms | 83 ms | 158 ms，向量模型重新提取 |
| `GameCueAI-Windows-Offline-0.2.1.zip` | 37,944,966 | 无模型 | 无模型 | 没有模型缓存 |

`tests/verify_player.py` checks the selected tier, output, semantic route, extracted file count, SHA-256 after repair and cache reuse. Generated text is sampled and may differ on another run. The game itself does not run this test or log player questions during normal play.

- 新解压的完整版第一次启动自动提取两个模型。第二次均为 `cached`。在临时测试目录内破坏向量文件开头的四个字节、保持总长度不变，第三次启动时校验发现损坏，重新提取后文件摘要一致。
- 真实问答样本为「渡一次船要多少钱？」→「两文。」和 “How much is the fare?” → “The fare is two coins.”。强制 `intent` 后两种语言都命中 `fare`，强制 `offline` 后使用各语言包的保底台词。
- 中文语义样本中「我想赶最早的船」「票价多少？」「我想住店」分别命中 `time`、`fare`、`inn`。「今天下雨吗？」没有命中。英文问价与示例标签一致，其他英文改写和跨语言召回率没有做统计评测。
- 0.2.0 另测了同目录模式与图形进程，0.2.1 保留相同的推理实现。对同目录完整版的临时副本移除生成模型，自动转到 `intent`。两份权重均缺失时状态显示失败，仍可用 `offline` 回答。该模式不会复制权重到缓存。
- 另外启动了非 headless 的 Windows 图形版，生成了两份缓存，采样时游戏进程拥有的 TCP 端点与子进程均为 0，正常退出码为 0。这是一次运行采样，未做全程网络抓包。README 的两张图片来自实际 Godot 示例场景。

### Developer checks / 开发检查

| Area / 项目 | What passed / 已验证 |
| --- | --- |
| .NET 10 / .NET Standard 2.1 | Release 构建 0 警告、0 错误，22 组测试通过。包括可换后端、语言字段、清单与文件摘要检查、路径限制、取消、并发、超时和降级 |
| CLI / HTTP | 11 项集成测试通过。使用隔离回环测试服务验证协议、认证、限制、计时和故障情形 |
| Godot | 63 项检查通过，另有新工程自动加载检查。覆盖按钮、语言切换、非法内容校验、取消、未连接服务与认证桥接。桥接用测试后端，真实 GGUF 由上方导出游戏单独验证 |
| Python | 5 项打包测试通过，包括分块复制、替代格式、失败不发布半成品、中英文事件一致性，以及 Apache-2.0 原文与 LSM 署名的一致性 |
| OpenAPI | 以 JSON Schema 2020-12 校验 5 个示例包与 6 份真实中英文回复 |
| Godot ZIP | 插件包在空工程自动注册并读取两份内容包。独立示例 ZIP 重新导入后 29 项本地检查通过 |
| Unity 2022.3 | 使用配套 C# 编译器编译核心、Harbor 示例及编辑器检查代码。Mono 验证预写、调度、超时和意图匹配。未运行需要有效许可的 Unity Editor 场景或 LLMUnity 原生推理 |

### Limits / 未验证范围

These limits describe **0.2.1**. Its Godot Windows player ran native inference. Mobile and other desktop players, Unity native inference, broader multilingual results, long-session power use, code signing and store distribution were unverified at that point. The later 0.7 fourth-build record above covers a separate native bridge in Unity's embedded Mono. Check [GitHub Actions](https://github.com/ehu66666y/gamecue-ai/actions/workflows/ci.yml) for the results of a specific CI revision.

本节记录的是 **0.2.1 当时的范围**。Godot Windows 玩家包已运行原生推理。手机和其他桌面平台的玩家包、Unity 原生推理、大规模多语言评测、长时功耗、代码签名和商店发行在当时尚未验证。上方 0.7 第四轮另测了 Unity 内嵌 Mono 下的原生桥。本地复核与远端 CI 分开记录。复测参见[构建步骤](../CONTRIBUTING.md)和[玩家包导出步骤](BUNDLING.md)。
