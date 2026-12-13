# On-device AI in a single-player game / 大型单机游戏的端侧 AI

**Start with the bag, the journal and a companion.** Someone who types “something to keep the rain off” may have forgotten an item's name. An embedding model can rank the things they actually own. A lookup in the save file can tell you what they own. Use both for what they do well.

**推荐先做背包、日志和同伴。** 玩家说“找个能挡雨的东西”，最费劲的是把口语和道具名对上。先由存档系统取出确实拥有的物品，再让向量模型做检索。是否能使用、剩余数量和耐久始终由游戏计算。

[Working examples / 可运行请求](../godot/data/edge) · [API and engine bindings / 接口与引擎](CONTROL-MEDIA.md) · [Verification / 实测](VERIFICATION.md)

## What ships / 实现边界

- **`search`, `intent`, `control`** use short text and an embedding provider. Search shows a list. Intent picks one ID with a minimum score and margin. Control adds a stationary fallback and actor revision. Choose an `intent` ceiling for movement from player commands. See [semantic search](https://www.sbert.net/examples/sentence_transformer/applications/semantic-search/README.html).
- **`dialogue`, `hint`, `bark`, `recap`, `custom`** can use approved lines with routes or a local generator. **`choice`** needs generation to select a different option. **`bake`** makes reviewable text drafts during development.
- **`image`, `video`** provide contracts for game-owned adapters. The distribution includes no renderer or visual model. **`host`** identifies opportunities requiring engine code or another model family. The rows below are design recipes. They do not install 72 game systems.

- **语义检索、意图、角色命令**共用向量模型。检索允许并列，意图要有明确赢家。角色额外校验允许动作、目标、速度与版本号，模糊输入停步。建议玩家口令只开到 `intent`。
- **台词、提示、短句、回顾和自定义文本**可配预写分支或本地生成。`choice` 依赖生成模型改选，`bake` 在开发机生成待审文本草稿。
- **图片和视频**已提供适配接口，渲染器、素材登记和生成模型由游戏接入。**`host`** 需要另外的引擎模块、算法或专用小模型。下面 72 项是接入清单，标明每项由谁实现。

## Four cases to run first / 四个先跑的用例

| Player input / 玩家输入 | Game-owned data / 游戏已有数据 | Expected result / 本机中文实测 |
| --- | --- | --- |
| 能挡雨的东西 | Five items / 五件背包物品 | `umbrella` · 油纸伞 |
| 回到岸边的客栈 | Three currently allowed actions / 三条有效指令 | `run` → `inn_gate` · 跑回客栈 |
| 字太小，看不清对话 | Settings shortcuts / 可见设置入口 | `captions` · 定位字号设置，等待玩家修改 |
| 修灯还缺什么材料？ | Known recipe and missing-wick state / 已学配方与缺灯芯状态 | `missing` · 返回该状态对应的预写提示 |

In the [gameplay pack](../godot/data/edge/gameplay.en.json), replace the sample facts and allowed options when the event fires. Remove invalid routes and recalculate the fallback on every state change. For example, once the wick is in the bag, retire the “missing wick” response. Pick a different cue when fewer than two choices remain.

[中文事件包](../godot/data/edge/gameplay.json)中的事实是某一次游戏状态的快照。触发时按实际进度重新组装可见选项和保底内容。玩家捡到灯芯后就移除“缺灯芯”这条路线。只剩一个合法操作时直接交给游戏处理。


### 01 · Bag, map and journal / 背包、地图与日志

| # | Hook / 接口 | Event → outcome | 触发与结果 |
| --- | --- | --- | --- |
| 1 | `search` | Describe a need → rank owned items. Fall back to name search. | 按用途找物品 → 只查持有物，失败按名称找。 |
| 2 | `search` | Known recipe descriptions → useful recipes. Let crafting count materials. | 原料和用途 → 已学配方，材料数量交给合成系统。 |
| 3 | `search` | “Where was that mill?” → discovered map markers. Show the region list on a miss. | 模糊地名 → 已探索地标，没匹配就显示地区列表。 |
| 4 | `search` | A remembered phrase → pages already read. Fall back to chronological order. | 记得的一句话 → 已读文献页，失败按时间排序。 |
| 5 | `search` | A character or location → active quest IDs. Retain the tracked quest. | 人物或地点 → 当前任务，保留原追踪状态。 |
| 6 | `search` | “What did the ferryman say?” → witnessed dialogue excerpts. Show the transcript. | 按意思回查亲历对白 → 原句片段，找不到时可翻页。 |

### 02 · Player assistance / 玩家辅助与无障碍

| # | Hook / 接口 | Event → outcome | 触发与结果 |
| --- | --- | --- | --- |
| 7 | `intent` | “Open my errands” → highlight a menu entry. Leave other menus visible. | 口语找功能 → 高亮菜单入口，保留完整菜单。 |
| 8 | `intent` | Small text complaint → focus subtitle size. Never change settings silently. | 看不清字 → 定位字幕大小，等待玩家确认。 |
| 9 | `intent` | Motion discomfort → show camera options. Let the player choose. | 镜头不适 → 定位镜头晃动和视角选项，玩家决定。 |
| 10 | `hint` | Repeated failed jumps → one relevant control hint. Respect dismiss and cooldown. | 同一跳跃连续失败 → 只提示相关操作，允许关闭并冷却。 |
| 11 | `search` | Describe a move → find a binding ID. Resolve the current input glyph in the engine. | 描述动作 → 查操作 ID，按当前键位动态显示按键。 |
| 12 | `host` | Screen reader focus → speak only the selected label via local TTS. Keep visible text. | 朗读焦点 → 本地语音合成只读当前选项，保留可见文本。 |

### 03 · Companion control / 同伴移动与控制

| # | Hook / 接口 | Event → outcome | 触发与结果 |
| --- | --- | --- | --- |
| 13 | `control` | New destination request → walk to an unlocked marker. Stop on loss of target. | 指明目的地 → 走向可达路标，目标失效即停。 |
| 14 | `control` | “Catch up” → follow an ally with engine-owned spacing. Stop if they leave. | 要求跟上 → 跟随队友，距离由引擎控制，离场停步。 |
| 15 | `control` | Urgent return → run to a permitted meeting point. Respect stamina and speed caps. | 紧急返回 → 跑到集合点，体力和限速仍生效。 |
| 16 | `control` | Speaker change → face a present actor. Skip during a cutscene. | 发言人切换 → 看向在场角色，过场期间跳过。 |
| 17 | `control` | “Try that lever” → request interaction. Recheck distance, locks and ownership. | 操作拉杆 → 只提交交互请求，游戏复核距离、锁和权限。 |
| 18 | `control` | “Wait here” → choose idle. A physical stop button preempts inference immediately. | 原地等待 → 选择待机，手动停止键可立即打断推理。 |

### 04 · NPC conversation / 对话与人物表现

| # | Hook / 接口 | Event → outcome | 触发与结果 |
| --- | --- | --- | --- |
| 19 | `dialogue` | Greeting + time of day → ambient hello. Keep a recorded line ready. | 问候加时段 → 日常寒暄，失败播放预置问候。 |
| 20 | `dialogue` | Question about prices → match a topic, then format authoritative shop data. | 询价 → 匹配话题，金额从当前商店表填入。 |
| 21 | `bark` | Weather changes → one short reaction. Avoid repeating the last line. | 天气突变 → 一句现场反应，近期重复就跳过。 |
| 22 | `intent` | Player reply → select a permitted dialogue branch. Confirm irreversible decisions. | 玩家自由回答 → 映射到可见分支，重大选择二次确认。 |
| 23 | `choice` | Relationship state → select a greeting or posture from a directed set. | 关系阶段 → 选择已编排的问候或姿态，默认中性。 |
| 24 | `custom` | Localize a town notice at build time → draft with protected names restored. | 告示草译 → 开发期回填专名并人工校对，发布用审定稿。 |

### 05 · Quests and puzzles / 任务、解谜与引导

| # | Hook / 接口 | Event → outcome | 触发与结果 |
| --- | --- | --- | --- |
| 25 | `hint` | Puzzle stall → first hint from the current stage. Require a click for the next. | 谜题停滞 → 只取当前层提示，玩家点击后再升级。 |
| 26 | `hint` | Incomplete recipe → identify the missing category from the game-computed deficit. | 合成失败 → 根据引擎算出的缺口提示材料种类。 |
| 27 | `intent` | Ask about a quest → match “where”, “who” or “materials”. Use authored facts. | 追问任务 → 区分地点、人物、物资，答案用已知事实。 |
| 28 | `search` | Clue board → suggest related unlocked clues. Never create an established link. | 线索板 → 推荐已解锁关联线索，连线由玩家完成。 |
| 29 | `choice` | Several legal next goals → suggest one that fits the current region. Keep free choice. | 多个合法目标 → 推荐本区目标，玩家仍可自由选择。 |
| 30 | `recap` | Return to an old quest → concise recap of completed beats. Keep the log accessible. | 重返支线 → 概述已完成节点，原日志始终可查。 |

### 06 · Memory and saves / 角色记忆与存档

| # | Hook / 接口 | Event → outcome | 触发与结果 |
| --- | --- | --- | --- |
| 31 | `search` | NPC meets player → recall witnessed events scoped to that NPC and save. | 再次见面 → 只检索当前存档中该 NPC 亲历的往事。 |
| 32 | `recap` | Load after a long break → summarize a bounded list of completed events. | 长期离线后读档 → 总结最近几条已完成事件。 |
| 33 | `custom` | Rest at camp → draft a diary line. Save separately from progress flags. | 扎营 → 生成一条日记，和进度标志分开存储。 |
| 34 | `search` | Browse saves by story beat → rank save metadata. Load only after confirmation. | 按剧情找存档 → 排序存档摘要，确认后才读档。 |
| 35 | `host` | A relationship event → update deterministic counters. Use summaries for flavor only. | 关系事件 → 规则更新数值，摘要只用于表现层。 |
| 36 | `host` | Save migration or rollback → invalidate summaries and vectors by save revision. | 读旧档、迁移版本 → 按存档版本作废旧摘要和向量。 |

### 07 · Towns and simulation / 城镇、生态和模拟

| # | Hook / 接口 | Event → outcome | 触发与结果 |
| --- | --- | --- | --- |
| 37 | `choice` | On entering a district → choose a legal routine for a nearby resident. | 进入街区 → 为近处居民挑选当前合法日程，默认沿用排班。 |
| 38 | `choice` | Rain begins → select an available shelter slot. Let the game reserve it atomically. | 下雨 → 选空闲避雨点，游戏负责占位冲突。 |
| 39 | `choice` | Shop closes → select a closing animation. Trading locks remain deterministic. | 打烊 → 选收摊动作，交易开关按时间表执行。 |
| 40 | `bark` | A local shortage → vendor mentions the affected category. Use live stock for counts. | 局部缺货 → 商人提及缺货品类，数量只查库存。 |
| 41 | `host` | Crowd density → infer coarse flow at low frequency. Use navigation and avoidance per frame. | 人群密度 → 低频预测区域流向，每帧避障交给导航。 |
| 42 | `host` | Habitat and season → suggest wildlife activity weights. Clamp to spawn budgets. | 栖息地和季节 → 预测活动权重，刷新数量受生态预算约束。 |

### 08 · Pacing and adaptation / 节奏与自适应

| # | Hook / 接口 | Event → outcome | 触发与结果 |
| --- | --- | --- | --- |
| 43 | `choice` | End of a chapter → select a quiet or active interlude from eligible scenes. | 章节结束 → 从合法桥段挑休整或活动场景，保留固定主线。 |
| 44 | `choice` | Long journey → pick one approved roadside event after cooldown and region filters. | 长途行进 → 冷却和地区筛选后选路边事件，默认无事件。 |
| 45 | `intent` | “I need a break” → open accessibility or difficulty options. Confirm changes. | 表达负担 → 打开辅助或难度设置，调整由玩家确认。 |
| 46 | `host` | Repeated retries → estimate local friction from recent attempts. Offer optional practice. | 频繁重试 → 用短窗口统计估计卡点，提供可拒绝练习。 |
| 47 | `choice` | Player enters a vista → pick a music layer among those cleared for that area. | 抵达观景点 → 选该区域授权的音乐层，混音器负责过渡。 |
| 48 | `host` | Session boundary → forget temporary preference estimates unless the player opts in. | 会话结束 → 默认清除短期偏好，玩家可选择保存。 |

### 09 · Speech and sound / 语音与音频

| # | Hook / 接口 | Event → outcome | 触发与结果 |
| --- | --- | --- | --- |
| 49 | `host` | Push to talk → transcribe locally. Let players edit the transcript before use. | 按键说话 → 本地转写，玩家可先纠正文本再提交。 |
| 50 | `intent` | Confirmed transcript → match a shortcut. Fall back to the button menu. | 已确认转写 → 匹配快捷操作，失败回到按钮菜单。 |
| 51 | `host` | NPC line → synthesize with an authorized local voice. Keep captions on failure. | NPC 台词 → 授权本地音色合成，失败保留字幕。 |
| 52 | `host` | Microphone activity → voice activity detection trims silence. Keep capture opt-in. | 语音活动检测 → 去除静音段，麦克风须主动开启。 |
| 53 | `host` | Audio stream → phoneme or viseme timing for lip sync. Use idle expression on a miss. | 语音流 → 生成口型时间点，失败恢复待机表情。 |
| 54 | `search` | Sound browser → find licensed clips from descriptions. Preview before replacing. | 按听感描述 → 查找授权音效，试听确认后再替换。 |

### 10 · Animation, perception and graphics / 动画、感知与画面

| # | Hook / 接口 | Event → outcome | 触发与结果 |
| --- | --- | --- | --- |
| 55 | `choice` | Emotion tags → select an authored facial pose within the scene's allowed range. | 情绪标签 → 在场景允许范围内选择已制作的表情。 |
| 56 | `choice` | Dialogue beat → choose a compatible gesture. Let animation blending handle the body. | 对话节拍 → 选择兼容手势，动作混合交给动画系统。 |
| 57 | `host` | Pose history and desired motion → local motion matching. Preserve collision constraints. | 姿态历史与移动意图 → 运动匹配，保持碰撞约束。 |
| 58 | `host` | Optional camera input → local gesture recognition. Keep standard controls available. | 可选摄像头 → 端侧识别手势，保留传统输入。 |
| 59 | `host` | Frame and motion buffers → supported super-resolution model. Fall back to engine scaling. | 帧缓冲与运动矢量 → 适配超分模型，失败使用引擎缩放。 |
| 60 | `host` | Photo mode → local subject mask for background blur. Keep the original image. | 拍照模式 → 本地分割主体以虚化背景，保留原图。 |

### 11 · Generated assets / 图片、视频和制作管线

| # | Hook / 接口 | Event → outcome | 触发与结果 |
| --- | --- | --- | --- |
| 61 | `image` | Chapter end → queue a souvenir postcard. Show the shipped illustration immediately. | 章节结算 → 排队制作纪念明信片，先显示随包插图。 |
| 62 | `image` | Character journal → render an optional sketch from approved tags and a fixed seed. | 角色日记 → 受控标签加种子生成可选速写，默认沿用插图。 |
| 63 | `image` | Local editor → vary a shop sign from an approved source asset. Review before baking. | 本地编辑器 → 以授权底图变化店招，审核后烘焙。 |
| 64 | `video` | Loading screen → prepare a short ambient loop in advance. Keep a static alternative. | 加载画面 → 提前生成环境短循环，准备静态替代。 |
| 65 | `video` | Settlement screen → animate a postcard keyframe. Drop the result on scene change. | 结算页 → 将明信片关键帧变为短片，离开页面丢弃迟到结果。 |
| 66 | `host` | Asset ready → verify type, bytes, dimensions, decoder budget and cache ownership. | 素材就绪 → 核验类型、大小、分辨率、解码预算与缓存归属。 |

### 12 · Offline production and QA / 离线制作与测试

| # | Hook / 接口 | Event → outcome | 触发与结果 |
| --- | --- | --- | --- |
| 67 | `bake` | Writers request variations → generate drafts in a new file. Ship only reviewed lines. | 文案变体 → 导出独立草稿文件，只发布审定台词。 |
| 68 | `search` | Writer types a concept → surface nearby lines for repetition review. | 编剧输入概念 → 检索相似台词，由作者决定是否重复。 |
| 69 | `host` | Localization import → validate placeholders, plural forms, IDs and text bounds in code. | 导入本地化 → 用确定性脚本检查占位符、复数、ID 和长度。 |
| 70 | `host` | Labeled utterance set → measure misses, false actions and abstentions by language. | 标注口令集 → 分语言统计漏识别、误动作与拒答。 |
| 71 | `host` | Playtest traces → group repeated progression stalls locally. Strip identifiers first. | 试玩轨迹 → 去掉标识信息后在本地聚类重复卡点。 |
| 72 | `host` | Device benchmark → select a tier using latency, memory and thermal limits. Persist an override. | 真机基准 → 按延迟、内存和温度选档，保留手动覆盖。 |

## Budget by event / 按事件分配资源

**Phone or handheld.** Keep instant actions deterministic. Start at `offline`, then try one small embedding model on a submitted query. Cache label vectors, limit candidates to the current screen, and avoid repeated calls while typing. Test on the intended device with airplane mode, suspend/resume, low memory and sustained heat. The Windows timings do not predict mobile performance. [ONNX Runtime mobile](https://onnxruntime.ai/docs/tutorials/mobile/) describes an optional runtime path.

**手机和掌机。** 手动输入即时执行，先保证纯离线完整可玩，再评估一套小向量模型。按提交键才查，复用标签向量，只取当前页面候选。必须在目标设备测飞行模式、挂起恢复、内存紧张和持续发热。Windows 成绩不能代替手机实测。

**Large worlds.** Filter by loaded region, quest flags, ownership, language and visibility before building a shortlist. Resolve exact IDs or a single legal choice directly. Only call a model when there is ambiguity. Keep distant NPCs on schedules, run the director on meaningful events, and let engine physics drive each frame. Store resolved IDs for replays. Regenerate summaries when the save changes. Never put hidden plot facts into an early hint prompt.

**大型世界。** 先按区域、任务标志、归属、语言和可见性筛选。准确 ID 和唯一合法操作用游戏逻辑直达。只有歧义需要模型。远处 NPC 照日程表运行，导演系统按事件触发，物理每帧运行。回放保存最终选中的 ID。换存档就更新摘要，别把谜底放进初级提示词。

**Optional workers.** [whisper.cpp](https://github.com/ggml-org/whisper.cpp) is one candidate for speech input. A separate [Unreal NNE host](https://dev.epicgames.com/documentation/en-us/unreal-engine/neural-network-engine-in-unreal-engine) could serve specialized inference. Profile VRAM before enabling visual generation and schedule heavy work outside active play. See [Diffusers memory guidance](https://huggingface.co/docs/diffusers/optimization/memory). None of these dependencies are installed by GameCue.

**可选后台工作。** 语音转写、动画、超分和生成媒体各自需要匹配的运行时。重任务优先放在开发期、章节间或玩家明确选择的空闲阶段。内存吃紧时直接停用媒体生成，优先保住输入、音频和渲染。上面的外部运行时都不会随 SDK 自动安装。
