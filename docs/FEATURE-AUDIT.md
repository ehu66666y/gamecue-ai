# GameCue AI 0.6 · Feature audit / 逐项核验

**LSM · 2026-12-13 · local preview**. “Tested” means the recorded scenario ran. “Adapter” requires host data or an external provider. “Planned” is outside the delivered runtime. The [verification record](VERIFICATION.md) separates local checks from public releases.

## Shipped foundations / 已发布的基础

| Request / 需求 | Evidence / 已有实证 | Limit / 边界 |
| --- | --- | --- |
| Public repository, LSM, AI disclosure, bilingual docs, license | [GitHub](https://github.com/ehu66666y/gamecue-ai), [credits](../AUTHORS.md), [Apache-2.0](../LICENSE), [license guide](LICENSE-GUIDE.md) | 第三方模型与运行库仍各自受许可约束。 |
| Candidate models, naming, comparable projects and differentiators | [Research](RESEARCH.md), [alternatives](ALTERNATIVES.md), [models](MODELS.md) | 时间点调研，不能替代项目实测。 |
| Reusable game interface and on-device jobs | [SDK / API](API.md), [on-device catalog](ON-DEVICE.md), [Godot onboarding](GODOT-QUICKSTART.md) | 任务清单是可接入方向，其中一部分已有示例。Unity 为 SDK 与示例，编辑器实玩与手机真机未验证。 |
| Offline, intent, generation, auto-start and fallback | [Bundling](BUNDLING.md), [0.3.0](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.3.0) | 三档仍可构建。0.6 本地三个 ZIP 是两种可玩组合与一个可编辑工程。 |
| Character controls and image/video extension points | [Control and media](CONTROL-MEDIA.md), [behavior checks](COMMAND-CHECKS.md) | 控制有真实场景。图像和视频完成接口与回退验证，未跑生成权重。 |
| Fitting, automatic quantization, independent models and agent onboarding | [Fit](SPECIALIZATION.md), [agent instructions](../skills/gamecue-integrate/SKILL.md), [results](../benchmarks/SPECIALISTS.md) | 1–5 个向量模型，可选 GGUF 量化和 int8 任务头。中英文 BGE、Nomic 开发，Qwen3-Embedding-0.6B 独立验收。没有替换锁定模型。支持特定格式，不能直接量化任意模型。 |
| Multi-model correction and latency | [CPU and GPU budgets](../benchmarks/RESOURCES.md), [errors](../benchmarks/SPECIALISTS.md) | 受时限约束的候选复核和拒绝。多轮自由文本再生成未作为动作策略。RTX 5090 训练与 CPU 推理分开统计，未证明多模型一定更准。 |
| Fine movement, character styles, repetition and imported motion | [Motion](MOTION.md), [demo](../godot/demo/guide.gd) | 可复用曲线、触发和风格。未训练通用人体运动生成器。 |
| New objects, observations, physical receipts and replay | [Rain House](INTERACTIONS.md), [cases](../benchmarks/CABIN.md) | 游戏提供物理判断和存活对象。打包脚本和无头测试已验证。物理结果不提供语言真值。 |
| Separate versions, test reports and distribution | [0.4](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.4.0), [0.5](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.5.0), [benchmark archive](../benchmarks/README.md) | 0.6 仅在本地。旧版数据和发行包独立保留。 |

## 0.6 / 这轮的新要求

| Request | Implementation and checks / 落点 | Limit / 边界 |
| --- | --- | --- |
| Off-topic answer, bounded record, low latency | [Godot](../godot/addons/gamecue_ai/side_dialogue.gd), [C#](../packages/com.lsm.gameai/Runtime/SideDialogue.cs), [42 + 32 examples](../benchmarks/TURNS.md) | 游戏事实或本地检索，另有可替换纯文本回调。保留 32 条元数据。未知问题允许拒答，未实现任意知识的准确回答。 |
| “递给我离它近的那一把” | [Room](../godot/demo/room_turns.gd) and [tests](../godot/tests/companions.gd) | 可单独输入或接着选伞。示例只有一位同伴。玩家锚点在左窗边，角色在移动，双关时需要澄清。 |
| Use a larger local model selectively | [Review build](COMPANIONS.md) and [native runtime](../native/runtime.cpp) | 复用现有 Qwen2.5-0.5B 解码器复核间接语义。未引入更大新权重。复核不产生执行权限。 |
| Accuracy, KV cache, lower CPU budgets | [Raw evidence](../benchmarks/TURNS.md) | 后续样本首测 29/32。同题预热在 1、2、4 个逻辑处理器上均 32/32。每档只有两句需要解码器，不能外推所有句子。 |
| Interruptible delivery and simulated embodied behavior | [Approach](../godot/addons/gamecue_ai/approach.gd), [delivery](../godot/demo/delivery.gd) | 450 ms 预示，实时检测路障，到线前停，确认后才交付。按钮模拟观察事件。100 个角色争用一件物品只交付一次。没有百人整场帧率或物理机器人实测。 |

## Wider design review / 仍待完成的设计

The [twelve-point review](INTERACTION-ROADMAP.md) covers the longer plan. 当前仅有走廊边界样例，通用 NavMesh 扫描仍需引擎适配。视觉过滤、微动作、宿主物体标签、无头状态组合和草稿生成已有基础。声学 SNR、可读档亲历事件检索、学习式无声意图、连续调制头、百人行为调度和跨项目 .cuepack 仍处于设计阶段。闲聊元数据不充当亲历记忆。
