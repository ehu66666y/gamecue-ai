# Three releases for local game interaction / GameCue AI 三版开发路线

**LSM · 2026-12-13 · Design review / 设计评审**

0.4 is the ferry release. The [0.5 release](INTERACTIONS.md) implements observation, dynamic targeting, host receipts, the cabin and test generation. The [0.6 release](COMPANIONS.md) demonstrates asides, relative references, optional travel, interruption and a single shared claim. The sections below retain the wider design goals. The [current verification record](VERIFICATION.md) lists what has run. No physical actuator or real-world deployment is covered.

发行版的实现和限制见[逐项核验](FEATURE-AUDIT.md)，下表保留设计时的目标。优先解决三件事。第一，玩家和开发者能不能相信一次建议。第二，换一张地图，角色能否找对东西、做完它并说清结果。第三，玩家不开口时，角色能否提供帮助又不过度干预。版本号沿用现有 0.x 路线，三个版本可以独立交付。以下设计不改变 0.4 的接口。

## Release sequence / 每版先做什么

| Order | Deliverable / 交付 | Independent 30-second test / 独立试玩 |
| --- | --- | --- |
| **0.4 · Preview and confirm / 可控反应** | Ship local fitting, authored fallback, confirmation, scene checks and reusable motion. | **渡口带路**。切换风格，输入“带我去坐船”。角色先看向目的地，按键才走。随时叫停。客栈落锁时原地说明。 |
| **0.5 · Dynamic interaction / 动态物体与结果回传** | Give an existing object a description and capabilities. Test a new map without fitting again. | **雨夜借伞**。临时生成两把伞，指代不清时先问。选定后锁柜，角色说明受阻，不能擅自改拿另一把。 |
| **0.6 · Companion behavior / 可打断的同伴协作** | Add opt-in assistance and transferable behaviors after one actor works reliably. | **营地送柴**。同伴看到玩家需要帮助，示意后同行，到剧情门前等候。玩家接管即取消。多名同伴同场时，只交付一次。 |

### Cut order / 取舍优先级

| Priority | Why it goes here / 先后关系 | Scope if time is short / 可独立交付范围 |
| --- | --- | --- |
| **1 · 0.4** | Separate an authored reply, a suggestion and an action. 能复测、能拒绝、能停，才有下一版的基准。 | 渡口、小模型特化、手动确认和反应曲线独立交付。 |
| **2 · 0.5** | Define observation, object identity and execution receipts together. 这三项决定缓存、存档和后续模型的输入。 | 一个角色、一个离线小屋、一个无需标注的预览入口。必须能复现目标替换与失败回流。 |
| **3 · 0.5** | Run the same interactions headlessly. 引擎先能判断物理结果，再批量生成边界用例。 | 优先生成确定性回归集。语言草稿审核可放在 0.5 系列后续更新。 |
| **4 · 0.6** | Compare interrupted and confirmed movement, then test one unsolicited hint. 先验证不干扰玩家。 | 核心验收只要求能中断、不过界、不重复交付。自动执行未通过时保留提示模式。 |
| **5 · 0.6** | Reuse data in two games and measure competition over one item. 一套规则跨两张地图跑通后再推广。 | 技能包、短期记忆与多人调度独立开关，分批加入。百人性能、学习式主动推断和连续回归不作为首发依赖。 |

### 0.4 · Finish the existing path / 保持当前版本可交付

1. 固定模型、训练脚本和独立验收输入。保持场景特化、问答与带路分开计分、自动复核拒绝同源翻票、过期回退和手动停止。保留旧的固定目录接口。
2. 分离演出和执行。动作时间轴可以只发事件，也能采样开发者导入的曲线。渡口对原始目标做预览和确认时两次可用性检查。当前版本覆盖行动前受阻，不声称实现完整物理回执。
3. 交付离线玩家包、可编辑工程、接入文档与原始记录。在本机参考配置上复核首测命中、回调和误建议，复跑解压、缓存修复、取消和退化场景。换设备重新设定预算。

**Observed reference.** At 60 FPS with a four-logical-CPU budget and one thread per encoder, [96/104 first calls matched, p95 16.694 ms](../benchmarks/results/2026-12-13-specialists/live/limits.json). The separate 34 ms Auto run matched 67/72 guide requests. Five requests were missed. None of the 32 negatives suggested a move. Zero observed errors in this small set cannot justify unattended execution.

### 0.5 · Build from the host outward / 先把一个角色做对

| Layer | Start after / 依赖 | Exit check / 验收 |
| --- | --- | --- |
| **5A** 观察和身份 | Existing engine input and stable scene IDs | 引擎为每名角色生成有权限看到的观察。跨存档、同名物体重生、目标离场都使旧引用失效。先定义包的动作词表与能力版本。 |
| **5B** 冷启动与动态指代 | 5A | 同一动作能选中新生成的物体。组件声明描述和能力就能预览。候选不明确时追问或放弃。无需为每个实例训练。 |
| **5C** 执行与结果 | 5A + 5B | 明确确认后再执行。预检拒绝、执行中受阻、取消、成功分别回报。重复回调或读档均不重复发放。只记录角色有权获知的事实。 |
| **5D** 离线小屋和测试生成 | 5A–5C | 同一套公开接口跑通小屋与无头回放。自动枚举状态和生成语言测试草稿。留出新地图、新物体和人工口令做独立验收。 |

Preserve the 0.4 contract. The [existing frame cache](../godot/addons/gamecue_ai/frame_policy.gd) omits actor revision to reuse a catalog choice. In the new path reuse only context-independent intent or descriptor features. Never cache a resolved instance as an authorization. Pass immutable snapshots across workers and validate the live scene on the engine thread.

**Proposed data flow / 拟议边界**

```text
Host observation  ->  intent + object reference  ->  proposal or clarification
Host confirmation ->  live check + claim         ->  attempt -> outcome
Host observations <-  visible outcome            ->  reactions / optional history
```

A minimal observation carries a save epoch, actor and revision, tick, observation ID, known object handles with generations, observable tags and optional spatial hints. A proposal binds a goal and reference to that observation. A unique attempt ID links the dispatch and receipt. The host owns permission, physics, save state and the actual effect. A model cannot create a valid receipt.

### 0.6 · Layer on initiative / 先能打断，再让同伴主动

1. **6A** 给 5C 增加可选的承诺窗口和路径边界。先记录“本来会启动”的影子结果，和人工确认对照。进入剧情区、后果未知、无法证明能停下时继续人工确认。
2. **6B** 在 5A 之上接入手柄行为、受限感知和世界事件。先在单个角色上用规则与冷却做提示，再加可关闭的亲历记录。任何主动提议仍走 5C。
3. **6C** 在 5C 的物品占用与幂等回执上增加群体调度。先测多个角色争用同一物体，再扩到 100 人。用两个不同工程验证纯数据包兼容。连续调制和学习式行为预测先做独立实验，不影响基础功能发布。

A later policy may consume events without text. It cannot bypass the same host checks or override player control. If trials show excessive interruption or unreliable stopping, keep only suggestions enabled. No prompt, animation callback or imported pack can grant execution permission.

## Design decisions / 十二项取舍

The sections below group the two sets of suggestions by dependency. They apply to game and simulation adapters. Each release retains its own acceptance scene.

## 1 · Separate the goal from its referent / 把意图和对象拆开

The [0.4 specialist](../godot/addons/gamecue_ai/specialists.gd) compares the actor, stop phrases and full options with its fitted binding. Loosening that check would give a class index a different meaning. Keep this route for fixed dialogue and menus. Add a parallel contract with three decisions.

1. **Speech act and goal.** Distinguish a request, a question, a prohibition and a cancellation. Resolve a small reusable goal such as hand over, with an item constraint and a recipient. The game supplies the supported vocabulary and any allowed sequence of steps.
2. **Reference.** Snapshot relevant objects at input time. Match explicit names, functions, ownership and pointing. Use gaze and distance as weak evidence for words like “that”. No gaze data means no gaze score. Keep the best few plausible candidates and ask when the top two are too close.
3. **Permission and outcome.** Resolve one instance with its generation, recheck live state, claim it if necessary and dispatch only through the host. If the intended one is blocked, keep its identity. An alternative needs new consent. [Unreal Smart Objects](https://dev.epicgames.com/documentation/en-us/unreal-engine/smart-objects-in-unreal-engine---overview) illustrate the difference between discovering an activity and reserving it.

“把那个能挡雨的递给我”包含交付目标、物品用途和接收人。伞能挡雨属于功能，是否可拿属于交互能力，当前由谁持有、柜门是否落锁属于状态。帐篷也能挡雨，但通常不能递交。若玩家明确指向柜内的红伞，不能因另一把蓝伞更近就改送蓝伞。两把伞指向不明时，用高亮或一句短问消歧。视线以输入时的快照为准，执行时重查物体代次和状态。玩家、相机与 NPC 的朝向不能混用。

Cache stable descriptions by language, encoder hash and content revision. Recompute proximity and live flags cheaply on demand. Never reuse a resolved object across spawns or save loads. A new instance of a known capability should need no fitting. New meanings, languages or interaction rules still need content and validation. No per-frame model calls.

## 2 · Let the game decide what is reversible / 依据后果分级

- **Cosmetic.** A glance can play immediately on the [motion timeline](MOTION.md) if it cannot steer, move a collider, reveal a character or fire a script. The presentation can be disabled.
- **Locally reversible.** Opt in per action and area. First run without dispatch and count unwanted starts. Compare manual confirmation with, for example, 200 ms and 450 ms preparation periods on a quiet path. Measure time to visible acknowledgment separately from time to first displacement. A quiet player has not necessarily agreed.
- **Consequential or unknown.** Stay at preview until explicit confirmation, including movement across a quest boundary. No timeout grants permission. A sequence inherits the highest consequence of any step.

玩家按方向键、停止、开始新输入、失焦、打开菜单或切换存档时，先作废待执行请求。提交与取消同一物理帧发生时，取消优先。动画结束信号不拥有行动权。窗口使用游戏的模拟时钟，推理到期使用单调时钟。卡帧、暂停或目标变动后不得补发旧动作。起步前取消要求零位移，起步后停止要量刹停距离，不能承诺撤销已发生的剧情。400–500 毫秒只是实验条件，不能作为全局等待值。

## 3 · Observe the effect / 一次尝试，一张结果回执

Tie the host's result to a save epoch, actor, unique attempt, target generation and simulation tick. Keep progress separate from one terminal result, such as succeeded, blocked, failed or cancelled. Keep a structured reason and observed change. Deduplicate repeats. Ignore stale callbacks and do not reissue on timeout without reconciling state. The host verifies the effect, such as an item in the intended inventory. A timeout leaves the outcome unknown.

Godot can [finish navigation at the last reachable waypoint](https://docs.godotengine.org/en/stable/classes/class_navigationagent3d.html#class-navigationagent3d-signal-navigation-finished) without reaching the destination. [AI2-THOR](https://ai2thor.allenai.org/ithor/documentation/environment-state/) also exposes outcome metadata separately from object observations.

寻路中途被木箱堵住，只有宿主能证明障碍物身份时才说“木箱挡住了”。仅知道没走到，就说“这条路暂时走不通”。失败回执可触发表情和预写反馈。没有新的世界变化，不自动重试同一个失败动作。

Optional history belongs to the save. Start with 16 or 32 observations per actor, adjustable or off. Store IDs, reason, observed state and time, with schema and world versions. Filter by scope, age, validity and visibility before ranking. Prefer direct lookup for such a small set. Optional embeddings only rank relevant past events. After a load, discard pending commitments and rebuild any index. “Last time it was locked” is evidence about the past. It cannot settle whether the door is open now.

## 4 · First success without a dataset / 把标注放到开发后期

Start with an object component, localized description, supported actions, live checks and a fallback. Use authored rules or a compatible local encoder for previews. Unknown inputs can decline. Keep building and running the scene possible without Python on a player's machine.

从同一个交互生成成组草稿，例如“把伞递给我”“别把伞递给我”“那把伞能借吗”“把右边那把给我”。同一句再替换物体数量、视角和门锁状态。开发者勾选意图、允许对象或歧义、预期效果。未确认草稿不得进入训练。按模板族、物体类别和地图划分数据，再扩写同义句。最终验收保留独立人工输入。参考 [CheckList 的行为测试方法](https://aclanthology.org/2020.acl-main.442/)。

The [34 ms ferry replay](../benchmarks/results/2026-12-13-specialists/live/evaluation.json) had 9 false movement proposals on 32 negatives with cosine alone, 4 with guards and 0 with Fast. These are existing ferry tests, not measurements of a new object resolver. Do not unlock automatic movement from this sample or a raw similarity threshold.

## 5 · A 30-second acceptance scene / 露营小屋验收场

| Time | Player sees / 玩家所见 | What the test checks / 验收点 |
| --- | --- | --- |
| 0–10 s | Look at one of two umbrellas and ask for that one. 看向一把伞，请角色递来。 | Spawn new IDs, swap positions and remove the selected instance. Bind the right one, clarify or stop. |
| 10–20 s | Damp wood blocks a camp task. 木柴潮湿，角色停下并说明原因。 | Observe the failed precondition, verify no resource loss, change the state and retry through a fresh request. |
| 20–30 s | A crate blocks the route after the character starts. 角色走到半途才被挡住。 | Distinguish arrival from path exhaustion. Move the crate, cancel at the last tick, reload and replay. |

Use the same public interfaces in the scene and a headless simulation. A simple step adapter supplies observations, submits a proposed action, advances a fixed tick and returns observations and receipts. Record the seed, inputs and state changes for replay. Keep engine physics and validation authoritative. No direct real-device actuator output is planned.

验收先用看不见答案的新增地图、替换过的物体和人工口令，分别报告意图命中、对象命中、误启动、澄清、实际成功、取消后位移和回调 P95/P99。把旧目标执行、重复提交、取消后仍起步和未到达却报成功作为发布阻断项。离线 CPU、固定预算、无专有脚本捷径。手机、真人可用性与真实设备需要单独验证。

## 6 · Navigation and story boundaries / 预扫路径，执行时再检查

**0.5 records risks. 0.6 may stop short.** The [Godot guide](../godot/demo/guide.gd) currently moves a 2D body toward a marker. The [Unity example](../packages/com.lsm.gameai/Samples~/Harbor/GuideMotor.cs) uses a NavMeshAgent and can repath. Neither supplies a map of story consequences. A host adapter should expose protected transitions and authorize a safe endpoint. A geometric query alone cannot see scripted distance checks, cutscene callbacks, teleports or quest flags.

- 让关卡声明谁能触发事件、哪些过渡必须确认、边界外哪里可以等候。只对角色自身体积扫掠后的可行路段授权。起点已重叠、路径不全、查询结果截断或关卡没有提供足够信息时，不自动起步。
- 预扫时覆盖弯角、体积与离网连接。重规划、避让偏航、状态变更、跨区加载后撤销旧许可。每个物理步执行前复核下一段位移，必要时由宿主直接约束位移。等待点不能本身触发事件。剧情系统最终检查该次过界授权。
- 0.8 米可以是演出偏好。举例，匀减速的虚拟角色以 4 米/秒奔跑，响应延迟 0.1 秒，减速度 8 米/秒²，反应加制动距离约为 `4 × 0.1 + 4² / (2 × 8) = 1.4` 米，还未包含误差。应依据游戏测得的最坏停距、物理步长和余量挑选能停住的位置。无法界定就只预览。此例不是现实设备参数。
- 停止输入立即优先。摇杆用宿主死区与回差识别有效接管，避免漂移反复取消。分别测试起步前取消、起步后刹停、触发线前一帧重规划与剧情标记中途改变。

Godot [ShapeCast3D](https://docs.godotengine.org/en/stable/classes/class_shapecast3d.html) defaults to ignoring areas. The host needs the proper mask and area flag. [Direct shape motion queries](https://docs.godotengine.org/en/stable/classes/class_physicsdirectspacestate3d.html#class-physicsdirectspacestate3d-method-cast-motion) also need an initial overlap check. The [input API](https://docs.godotengine.org/en/stable/classes/class_input.html#class-input-method-get-vector) supports dead zones.

## 7 · Help without typing / 从玩家行为提出协助

**0.6, optional.** Store a short local window of high-level events with timing, actor, visible target and outcomes. Three seconds is one candidate duration. Reuse the goal vocabulary and receipt pipeline. A classifier trained on text alone has never learned the timing or meaning of these events. Start with rules. Only train a separate sequence classifier if confirmed examples show a clear improvement.

注视木箱、尝试失败、转头看同伴，可能表示求助，也可能只是在找路。首次只做眼神提示或亮起一个手柄快捷键。不要擅自移交物品。区分玩家镜头与同伴实际能看见的行为。菜单、镜头自动跟随和剧情镜头不得当作注视。支持关闭、静默、冷却和撤销。以每小时误打扰次数、采纳率、重复提示和主动取消率衡量，不预设有多少玩家讨厌打字。

## 8 · Per-actor perception / 谁能知道什么

**0.5 core.** Filter at the host boundary before ranking, caching, recall and event delivery. Mark every observation with source, time, confidence and expiry. Keep a private validation channel for the host. A blocked action may have a precise internal cause and a less specific character-facing cause. An occluded actor must never receive the hidden name through a rejection message.

5A 先让引擎按角色感官提供候选，区分看见、听见和记得。低质量声音只保留粗略方向、强度档和时间，不附隐藏目标 ID 或精确坐标。用同一场戏只改变墙后对象，确认不可感知的变化不会改变角色台词。0.6 再比较天气、隔墙和噪底的影响。没有校准声场时用可听度等级，避免伪造分贝。感知查询本身仍有 CPU 成本。部分可观测输入并不等同于实现了 POMDP 求解器。

[Unreal AI Perception](https://dev.epicgames.com/documentation/en-us/unreal-engine/ai-perception-in-unreal-engine) is a useful reference for separate senses, ranges and aging.

## 9 · Bounded modifiers / 先做语义档位，再做连续调制

**0.6 experiment.** Use an authored range per allowed action. Start with gentle, normal and brisk, or reuse an authored pace. Clamp, smooth and discard missing, non-finite or unsupported values. Define whose left, in which frame and relative to what anchor before resolving spatial changes. A single scalar cannot encode an unrestricted displacement. Revalidate modified destinations. Models express preferences. The game maps them to animation and game physics. Expose no actuator command.

**Three dense int8 axes exceed 1 KiB on every locked encoder.** The input widths below were read from the four fitted profiles and checked against the hashes in the linked records. These are arithmetic size estimates, not measured files or new trained heads.

| Frozen profile | Width | 3 × width, int8 bytes | With one float32 scale and bias per axis |
| --- | ---: | ---: | ---: |
| [BGE en](../benchmarks/results/2026-12-13-specialists/transfer/en/frame/training.json) | 384 | 1,152 | 1,176 |
| [BGE zh](../benchmarks/results/2026-12-13-specialists/transfer/zh/frame/training.json) | 512 | 1,536 | 1,560 |
| [Nomic](../benchmarks/results/2026-12-13-specialists/transfer/nomic/frame/training.json) | 768 | 2,304 | 2,328 |
| [Qwen3](../benchmarks/results/2026-12-13-specialists/transfer/heldout/frame/training.json) | 1,024 | 3,072 | 3,096 |

坚持 1 KiB 上限时先试共享的现成低维特征或规则，另算投影层、索引和元数据。当前权重用 JSON 表示，磁盘和内存开销另计。只有在留出动作上的误差、越界率、方向反转率和响应抖动都改善时才启用学习式调制。

## 10 · Group reactions / 百人场景先让一个事件只计算一次

**0.5 defines an observable event. 0.6 schedules many actors.** Publish one structured event, select nearby candidates and filter each actor's perception. Use the [existing timeline](../godot/addons/gamecue_ai/motion_timeline.gd) for immediate local reactions. Only actors taking a task need an object search, an exclusive claim or a path. A broadcast is direct communication. Persistent changes such as a reserved bucket or a cleared passage are what let others coordinate indirectly.

拿下雨做首个压测。近处有人撑伞，远处有人找屋檐。抢同一把伞只能成功一次。合并重复事件，设置有效期、预算、传播上限、冷却和稳定的冲突裁决。先用顺序批处理和分级更新，确认耗时后再把纯数据评分并行化。场景树与物理写入留在宿主。可参考 [Unreal Mass 的模拟细节层次](https://dev.epicgames.com/documentation/en-us/unreal-engine/overview-of-mass-gameplay-in-unreal-engine)。

[Motion sampling](../benchmarks/motion.gd) took 0.244 ms p95 for 128 actors and 0.980 ms for 512 on one desktop, with three curves per actor. This excludes discovery, perception, conflicts, pathfinding, bone writes and rendering. Compare 1, 32, 100 and 256 actors with simultaneous and staggered inputs. Report selection-only and full-frame costs, p95/p99, work deferred, stalled actors and duplicate claims. Treat 1 ms for 100 decisions and 15 ms for text as separate experimental targets. Record scene FPS, processor budget, inference time and callback delay.

## 11 · Simulation-generated cases / 引擎可以证明什么

**0.5 core.** For a given command ID, the engine can observe whether the inventory changed, the path reached its endpoint or the task was blocked. It cannot infer whether the player meant that command. Keep intended language labels separate from observed effects. Use independent assertions on world deltas so an incorrect success flag cannot certify itself.

三种二值条件可先测满八种组合。再注入线路中途关门、两人同时领取、目标销毁后同名重生、取消与提交同帧。状态增多时用[组合测试与有序组合](https://csrc.nist.gov/projects/automated-combinatorial-testing-for-software)覆盖相互影响的条件。保存随机种子、引擎版本、固定步长、输入、可观察状态和动作前后差异。重复运行有分歧就标记不稳定，先排查再决定能否用于训练。引擎只能给出该模拟规则下的结果。语言标签和角色是否应该主动帮忙仍需人工确认。

## 12 · Pure data packs / 跨项目复用

**0.5 defines the mapping. 0.6 validates a portable format.** Start with a plain directory, then package only stable parts into a versioned `.cuepack`. Separate the common vocabulary, localized prompts, reaction rules, normalized curves and tests from encoder-specific optional heads. Per-project bindings map abstract roles and channels to objects, units and rigs. Never put live handles, save data, authorization or absolute paths in a shared pack.

- 声明格式版本、能力要求、语言、来源许可、文件摘要、编码器指纹、分词与池化、维度和归一化。维度相同也不能证明不同模型可共用分类头。
- 仅允许预定义数据，拒绝脚本、插件、外部链接、可执行表达式和未知动作。校验格式、条目数、路径和解压后大小。注意[归档文件的资源限制](https://docs.python.org/3/library/zipfile.html#decompression-pitfalls)。摘要用于核对内容，来源可信度另行判断。
- 试装后列明兼容项。头不匹配就禁用该头，开发者可选择仅加载曲线或重训。缺少必要动作映射时拒绝启用该项。不得默默换成近似动作。回滚保留上一个可用版本。
- 交付前将同一份人格和动作导入渡口与小屋，再更换编码器、骨架和单位做反例。分别报告可复用部分、忽略项与需重训部分。

**Release rule / 发版原则**

Keep each preceding scene runnable. A developer should be able to stop at confirmed suggestions, adopt dynamic objects without automatic movement or enable only one optional behavior. 每版都保留上一版的接入路径。稳定接口和验收证据优先，功能开关默认继承宿主权限。
