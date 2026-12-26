# 更新记录

## 1.0.0 · 2026-12-26

[Release and downloads](https://github.com/ehu66666y/gamecue-ai/releases/tag/v1.0.0) · [Measurements](v1/release/README.md) · [实测与限制](v1/release/README.zh-CN.md)

- Change a target, switch operations, revisit a prior preview or cancel without reusing the old confirmation. Recheck capabilities and current scene identity before the host commits.
- Inspect local model changes before rebuilding vectors and calibrated heads. Add optional background gesture review, memory of witnessed events and two offline Windows editions of The Third Chime.
- Ship Godot and Unity packages, portable and Windows developer kits, three integration skills and a separate evidence archive. Fix local story workers running from Unicode directories.
- Replaying two previously seen sets yielded 1,388/1,408 matches per host, 224/224 cancellations, no wrong previews and no unintended simulated writes. Some P95 readings exceeded 1 ms. No new blind trial was run for this release.

1.0.0 提供中文和英文开发手册、引擎接入、按需换模、连续改口与撤销、可选的手势记忆和两版《第三声铃》。两批旧题复测 98.58%，部分环境的 P95 超过目标。上线前请用自己的场景和权限策略验收。

## 0.9.7 · 2026-12-22

[Release and downloads](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.9.7) · [English verification](next/release/README.md) · [中文验收记录](next/release/README.zh-CN.md)

- Ship the [developer kit](next/README.md), Windows offline player, Godot add-on and example, Unity package, and downloadable test evidence. The 0.8 SDK remains available separately.
- Revoke the previous suggestion when the speaker changes their mind. A new target requires a current match. Conflicting pronouns and near-tied horizontal positions keep the action unconfirmed.
- Support scene vocabulary preparation, model reuse checks, partial observations, optional gesture memory, and offline ranking of suggestions for developer review.
- The original reader matched 656 of 704 unseen inputs. After repair this release matched 676 of those same inputs, including 112 of 112 withdrawals. It missed 26 requests and produced no wrong suggestions in this replay. Keep player confirmation and host checks enabled.

- 发布[开发工具包](next/README.zh-CN.md)、Windows 离线试玩、Godot 插件与独立示例、Unity 安装包和测试数据。0.8 兼容组件单独提供。
- 改口后撤销旧提议，替换目标须重新核验。代词指向冲突或两个物体的横坐标过于接近时保留追问。
- 支持提前登记场景词表、检查模型复用、局部感知、手势记忆，以及供开发者离线复核的提议排序。
- 原始盲测答对 656/704。修订后复测同一批输入，答对 676/704，识别 112/112 次撤销。仍有 26 次请求漏判，未观察到错误提议。请保留玩家确认和宿主核验。

## 1.0 Developer Preview 17 · 2026-12-18 · Source preview

The reader now distinguishes actions the player reserves for themselves, checks the final clause for a withdrawal or delay and prepares a scene glossary on request. Across 5,184 constructed endings it caught all 4,032 withdrawals and issued no preview for 1,152 delays. With 128 visible items, P95 measured 0.5457 ms on .NET, 3.6640 ms on Godot and 0.4740 ms on Unity Mono.

[Eight new scenes](next/TESTING.md) · 656/704 correct (93.18%) with 111/112 withdrawals recognized. Two corrections retained the old action or item. This preview did not qualify for release. Preview 16 matched 654 of the same inputs. The optional [review queue](next/Developer/review/README.md) found both wrong pairs among 36 of 355 recorded suggestions. It has no control over the actor.

角色会区分玩家要亲自做的事，并检查句尾的撤销和延迟条件。开发者可提前登记场景词表。5,184 条组合测试中识别 4,032 次撤销，1,152 条延迟请求均未触发动作提议。128 件可见物体时，.NET、Godot 和 Unity Mono 的 P95 分别为 0.5457、3.6640、0.4740 毫秒。

[八个新场景](next/TESTING.zh-CN.md) · 656/704（93.18%），识别 111/112 次撤销。两次改口后仍建议原动作或原目标，未通过正式版验收。预览 16 同题答对 654 条。按[离线工具](next/Developer/review/README.zh-CN.md)的排序检查 355 条提议中的 36 条，找到了两处错误。工具只供开发期复核。

## 1.0 Developer Preview 16 · 2026-12-18 · Source preview

A complete new command can follow a quotation. A question about cost, a revoked instruction or an unmet condition cannot authorize the action. The relative reference adapter again resolves requests measured from another object. [Replay 4,476 known cases](next/intent/README.md) across 16 schedules. With 128 visible items the measured P95 values were 0.3640 ms on .NET, 2.2970 ms on Godot and 0.4181 ms on Unity Mono.

[Eight new scenes](next/history/preview16.md) · 639/704 correct (90.77%), including 109/112 withdrawals. Five unsafe proposals block promotion. Preview 15 scored 639/704 on the same inputs. [Engine packages](next/engines/README.md) include a Godot add-on, a standalone Godot example and one Unity tarball with optional samples. Both engine packages include an optional [predictor for partial observations](next/Developer/latent/README.md). Tests inject timeouts at four decision points and verify that a withdrawal cannot leave a pending action behind.

[4,476 个开发用例](next/intent/README.zh-CN.md)在 16 种时序下复测。重点检查转述后接新命令、询价、撤销整组动作和未满足的前提。恢复以另一物体为参照的相对位置请求。128 件可见物体时，.NET、Godot 和 Unity Mono 的 P95 分别为 0.3640、2.2970、0.4181 毫秒。

[八个新场景](next/history/preview16.zh-CN.md) · 639/704（90.77%），识别 109/112 次撤销。5 次错误提议，未通过正式版验收。预览 15 同题答对 639 条。[引擎安装包](next/engines/README.zh-CN.md)提供 Godot 插件、独立示例和附带可选示例的 Unity 包。两个引擎包都附带可选的[有限观测预测器](next/Developer/latent/README.zh-CN.md)。在四个判断环节主动触发超时，检查撤销后有没有遗留待执行动作。

## 1.0 Developer Preview 15 · 2026-12-18 · Source preview

An interrupted verb can still refer to a named object. A change of owner, a question about suitability or a past action can invalidate that reading. [Replay 3,734 known cases](next/intent/README.md) across 16 schedules. With 128 visible items the measured P95 values were 0.3107 ms on .NET, 2.0540 ms on Godot and 0.3144 ms on Unity Mono.

[Eight new scenes](next/history/preview15.md) · 637/704 correct (90.48%), with 111/112 withdrawals recognized. Eight unsafe proposals block promotion. Preview 14 scored 634/704 on the same inputs. [Engine packages](next/engines/README.md) include a Godot add-on, a standalone Godot example and one Unity tarball with optional samples. Their desk tests cover a hidden rack, withdrawal after reservation, replacement and duplicate settlement.

[3,734 个开发用例](next/intent/README.zh-CN.md)在 16 种时序下复测。重点检查口令中被物体名隔开的动作、物主改变、追问用途和对已完成事件的描述。128 件可见物体时，.NET、Godot 和 Unity Mono 的 P95 分别为 0.3107、2.0540、0.3144 毫秒。

[八个新场景](next/history/preview15.zh-CN.md) · 637/704（90.48%），识别 111/112 次撤销。8 个错误提议阻止了正式发布。预览 14 同题答对 634 条。[引擎安装包](next/engines/README.zh-CN.md)提供 Godot 插件、独立示例和附带可选示例的 Unity 包。两端物料台都要在物体不可见、预留后撤回、实例被替换或收到重复提交时阻止错误写入。

## 1.0 Developer Preview 14 · 2026-12-18 · Source preview

Keep the current question live only while the actor can still observe the same situation. A timeout leaves the player free to choose manually. Test [2,524 known lines](next/intent/README.md) across 16 event schedules, including reported instructions, amendments, two viewpoints and leading negatives. With 128 visible items the recorded P95 values were 0.2753 ms on .NET, 1.5650 ms on Godot and 0.2978 ms on Unity Mono.

[Eight unseen scenes](next/history/preview14.md) · 637/704 exact decisions (90.48%), including 110/112 withdrawals. Four wrong proposals block stable release. Preview 13 scored 637/704 on the same inputs. In a separate [gesture experiment](next/gesture/README.md), a curator with explicit traits gestured on three of six lines. The unprofiled actor never gestured. Both dropped the interrupted seventh cue.

模型超时仍可手选，角色观察到的现场变化后旧菜单失效。新增回忆、改口、两人视角和否定客套话检查。[2,524 条开发用例](next/intent/README.zh-CN.md)按 16 种时序回放。可见物体增至 128 件时，.NET、Godot 和 Unity Mono 的 P95 分别为 0.2753、1.5650、0.2978 毫秒。

[八个新场景](next/history/preview14.zh-CN.md) · 637/704（90.48%），识别 110/112 次撤销。4 个错误提议足以阻止正式发布。预览 13 同题答对 637 条。[馆员对照](next/gesture/README.zh-CN.md)单独检查剧情与动作。设定性格后六句里有三句做出小动作，对照角色始终静止。第七句被打断后，两边都没有演出旧动作。

## 1.0 Developer Preview 13 · 2026-12-18 · Source preview

[Try the parts tutorial](next/Developer/parts/README.md) to distinguish a cabinet from its handle. Replay 1,592 dialogue checks or [test an optional reference hint](next/advice/README.md) without giving the reviewer any write authority. With 128 perceived objects, P95 was 0.2942 ms on .NET, 3.1090 ms on Godot and 0.3169 ms on Unity Mono.

On [eight unseen scenes](next/history/preview13.md) Preview 13 matched 680/704 decisions against Preview 12's 679 on the same inputs. All 112 withdrawals were recognized. Two past events became unwanted proposals. Blind approval would have committed both. The stable release remains on hold.

[部件教程](next/Developer/parts/README.zh-CN.md)展示如何区分柜子和柜子拉手。可以重放 1,592 条对话检查，或[给指代菜单加一条可选提示](next/advice/README.zh-CN.md)。复核模型不能执行动作。候选增至 128 件时，.NET、Godot、Unity Mono 的 P95 分别为 0.2942、3.1090、0.3169 毫秒。

在[八个新场景](next/history/preview13.zh-CN.md)中，预览 13 答对 680/704，预览 12 同题答对 679 条。全部 112 次撤销均被识别。两句回忆被误当成指令，宿主若一律批准就会误执行两次。暂不发布稳定版。

## 1.0 Developer Preview 12 · 2026-12-18 · Source preview

[Run the 731 dialogue checks](next/intent/README.md) or [inspect a five-file model swap](next/Developer/checks/GATE.md). The reader separates speakers and objects, handles split verbs and rechecks a revised selection. A binary control task can fit an active choice against a fallback. Lantern Lane distinguishes displayed gestures from poses calculated without a window.

On [eight new scenes](next/history/preview12.md) Preview 12 matched 669/704 decisions and caught 111/112 withdrawals. Preview 11 matched 670/704 on the same inputs. Both made six wrong proposals. All six opening P95s for Preview 12 were below 1 ms. Keep player confirmation. This build did not meet the stable release criteria.

[运行 731 条对话检查](next/intent/README.zh-CN.md)或[查看五份编码器的切换记录](next/Developer/checks/GATE.zh-CN.md)。本轮区分说话者和受话者，识别分开的动词，复查改口后的选择。动作任务可以只设一个可执行选项和一个回退选项。《灯下拾遗》区分真正画出来的动作和无画面模拟。

在[八个新场景](next/history/preview12.zh-CN.md)中，预览 12 命中 669/704，识别 111/112 次撤销。预览 11 在同一批题上命中 670/704。两版都有 6 次错误提议。新版六组首句 P95 均低于 1 毫秒，仍未通过正式版验收，请保留玩家确认。

## 1.0 Developer Preview 11 · 2026-12-18 · Source preview

The [integration guide](next/README.md) now starts with a runnable correction and undo. A catalog probe generates positive, revoked and missing-object cases for your own rooms. An optional C# and Godot example compares predictions with observations available to the actor. The adapter now keeps recipe inputs apart and checks Third Chime sources while staging a story model.

[Preview 10](next/history/preview10.md) matched 676/704 first attempts. On [eight different scenes](next/history/preview11.md), Previews 10 and 11 each matched 577/704. Preview 11 caught 109/112 withdrawals. It issued two unwanted proposals and seven wrong pairs. All six opening P95 measurements came in below 1 ms. The accuracy and safety criteria remain unmet. Keep player confirmation mandatory.

[新版接入指南](next/README.zh-CN.md)可直接试改口和撤销。开发者能用关卡清单生成权限撤回、目标缺席等检查。新增 C# 和 Godot 灯塔示例，比较角色可见范围内的预测与实际观测。换模型流程隔离训练与验证输入，在准备剧情模型时核验「第三声铃」的脚本和素材。

[预览 10](next/history/preview10.zh-CN.md)首次答对 676/704。在[另外八个场景](next/history/preview11.zh-CN.md)里，预览 10 和 11 均答对 577/704。预览 11 识别 109/112 次撤销，出现 2 次未请求的动作提议和 7 次动作或目标错配。六组首句 P95 均低于 1 毫秒。准确率和安全性仍未达标，请保留玩家确认。

## 1.0 Developer Preview 9 · 2026-12-18 · Source preview

[接入开发包](next/README.zh-CN.md) · [盲测与失败案例](next/TESTING.zh-CN.md)

- 可以从公开源码构建开发包，试用中英文改口、指代与撤销。新增 24 段对话的快速检查和剧情工作进程校验工具。宿主保留确认和最终执行权。
- 八个新场景共 670/704 条符合预期，撤销 111/112，出现两次误建议。预览 8 在同一批输入上的结果相同。预览 9 首句 P95 在六组对照中有五组变短。仍未达到正式发布标准。稳定版和提前测试版下载保持原样。

[Build the development kit](next/README.md) · [Transfer results and misses](next/TESTING.md)

- Build from the repository, try 24 bilingual conversations and bind sample projects to a verified local story worker. Review and execution stay with the host.
- Eight new scenes yielded 670/704 exact decisions, 111/112 withdrawals and two unsolicited previews. Preview 8 gave the same answers. Opening P95 fell in five of six comparisons. This source preview missed the release criteria. Existing stable and test downloads are unchanged.

## [0.9.5](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.9.5) · 2026-12-15 · Pre-release

**0.9.5 仅为 1.0 的提前测试版，后续会发布更完善的 1.0 正式版。** 稳定渠道仍为 0.8.0。

- [测试接入](preview/README.zh-CN.md)包含离线试玩、Godot 和 C# 示例、角色手势记忆、改口与撤销、按模型和数据变更复用缓存。
- [测试记录](preview/TESTING.zh-CN.md)公开了 704 条新场景口令中判断正确的 650 条，以及错误建议与漏撤销。测试时请保留宿主确认。

**0.9.5 is an early test of 1.0 only. A more complete 1.0 release will follow.** Stable packages remain at 0.8.0.

- [Try the preview](preview/README.md) with an offline player, Godot and C# samples, gesture memory, corrections, cancellation and selective reuse when swapping models.
- [Read the results](preview/TESTING.md) for the 650/704 exact decisions, incorrect suggestion and missed withdrawal. Keep confirmation enabled.

## [0.8.0](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.8.0) · 2026-12-15

### What can a character actually observe?

- Try [Rain Shelter in Godot](docs/LOOKOUT.md), [Unity Studio](docs/UNITY_RAIN_SHELTER.md) or the [offline playground](docs/PLAYGROUND.md). These are deliberately simple teaching scenes. Hand your own host a partial view, let a cue expire, replace the object and check the effect count.
- [Perception](docs/PERCEPTION.md) separates current sight, anonymous cues and fading memory. Optional catalog preparation saves repeated work for stable public data. A [scene reference](docs/SCENE-REFERENCE.md) can contribute a bounded vote without reading the whole world.
- [Coordinate](docs/COORDINATION.md) independent evidence and optional review. The separate, disabled-by-default broker supports local GGUF, private endpoints and hosted APIs. The [Skill](skills/gamecue-review/SKILL.md) and [qualification tools](docs/REVIEW-QUALIFY.md) cover source identity, consent, cost, target order and harmful corrections. A model never confirms a proposal.
- A C# review timeout now permanently closes the job, even if the simulation is paused or the transport expires before the host stopwatch.
- [WorldCheck](docs/WORLDCHECK.md) distinguishes an incorrect prediction from a world change. [Worker deadlines](docs/TIMEOUTS.md) expose busy and late work. The new [Edge Study](docs/EDGE-PACK.md) includes raw measurements and 19 offline checks. The previous benchmark download remains separate.
- [Fresh synthetic commands](docs/TESTING.md#edge) scored 218/256 versus 221/256 for 0.7 on the same panel. Withdrawals improved from 30 to 32 of 32. Unwanted previews fell from six to three, but correct requested actions fell from 130 to 124 of 144. The 95% goal was missed. Heavy dynamic batches still exceeded a frame. See the [verification record](docs/VERIFICATION.md#evidence-08) before enabling a new path.

### 角色此刻究竟看得见什么？

- [Godot](docs/LOOKOUT.zh-CN.md)、[Unity Studio](docs/UNITY_RAIN_SHELTER.zh-CN.md) 和[离线网页](docs/PLAYGROUND.md)都能体验雨亭。所有游戏示例都为教学而简化。换到自己的项目后，试试限制视野、让消息过期、替换同名物体，再核对实际写入次数。
- [感知接口](docs/PERCEPTION.zh-CN.md)区分当前目视、匿名线索和逐渐失效的记忆。可选登记表减少对稳定描述的重复处理。[场景指代](docs/SCENE-REFERENCE.zh-CN.md)只用公开属性和空间关系提供一票。
- [协调器](docs/COORDINATION.zh-CN.md)整合独立证据，按需请求复核。独立服务默认关闭，支持本机 GGUF、局域网和兼容的托管 API。[复核 Skill](skills/gamecue-review/SKILL.md) 和[评测工具](docs/REVIEW-QUALIFY.zh-CN.md)覆盖来源、授权、费用、候选位置和有害纠错。模型不能代为确认。
- 修复 C# 复核超时后仍可能接受迟到建议的问题。模拟暂停或传输先超时时，同一请求也不能重新生效。
- [WorldCheck](docs/WORLDCHECK.zh-CN.md)把建议有误和实际动错分开统计。[后台超时](docs/TIMEOUTS.zh-CN.md)能区分繁忙和迟到。[专项实验包](docs/EDGE-PACK.zh-CN.md)包含原始记录和 19 项离线复算，往期基准包独立保留。
- [新一批模拟表达](docs/TESTING.zh-CN.md#edge)中，本版答对 218/256，同题 0.7 答对 221/256。撤销从 30/32 升至 32/32，多余预览从 6 次降至 3 次。正确响应的动作请求从 130/144 降至 124/144，未达 95% 目标。高密度动态数据仍会超出帧预算。接入前请查[验收记录](docs/VERIFICATION.md#evidence-08)。

## [0.7.0](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.7.0) · 2026-12-14

### Connect your own world

- Register verbs, local names and changing object instances in [LiveCommands](docs/COMMANDS.md) for Godot and C#. Bind confirmation to the preview the player actually saw. Strict reference mode asks before substituting an unusable object. Old tickets lose authority on new input, replacement and reload.
- Replay a private catalog in [one or both runtimes](docs/PLAYTEST.md). The [inspection simulation](examples/inspection/README.md) shows a second use outside games. The teaching scenes demonstrate a protocol, without providing a robot controller.
- The [held-out four-setting test](benchmarks/TRANSFER07C.md) reached 231/256 on both hosts. Of 132 action proposals, 129 were right. [Rain House H](benchmarks/FOCUS07.md) reached 292/320 in Godot and 290/320 in Mono. The 95% overall target remains open. Inspect [all results and methods](docs/TESTING.md), including the eight-actor frame budget misses.
- The release includes an offline WebGL playground, three Windows player builds, a Unity native starter kit, SDK and tools, agent skills and a separate evidence download. The [capability map](docs/REQUIREMENTS.md) separates the working interfaces, examples, experiments and roadmap.

### 用自己的角色和物体接入

- Godot 和 C# 共用[动作接口约定](docs/COMMANDS.zh-CN.md)。用自己的动词和局部物件处理改口和指代。严格指代可以避免把暂时不可用的目标换成另一个物体。新输入、物件换代和读档会使旧确认失效。
- 增加[私有语句回放](docs/PLAYTEST.zh-CN.md)、[仓储巡检仿真](examples/inspection/README.zh-CN.md)、Unity 带模型开发套件、离线网页试玩、三个 Windows 玩家版和独立的实测数据包。游戏和巡检均为简化的教学示例。
- 四个陌生场景两端均命中 231/256，132 次动作建议中有 129 次正确。H 组分别命中 292/320 和 290/320，均未达到整体 95% 的目标。另见[测试设计与完整结果](docs/TESTING.zh-CN.md)和[逐项能力与限制](docs/REQUIREMENTS.zh-CN.md)。

### Engineering history / 本版开发记录

- [Unity Studio](packages/com.lsm.gameai/README.md) creates a test room with a companion, preview, stop and host-verified confirmation. Compare two policies, replay local snapshots or check local model files. A separate Windows x64 kit bundles a C ABI bridge and offline models.
- Add an optional third Godot policy for corrections, withdrawals and relative distance. [Fourth comparison](docs/SCOPE.md) records 320 fresh synthetic replies across nine runs. Include a smaller BGE-only Windows option. Retain the two earlier repeat captures and add a third.
- Unity 可一键创建同伴测试场景，检查距离、预览、停止、确认和物理条件。新增 Windows x64 离线开发套件。Godot 增加分句判断、第四轮对照和单 BGE 轻量试玩包。

- Compare two input policies on the same scene in GameCue Studio. Rain House defaults to standard phrasing. Switching to the experimental policy revokes pending previews. F8 records the selected policy.
- Reuse accepted review evidence for identical requests under the same live context, model and prompt for up to 30 seconds. Every request gets a fresh ticket, deadline and confirmation check. Changed, disputed or stale results cannot authorize a transfer.
- [Third paired study](docs/RESPONSIVE.md) with 320 previously unseen synthetic follow-ups, including 64 effort and control cases. The full configuration gained 20 correct responses and lost 11. It missed 10 of 64 withdrawals. The study separates model review, immediate return, prompt KV reuse and exact repetition.

- [Second paired study](docs/REFINEMENT.md) with 320 new prompts. Resolve exclusions and revised requests against the live scene. The optional [speech classifier](docs/TURN-MODEL.md) can flag history and withdrawals. It cannot authorize an action. The updated adapter missed 11 of 64 cancellations.

- [Adaptive session](docs/ADAPTIVE.md) for Godot. Resolve corrections against live objects, recheck revisions and distances, and request bounded secondary evidence for indirect references. Keep explicit confirmation.
- [GameCue Studio](docs/STUDIO.md) inspects local traces, compares settings and exports unapproved regression drafts. Rain House exports the current line and context only on request.
- [Experimental distillation and profile selection](docs/ADAPTIVE-FIT.md) with measured validation results and seven agent skills.
- Replay [1,024 synthetic turns](benchmarks/holdout07/README.md) against each session in three tiers. The model-equipped candidate missed 43 cancellations and produced 19 wrong previews. Release accuracy targets remain open.
- Reuse test loopback connections and report per-reason fallback counts in CLI diagnostics. A single failed cue still blocks the entire draft.

## [0.6.1](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.6.1) · 2026-12-14

- Try Morning Rain from an empty Godot 4.8 project. The store-format add-on includes the F6 scene and both languages.
- Inspect an int8 help score in Rain at Pier 7. Switch between a tilt of the umbrella, a nod and a glance. Interrupt a pose, obstruct the view or occupy the companion's hands.
- Open the offline WebGL playground, reproduce the 110-turn comparison, or use the bilingual press kit and [Discussions](https://github.com/ehu66666y/gamecue-ai/discussions). The Windows builds with models and the measurement records remain on v0.6.0.

新增空工程可用的《渡口晨雨》与角色习惯示例。用同一组事件观察偏伞、点头和眼神的差别，检查视线遮挡、双手正忙和打断。发布离线浏览器试玩、中英文素材及 110 句实验复盘。带模型的 Windows 版本和原始实验沿用 0.6.0。

## [0.6.0](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.6.0) · 2026-12-13

- Keep a live choice while answering unrelated questions. Add host-local dialogue APIs and distance selection in C# and Godot.
- Add interruptible delivery, model-assisted interpretation of indirect spatial requests and optional native KV prefix reuse.
- Add a bounded actor journal, F6/F9 save and restore, an optional help predictor, three compact language modifiers, a reusable 3D navigation check, data-only cue packs and a playable hundred-character market.
- Publish [110 sealed follow-ups](docs/SESSION.md), an independent scorer, CPU and frame traces and separate [English](README.md) and [Chinese](README.zh-CN.md) guides. The [integration Skill](skills/gamecue-integrate/SKILL.md) covers the first offline scene.
- 新增亲历记忆与存读档、可选行为提示、措辞调制、3D 导航边界检查、纯数据技能包和百人雨市。110 条独立编写的模拟口语命中 79 条，保留全部错例。图像、视频保持默认关闭。
- 新增 42 条开发用例、32 条后续用例、缓存对照、1/2/4 逻辑处理器回放和三种 Windows 本地包。详见[验收边界](docs/FEATURE-AUDIT.md)。

## [0.5.0](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.5.0) · 2026-12-13

- Add dynamic references, per-actor observations, exclusive claims and verified effects in Godot and C#. Fixed dialogue and action tables remain available.
- Play Rain House offline or replay a trace headlessly. The game checks inventory, collision and stove state independently of language labels.
- 雨夜小屋支持指物、澄清、确认、取消、运行中失败与读档失效。提供 72 条待审核的语言草稿生成示例和两批中英文实测，保留原始错误。详见[接入指南](docs/INTERACTIONS.md)。

## [0.4.0](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.4.0) · 2026-12-13

- Train int8 task heads on frozen embeddings, compare compatible GGUF quantizations and export an offline Godot kit. Hosts can also supply vectors or 1–5 independent async C# generators.
- Separate authored answers from action proposals. The guide now waits for manual confirmation. Measure harmful reviews, false positives, misses and callback deadlines.
- 同一套流程支持不同编码器、外部向量和按场景训练。新增 Harness 批量调用、Agent Skill、帧预算测试和固定模型验收协议。参考模型原始权重保留在本机。

- Fit shared movement curves from CSV. Godot and Unity can play clips, layer small offsets or receive events with their own timing. Added a closed-inn check at preview and confirmation.
- 自动复核不能再用同一向量把停步改成移动。增加原生运行时限、角色反应与动作导入、CPU 配额和 CUDA 训练记录，以及带权重的 Windows 参考包和可编辑 Godot 工程。动态物体与执行回执仍在评审。

## [0.3.0](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.3.0) · 2026-12-13

- NPC control with a game-owned action table, revision checks, immediate stop phrases and bilingual regression cases. 角色控制加入允许动作表、过期检查、停步词和中英文发版测试。
- Ranked search for visible items, quests and journal entries, with literal fallback. 背包、任务和日志支持向量检索及关键词保底。
- Godot Guide and Bag modes, Unity NavMesh example and seven localized event samples. 渡口新增带路和行囊，另有 Unity 导航组件与七组双语事件。
- Optional image and video adapters with independent cancellation, deadlines and authored assets. 图像与短视频接口使用独立并发槽和预置素材，不含生成模型。
- New v1 bridge routes, CLI commands, OpenAPI schemas and an on-device use case guide. 新增本机接口、工具命令、协议和 72 项端侧应用清单。
- Separate [benchmark archive](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.3.0/GameCueAI-benchmarks-0.3.0.zip) with offline charts, measurements, failure cases and the chart builder. 独立附加包收录离线图表、实测数据、失败样例和重绘脚本。

## 0.2.1 · 2026-12-13

- LSM 选择 Apache-2.0 作为 GameCue AI 原创代码、示例和文档的许可。附上完整 LICENSE 和 NOTICE，保留作者与 AI 辅助声明。
- 更新 Godot、Unity、.NET、OpenAPI 和 Windows 玩家包的许可信息。原有模型与运行库继续使用各自许可。0.2.0 及更早版本的历史归档保持原样。

## 0.2.0 · 2026-12-13

- 项目改名为 GameCue AI，保留 `LSM.GameAI` 命名空间、Unity 包 ID 和 v1 接口。作者 LSM，部分开发使用 AI 辅助。此版本发布时保留全部权利。
- 新增 Godot 插件、中英双语《北湾渡口》、Windows x64 原生 CPU 适配器、内嵌或同目录模型导出与缓存修复测试。
- 默认按生成、语义匹配、预写内容逐级选择。增加事件语言、审核台词路由、实际档位、降级原因，以及 C# 随包模型接口。
- 增加开发包、双语 README、选型对标、许可差异和验证记录。权重、原生运行库和玩家包不进 Git。

## 0.1.0 · 2026-12-13

首个本地版本，由 LSM 制作，部分工作使用 AI 辅助。

- 统一对话、事件短句、提示、摘要、候选动作、意图匹配和自定义文本事件。
- 支持无模型运行、C# 进程内适配，以及本机 Chat Completions 和 Embeddings 服务。
- 引入超时、取消、单实例限流、迟到结果丢弃、候选 ID 校验和低置信度回退。
- 提供内容包校验、离线预生成草稿、响应时间统计、Unity 包、Godot 和 Python 调用示例。
- 提供零第三方包依赖的测试、GitHub Actions 检查与本地打包脚本。
