# GameCue AI

[English](README.md) · [v0.6.1](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.6.1) · [构建与测试](https://github.com/ehu66666y/gamecue-ai/actions/workflows/ci.yml) · [Apache-2.0](LICENSE) · [作者 LSM](https://github.com/ehu66666y)

[![GameCue AI · 离线对白与角色微动作](docs/brand/cover-zh.jpg)](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/GameCueAI-Playground-0.6.1.zip)

**同伴看见你搬着木箱回头，顺手把伞往你那边偏了偏。** 如果她也腾不出手呢？如果她压根没看见你呢？

GameCue AI 帮游戏开发者把小模型接到角色的对白、观察和动画上。先用预写台词和动作做一个能玩的场景，再按需要接入本地分类器、向量检索或语言模型。游戏决定角色看到了什么、能做什么、什么时候必须停下。

我会利用业余时间持续维护 GameCue AI，有空就会常来更新。—— LSM

**[浏览器离线试玩](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/GameCueAI-Playground-0.6.1.zip) · [Godot 4.8 插件](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/GameCueAI-Godot-Store-0.6.1.zip) · [110 句实测复盘](docs/experiments/110-turns.zh-CN.md) · [讨论区](https://github.com/ehu66666y/gamecue-ai/discussions)**

**[给编程智能体的接入 Skill](skills/gamecue-integrate/SKILL.md) · [十分钟接入 Godot](docs/GODOT-QUICKSTART.md) · [Unity / C#](packages/com.lsm.gameai/README.md) · [下载试玩](#下载试玩) · [查看实测](#查看实测)**

### 0.7 开发版 · 试试说到一半改主意

用 Godot 4.8 打开本分支的 `godot/project.godot`，按 **F5**。让小梅拿把伞，再说“红的好了，等等，换成蓝的”。她应该先给你看蓝伞，等你确认。按 **F8** 可以把这句原话和当时的场景保存在本机，导入 [GameCue Studio](docs/STUDIO.md) 查看她为何改选。上方公开下载仍为 **0.6.1**。

[接入判断流程](docs/ADAPTIVE.md#中文) · [训练](skills/gamecue-train/SKILL.md) · [选型](skills/gamecue-optimize/SKILL.md) · [排错](skills/gamecue-debug/SKILL.md) · [测评](skills/gamecue-benchmark/SKILL.md) · [角色](skills/gamecue-character/SKILL.md) · [打包](skills/gamecue-package/SKILL.md)

**Unity 也能试这个场景了。** 在空白工程中打开 **Tools → GameCue AI → Studio**，点「在当前场景创建示例房间」。还没按 Play 就能对比小梅听到一句话时会怎么选。[Unity 接入指南](packages/com.lsm.gameai/README.md)里有轻量开发包和自带模型的 Windows x64 方案。已通过编译和嵌入式 Mono 实测，编辑器 Play 和导出游戏仍待验证。

**加一个模型，选得会更准吗？** 在 Godot 小屋菜单打开「分句判断 · 测试」，试着把「离我近的」改成「离你近的」。游戏提供双方到伞的距离。切换模式会取消旧预览。标准模式仍为默认选项。

第四轮用 **320 句全新的中英文模拟口语**做对照。开启分句判断后，单 BGE 和 BGE 加 Qwen 都答对了 220 句。单 BGE 的错误预览更少，分别为 **12 次和 17 次**。两个模型档各有 14 句需要后台复核，P95 等待分别为 **17.53 和 56.33 毫秒**。两档都漏掉了 64 句撤销中的 10 句。请保留确认和随时停下的入口。

[第四轮数据与用时](docs/SCOPE.md#中文) · [第三轮与缓存](docs/RESPONSIVE.md#中文) · [第二轮口语](docs/REFINEMENT.md#中文) · [自行训练](docs/TURN-MODEL.md) · [首轮 1,024 句对照](docs/ADAPTIVE.md#中文)

![第四轮同题对照，三种判断方式与三档部署](docs/scope.svg)

| 开发目标 | 从这里开始 | 接入后如何判断做对了 |
| --- | --- | --- |
| 给 NPC 接第一句本地对白 | [最小 Godot 示例](#用-godot-显示第一句回答) | 断开服务、移除权重，照样能显示保底台词 |
| 让同伴按现场距离取物 | [动态物体与行动回执](docs/INTERACTIONS.md) | 同一句话交换两把伞的位置，预览对象随之改变 |
| 换模型、量化、训练专用意图 | [Fit 工具和数据格式](docs/SPECIALIZATION.md) | 用同一批新句子比较命中、误提议、超时和包体 |
| 让角色有不同的反应习惯 | [动作曲线](docs/MOTION.md) · [行为模型](docs/BEHAVIOR.md) · [跨场景技能包](docs/CUEPACK.md) | 比较相同事件下的姿态、延迟和打断结果 |
| 控制一百名 NPC 的计算开销 | [北湾雨市](docs/CROWD.md) | 分开看事件处理、绘制提交与完整帧间隔 |
| 审核这套逻辑能否用于自己的关卡 | [110 句逐条对照](benchmarks/results/2026-12-13-field/trials.csv) · [测试方法](docs/SESSION.md) | 逐条核对预期、返回的目标和实际位移 |

### 交给开发 Agent 接入

**[打开 gamecue-integrate 技能文件](skills/gamecue-integrate/SKILL.md) · [下载含 Skill 的 Fit 工具包](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/GameCueAI-Fit-0.6.1.zip)**

把下面这段话发给能读取项目文件的编程助手。支持并已安装该技能的客户端可以用 `$gamecue-integrate` 调用。其他 Agent 或 Harness 可直接读取文件。

> 按 `skills/gamecue-integrate/SKILL.md` 检查我当前的工程，选一个 NPC 接入离线问答。沿用已有的输入、停止键和场景切换逻辑。用玩家中途改口、切走场景、模型不可用三个例子验收。列出改动和复现命令。关闭媒体生成，不下载权重，不写入密钥。

## 一个习惯，三种反应

打开[离线试玩包](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/GameCueAI-Playground-0.6.1.zip)里的 `index.html`，选 **角色习惯**。想改代码就打开 [Godot 示例工程](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/GameCueAI-Godot-demo-0.6.1.zip)，选 `habits/habits.tscn` 按 F6。

| 试一试 | 观察小梅 |
| --- | --- |
| 保持“回头求助”，把性格从体贴换成热情或内敛 | 同一个求助信号，可以偏伞、点头，也可以只看一眼 |
| 换成“停步回看”，再换成“快速连发” | 回头本身不代表需要帮忙。看模型分数有没有跨过阈值 |
| 把双手改为正忙，再遮住视线 | 双手正忙时游戏拦下动作。看不见来人时，连分类器也不调用 |
| 刚开始偏伞就打断，再试立即重放 | 姿势复位，重复的提示受五秒冷却限制。修改选项会开启一次新试验 |

![七号码头上，小梅根据旅客的动作决定是否偏伞。右侧可切换事件、个性和现场条件。](docs/brand/habit-zh.png)

**给开放世界角色添习惯时，只需把判断接在关键事件上。** 宿主挑出最近三秒可见的事件，[26 维 int8 分类器](docs/BEHAVIOR.md)判断是否适合提示。开发者编排[姿态曲线](docs/MOTION.md)，逐帧混合由游戏完成。这里显示的分数是决策值，不能当成概率。可以把同一组输入接到自家角色的目光、点头或握伞动画上。

**“什么时候帮忙”和“拿哪一把伞”可以分开验证。** 切到 **渡口晨雨**，先借伞，插话问早餐，再选“离你近的”。确认前交换两把伞的位置，旧选择会失效。这个例子用台词和坐标计算。要试“伸手就能拿到的那把”一类含蓄表达，请用下方 Windows 复核版，语言模型只在限定候选里辅助理解。

[场景源码](https://github.com/ehu66666y/gamecue-ai/tree/v0.6.1/examples/habits) · [动作提议与回执](docs/INTERACTIONS.md) · [浏览器重建步骤](https://github.com/ehu66666y/gamecue-ai/blob/v0.6.1/docs/PLAYGROUND.md)

在具身仿真里，可以把观察、提议、执行和结果回传接到模拟器。这里验证的是 Godot 场景。大型商业游戏的整机帧预算、真实机器人控制和硬件安全都没有经过验证。

## 从一句话到一次游戏动作

玩家说“递给我一把伞”。小梅问要哪把。玩家岔开话题问“明天早上吃什么”，随后说“离你近的那把”。这里有三个不同的计算任务。第一句需要筛选可交付的物体，第二句只需查早餐安排，第三句需要找回原来的候选，比较它们与小梅的当前距离。

![GameCue AI 运行时架构。引擎提供现场信息，直接匹配、向量检索或可选模型复核生成答复与提议，宿主确认和结算](docs/figures/architecture-zh.svg)

| 环节 | 所用技术 | 开发者控制的部分 |
| --- | --- | --- |
| 同伴能知道什么 | [Smart Object](godot/addons/gamecue_ai/smart_object.gd) 提供实例代次、能力标签和坐标。宿主先过滤遮挡和失效物品 | 哪些对象可见、可拿取、已被占用。新摆一把伞可以沿用已有动词 |
| 如何听懂“离你近” | [空间选择](godot/addons/gamecue_ai/spatial_choice.gd) 比较候选和参照点的三维距离。小屋里距离差不超过两像素时请求澄清 | 玩家、同伴和镜头的参照点。直线距离不代表可达距离 |
| 如何处理陌生说法 | [本地检索](godot/addons/gamecue_ai/client.gd) 用句向量筛选台词或物品。[复核器](godot/addons/gamecue_ai/local_reader.gd) 只给候选含义打分 | 问答事实、允许动作、最低分差、超时和回退。示例只对少数间接指代调用解码器 |
| 如何避免旧回答影响新场景 | [对话会话](godot/demo/companion_session.gd) 分开管理插话和待选物品，复核返回时检查请求和物体是否仍有效 | 场景切换、读档、玩家接管、动作确认 |
| 怎样判定动作成功 | [交互状态](godot/addons/gamecue_ai/interaction.gd) 分开提议、确认、执行与结算。可选 [3D 导航](docs/NAVIGATION.md) 沿路径检查边界 | 用真实碰撞、位置和物品状态决定结果。湿柴、锁柜和堵路返回不同原因 |
| 如何留下记忆 | [角色记录](godot/addons/gamecue_ai/actor_journal.gd) 存 16 或 32 条亲历事件，可在允许的事实中做向量检索 | 事件可见性、可追溯时长、存档和角色范围。闲聊不自动成为世界事实 |

### 在开发机上训练，玩家端只做推理

[Fit 流程](docs/SPECIALIZATION.md)支持 1–5 个编码器。对兼容的浮点 GGUF 提供量化器后，可生成 Q8_0 和 Q4_K_M 候选，保留原始权重。输入已经量化时可直接使用。自带编码器可以走 `vector-request` 和 `fit-vectors`，普通聊天模型需要另接生成接口。

1. **拆分任务。** 以渡口为例，船费、时刻和住宿属于问答，码头、客栈和停步属于行动。分别准备训练、验证和保留测试集。新物品实例可以复用已有动作，新增动作类别需要更新任务定义。
2. **只训练分类器。** 固定底模，归一化句向量。每个任务训练直接分类、是否响应、目标选择三个头。参考训练使用 AdamW 和类别平衡交叉熵，执行 80 次全批量更新，权重按行缩放为 int8。
3. **把误提议和遗漏分开计价。** 调参时一次错误主动结果的代价为 5，一次漏答为 1。只用验证集选阈值和版本。多个模型也可能犯相同的错，最后要看新题结果。
4. **按游戏预算运行。** [调度器](godot/addons/gamecue_ai/frame_policy.gd)可选快速、自动、并行、复核策略。结果失效或超时即回退。候选复核不能自行创造一个新目的地。

先检查仓库自带的示例配方，再用自己的场景数据替换。下面两条命令只读配置和已有测试记录。

```sh
python tools/gamecue_fit/fit.py inspect --spec examples/fit/ferry.json
python benchmarks/field_audit.py --check
```

### 小屋里的选择不会因为插话消失

![雨夜小屋实机画面。小梅答完早餐问题，仍等玩家在两把伞中选择](docs/aside-zh.png)

## 下载试玩

**0.6.1** · [离线浏览器包](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/GameCueAI-Playground-0.6.1.zip) · [Godot 商店格式 ZIP](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/GameCueAI-Godot-Store-0.6.1.zip) · [中英文宣传素材](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/GameCueAI-Press-0.6.1.zip) · [安装说明](https://github.com/ehu66666y/gamecue-ai/blob/v0.6.1/godot/addons/gamecue_ai/README.md)

**带模型的 Windows 包沿用 0.6.0**，请使用[该版本的校验表](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.0/SHA256SUMS.txt)。最新的角色习惯和借伞示例在上方浏览器包和下方新版 Godot 示例工程里。

三个 Windows 压缩包分别约 **100.2 MB、551.3 MB 和 62.6 MB**，按表格顺序排列，使用十进制单位。首次解压和加载模型还需要额外磁盘空间。

第一次玩，选 **[Windows 玩家版](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.0/GameCueAI-Windows-Full-0.6.0.zip)**。完整解压后打开 `GameCueAI.exe`，保留旁边的 DLL、模型文件和 `Licenses` 目录。想改场景，选 **[Windows 可编辑工程](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.0/GameCueAI-Windows-Fitted-Kit-0.6.0.zip)**，用 Godot 4.8 导入其中的 `project.godot`。

### 三个 Windows 包怎么选

| Windows x64 | 适合谁 | 随包内容 |
| --- | --- | --- |
| [Windows 玩家版](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.0/GameCueAI-Windows-Full-0.6.0.zip) | 想直接玩小屋和渡口 | 中英文两套 BGE 编码器、渡口分类器、本地检索及 CPU 运行库 |
| [Windows 复核版](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.0/GameCueAI-Windows-Review-0.6.0.zip) | 想试“拿把伸手就够得着的” | 中文 BGE Q8 和 Qwen2.5-0.5B-Instruct Q4_K_M。额外复核间接说法，不含双编码器特化头 |
| [Windows 可编辑工程](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.0/GameCueAI-Windows-Fitted-Kit-0.6.0.zip) | 想看场景代码、改物品和交互 | 可编辑的 Godot 工程、插件和玩家版的双编码器配置 |

Full 和 Fitted Kit 首次运行会在用户的游戏数据目录缓存约 54 MB 编码器权重，之后校验并复用。Review 用的是另一套模型，空闲时还会预热复核模板。若只想试规则和操作流程，可以下载下方不带模型的 Godot 示例。

### 先试三个场景

| 场景 | 怎么操作 | 观察什么 |
| --- | --- | --- |
| [雨夜小屋](docs/COMPANIONS.md) | 点“递给我一把伞”，问“明早吃什么？”，再用“递给我离它近的那一把”。换布局重试 | 小梅保留原来的选伞请求。离小梅近和离玩家近，可能指向不同的伞。确认前不会交付 |
| [北湾渡口](docs/SPECIALIZATION.md) | 在小屋点“去渡口”，问船费，切到带路模式试“别带我去码头”，再到行囊里搜船票 | 阿岑选台词，小林先给建议。观察停步词、目标和真正开始移动的时机 |
| [北湾雨市](docs/CROWD.md) | 点左上角“雨夜小屋 ▾ → 百人避雨”。左键敲铃，空格落雨，右键停住一人，Tab 换调度，Home 回屋 | 一百名行人听到的铃声各不相同。有人撑伞，有人去屋檐下，备用伞只能领一次 |

再试一次**送柴**。在小屋点“试送柴”，小梅走到营地边界前会等你确认。途中按方向键接管，或按 Esc 取消。也可以在她刚出发时放下木箱，查看阻挡结果。[查看行动边界和取消流程](docs/COMPANIONS.md)

在菜单勾选“点击小梅获取提示”，确认点燃湿柴，失败后三秒内点击小梅，观察可撤销的提示。关闭提示后不影响任务。再打开“雨夜小屋 ▾”，选“回忆最近的事”。还可以用 F6 保存小屋，改变房间后按 F9 读回。打开菜单会先叫停进行中的行动。

### 开发包与原始资料

| 下载 | 包内内容 | 从这里开始 |
| --- | --- | --- |
| [Godot 插件](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/GameCueAI-Godot-0.6.1.zip) · [Godot 示例工程](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/GameCueAI-Godot-demo-0.6.1.zip) | 不带权重，可直接运行预写内容 | [第一次接入](docs/GODOT-QUICKSTART.md) · [模型打包](docs/BUNDLING.md) |
| [Unity 包](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/com.lsm.gameai-0.6.1.tgz) | C# 托管接口、Unity 示例 | [Unity 接入说明](packages/com.lsm.gameai/README.md) |
| [CLI 与 SDK](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/GameCueAI-tools-0.6.1.zip) · [源码](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/GameCueAI-source-0.6.1.zip) | 命令行工具与其他引擎的接入代码 | [工具说明](TOOLS.md) · [OpenAPI](docs/openapi.json) |
| [Fit 训练工具](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/GameCueAI-Fit-0.6.1.zip) | 用场景例句拟合分类器 | [训练、验证与导出](docs/SPECIALIZATION.md) |
| [实测资料包](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/GameCueAI-benchmarks-0.6.1.zip) | 原始记录和离线报告 | 解压后打开 `index.html` |

[下载 SHA-256 校验表](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.6.1/SHA256SUMS.txt) · [发版验收记录](docs/VERIFICATION.md) · [使用帮助](SUPPORT.md)

保留的历史版本包括 [0.5.0 雨夜小屋](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.5.0)、[0.4.0 北湾渡口](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.4.0) 和 [0.3.0 生成、匹配及纯台词包](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.3.0)。

## 接入自己的游戏

### 用 Godot 显示第一句回答

1. 把 [插件目录](godot/addons/gamecue_ai/)复制到 `res://addons/gamecue_ai/`。在“项目设置 → 插件”启用 **GameCue AI**，检查自动加载项里只有一个 `GameCueAI`。
2. 把 [ferry.json](godot/data/ferry.json) 放到 `res://data/ferry.json`。独立插件包的示例文件在 `gamecue_examples/` 下。
3. 新建一个 Label 场景，挂上下面的脚本，按 F6。没有模型时会先显示船夫的保底台词。装好匹配的渡口特化包后，会尝试选出“两文。那只小竹篓算你随身的，不另收钱。”

```gdscript
extends Label

var policy := preload("res://addons/gamecue_ai/frame_policy.gd").new()

func _ready() -> void:
    if GameCueAI.load_pack("res://data/ferry.json") != OK:
        text = "请检查渡口内容包路径"
        return
    var cue: Dictionary = GameCueAI.get_cue("ferry.ask")
    if cue.is_empty():
        text = "内容包里没有 ferry.ask"
        return
    cue.language = "zh-CN"
    cue.input = "过河多少钱？"
    text = cue.fallback
    if GameCueAI.bundle_status.state == "warming":
        await GameCueAI.bundle_ready
    if not is_inside_tree():
        return
    var reply: Dictionary
    if GameCueAI.has_specialists():
        reply = await policy.suggest(GameCueAI, cue)
    else:
        reply = await GameCueAI.run_cue(cue)
    if is_inside_tree() and not reply.is_empty():
        text = reply.text

func _exit_tree() -> void:
    policy.clear()
```

接入模型时，从同一个开发包配套复制插件、原生运行库和 `gamecue/` 数据。导出 Windows 时包含 `*.json,*.gguf`。换成自己的台词或目的地后，重新拟合对应的配置。[完整步骤](docs/GODOT-QUICKSTART.md) · [Godot API](godot/addons/gamecue_ai/README.md)

### 让角色处理现场物品

给交互点挂上 [smart_object.gd](godot/addons/gamecue_ai/smart_object.gd)，写明实例 ID、公开描述、别名和支持的动作。物品是否可见、距离是否足够、谁有权拿走，都由宿主提供。

- **先观察，再提议。** 只给角色当前能感知的候选。遇到两把伞，先让玩家选。等回复期间，旧场景或旧存档的请求必须失效。
- **确认时再查一次。** 复查物品是否仍是原来的实例、柜门是否上锁、目标能否到达。拿不到红伞时保留失败原因，不自动改拿蓝伞。
- **按游戏结果结算。** 到达、背包增加或炉火状态改变后，再记录成功。途中取消或碰到障碍要停下。闲聊返回的文字不能批准动作。

[动态物体接入示例](docs/INTERACTIONS.md) · [对话和指代](docs/COMPANIONS.md) · [导入动作曲线](docs/MOTION.md) · [角色控制、搜索与媒体接口](docs/CONTROL-MEDIA.md)

### 选择部署档位

下表列出自行打包时可用的三档能力。上面的 Full、Review 和 Fitted Kit 按各自的示例需求选配模型。

| 档位 | 游戏随包提供 | 玩家得到什么 |
| --- | --- | --- |
| `offline` | 预写内容，无权重 | 直接显示台词或保底句，不做模型推理 |
| `intent` | BGE 和本地化台词 | 按问题选择审核过的回答，拿不准时退回保底 |
| `generate` | 参考组合为 Qwen2.5-0.5B-Instruct Q4_K_M 与 BGE-small-zh-v1.5 Q8_0 | 尝试生成，失败时再匹配预写台词，最后使用保底句 |

三档都可断网运行。默认 `auto` 根据已经接入的能力选档，单次调用只能降低上限。关键剧情适合指定台词 ID。图像和视频生成**默认关闭**。只有开发者显式配置适配器后才会提交任务，未配置时使用预置资源，发行包不附图像或视频生成模型。

Unity 与 C# 共用[托管 SDK](packages/com.lsm.gameai/README.md)。公开版 0.6.1 的 Windows 试玩面向 Godot。开发版 0.7 为 Unity 单独提供原生插件。其他引擎可按 [JSON 契约](docs/openapi.json)实现本地适配器，也可以接入可选的[开发机回环桥](src/LSM.GameAI.Bridge/)。同一个事件可跨语言保留 ID，分别翻译事实、标签、台词和保底句。

## 查看实测

### 0.6　110 条没参与调试的口语追问

![首轮同题比较。原版复核档命中 42 句，新版 79 句。无权重、检索和复核三档新版成绩相同](docs/figures/field-zh.svg)

| 首轮，复核配置 | 早期 0.6 逻辑 | 新版会话逻辑 |
| --- | ---: | ---: |
| 严格命中 | 42/110（38.2%） | 79/110（71.8%） |
| 95% Wilson 参考区间 | 29.6%–47.5% | 62.8%–79.4% |
| 中位耗时 | 0.107 ms | 0.163 ms |
| P95 / P99 | 13.484 / 15.953 ms | 0.421 / 0.451 ms |
| 错误具体提议 | 0 | 1 |
| 未确认就实际移动 | 0 | 0 |

**逐题比对后，40 句改对，3 句改错，两版都错的还有 28 句。** 新版中文 56/78，英文 23/32。48 条应有具体提议的请求只命中 29 条，另外 19 条没有给出目标。34 次插话都保留了原来的选择，答对其中 29 次。

第 67 句“我自己会生炉子，小时候家里就有一个”让小梅误提议生火，并丢掉待选的伞。没有实际点火。8 条撤销表达只识别出 5 条，另有 4 条正常请求被误取消。接到自己的游戏时，保留独立停止键，消耗物品和推进剧情前仍由玩家确认。

**这些数字怎么来的？** 独立 AI 智能体在看不到源码和旧题的情况下编写 112 句模拟玩家口语，去除两个重复项。先固定题目摘要、测试顺序和评分规则，再冻结代码。Godot 只接收语言、句子和布局。两套逻辑、三档配置分别复跑三轮，共 1,980 条记录。每组只用第一轮计准确率。重复测量中各组返回类别没有变化。样本集中在同一场景，区间用来提醒样本量有限，不能推算所有真实玩家的表现。

**计时覆盖输入提交到宿主给出决定，包含错答和异步等待。** 首次等待模型约 1.43 秒，另有约 167 毫秒预热，均与答复分开统计。三档新版都命中 79 句，这批题没有触发解码器。更快的 P95 来自会话处理逻辑。下面另列真正调用模型的时间。

[逐句原始结果](benchmarks/results/2026-12-13-field/trials.csv) · [原始 112 题](benchmarks/results/2026-12-13-field/original.json) · [锁定规则](benchmarks/field.lock.json) · [测试方法与限制](docs/SESSION.md) · [独立复算程序](benchmarks/field_audit.py)

### 0.6　问完早餐，还能继续选伞吗？

[插话与指代记录](benchmarks/TURNS.md)中，42 句开发样例首测命中 37 句，修改后同题命中 40 句。最初的“去不去？”会被误当作取消。修改后仍有两句本应保持安静，小梅却多说了句会等候。

另一组 32 句首次命中 **29/32**。漏掉的包括“选靠你那边的”、英语比较级 `nearer` 的问句和“明儿早吃点啥好”。扩充关系词和口语处理后，同题四线程复测 32/32。无模型路径在这组输入上命中 24/32。15 次插话中原提议均保留，没有未经确认的游戏效果。

Review 版只在少数间接说法上复核候选含义。四线程测试中，两个需要模型复核的回调在预填充后用了 26.9 和 26.2 毫秒，单线程下为 96.1 和 89.4 毫秒。单线程预填充本身用了 600.8 毫秒。每档只有两个慢路径样本，无法据此承诺所有问题的延迟。

### 0.6　KV 缓存与低算力回放

![二分类复核在缓存开关下的真实延迟](docs/figures/cache-zh.svg)

Qwen2.5-0.5B 复核间接指代时，用同一段任务说明比较两个候选含义。20 条输入，按关、开、开、关的顺序测试，每种设置 40 次。复用相同前缀的键值缓存后，中位耗时从 170.22 ms 降至 24.95 ms，首次填充仍需 170.92 ms。统计包含分词和 Godot 调用开销。缓存节省重复计算，无法纠正文意判断。

![一、二、四逻辑处理器下的预热和回调结果](docs/figures/budget-zh.svg)

Windows Job Object 同时限制可用处理器与 CPU 周期。单线程、双线程未预热时均为 30/32，预热后三档均为 32/32。这是对同一组已调试样例的复测。它不能模拟手机的内存带宽和长时间发热。[查看原始计时](benchmarks/results/2026-12-13-turns/budgets.json)

### 0.6　百人遇雨

![北湾雨市实机回放。100 名行人在四处屋檐间避雨，红伞由一名行人领取](benchmarks/results/2026-12-13-crowd/crowd.png)

| 百人输入方式 | 整批脚本耗时 P95 | P99 | 每批最忙一步 P95 |
| --- | ---: | ---: | ---: |
| 一条降雨广播，逐人感知 | 0.175 毫秒 | 0.186 毫秒 | 0.175 毫秒 |
| 100 条独立定向事件 | 0.306 毫秒 | 0.315 毫秒 | 0.306 毫秒 |
| 100 条事件分四批 | 0.380 毫秒 | 0.436 毫秒 | 0.105 毫秒 |

每种方式记录 100 次启动。计时从构造非文本事件到感知、行为选择、目标争用和第一步移动。分批总耗时不含步间等待。完整回放中，88 人到达屋檐，12 人撑伞。同步输入时有 31 人让位，备用伞只交付一次。

另一次 1000 × 600 的 OpenGL 回放记录 240 帧，帧率上限 60 FPS，实测平均 60.003 FPS，完整帧间隔 P95 为 **16.725 毫秒**。亚毫秒结果只覆盖本机上述脚本工作。行人沿直线前进，允许途中交叉。此处没有文本推理、动态避碰、导航网格或骨骼动画。[操作、数据与限制](docs/CROWD.md) · [原始时序](benchmarks/results/2026-12-13-crowd/crowd.jsonl)

### 0.5　同题进步了，换一组说法呢？

![0.5 雨夜小屋语言测试，启用本地检索后初测 19/32，同题回归 31/32，第二组 28/32](docs/figures/room-zh.svg)

第二组中，玩家说“我打算去门口透透气”或“I plan to get the red umbrella”，小梅却提出了具体行动。16 条本应不提议的输入里误提议 2 次，另有 2 条请求漏识别。BGE 被调用 3 次，均未达到候选阈值。**这组的 28 次命中来自规则。**

另外 24 个任务与状态组合逐一核对了背包、炉火和位置。12 次成功，8 次在出发前被阻止，4 次在途中受阻。[实测和错例](benchmarks/CABIN.md) · [小屋画面](docs/rain-house-zh.png) · [21 步回放](examples/cabin/replay.json)

### 0.4　给模型多一点时间，能否减少漏答？

![0.4 北湾渡口四个编码器分别拟合，16 毫秒与 250 毫秒预算下的命中数](docs/figures/transfer-zh.svg)

四个编码器分别用同一套配方训练新分类头，再做 72 条带路指令和 32 条问答。Qwen3 在 16 毫秒预算下没有完成一次 Fast 推理，40 次命中全是正确保底。预算放宽到 250 毫秒后命中 93/104。其他三组的命中总数没有增加。

另一场双编码器对照中，Fast 带路命中 67/72，漏掉 5 次，没有提议错误移动。要求双模型一致时漏掉 22 次，复核纠回其中 16 次。问答复核纠正了 5 次，也改错了 2 次。[测试条件和逐条记录](benchmarks/SPECIALISTS.md) · [CPU 配额与 CUDA 训练](benchmarks/RESOURCES.md)

### 0.3　首次准备和回答一句话，各要等多久？

![0.3 Windows 历史数据，语义版首次准备 90 毫秒、中文船费回答 7 毫秒，生成版分别为 1393.5 和 179 毫秒](docs/figures/latency-zh.svg)

每档取 12 次首次准备和 24 次中文船费问答的中位数。首次准备从场景启动后计时。图中使用的是 **0.3 Windows 包**，不能拿来估算当前 Review 的复核耗时。

当时，同一个向量模型能答对船费，却可能把“别带我去码头”理解成“去码头”。加入停步词后，16 条已知发版检查通过。另写的 30 条里命中 23 条，6 次漏走，1 次误走。问旅馆由谁经营，小林却去了客栈。[历史原始记录](benchmarks/README.md) · [替换成自己的口令复测](docs/COMMAND-CHECKS.md) · [渡口实机动图](docs/north-bay-ferry.gif)

## 在自己的机器上复核

在仓库根目录使用 Python 3.11 或更新版本运行。`--check` 根据已有记录核对数据和图表，不会启动模型。

```powershell
python benchmarks/field.py --check
python benchmarks/field_audit.py --check
python benchmarks/field_chart.py --check
python benchmarks/runtime_figures.py --check
python benchmarks/turns.py --check
python benchmarks/crowd.py --check
python benchmarks/overview.py --check
python benchmarks/compare.py --check
python benchmarks/resource_report.py --check
```

要重新运行百人场景，把 `$engine` 设为本机 Godot 4.8 控制台程序路径，并指定一个尚未创建的输出目录。

```powershell
python benchmarks/crowd.py --engine $engine --test
python benchmarks/crowd.py --engine $engine --out .artifacts/my-crowd-run
python benchmarks/crowd.py --check .artifacts/my-crowd-run
```

想重跑语言复核，请按[模型与运行时要求](benchmarks/TURNS.md)准备带解码器的本地工程。Fitted Kit 没有这份解码器。历史版本的完整重测应配套使用当时的源码、模型和配置。

本机百人数据来自 Windows 11 x64、Ryzen 9 9950X3D2、RTX 5090 和 Godot 4.8。玩家包的语言推理使用 CPU。Unity 托管测试与编辑器内实玩分开验收。手机、主机、重负载关卡和持续发热下的表现尚需真机验证。[逐项能力与边界](docs/FEATURE-AUDIT.md) · [验收记录](docs/VERIFICATION.md)

## 文档与反馈

| 想做什么 | 入口 |
| --- | --- |
| 按自己的例句训练、调预算 | [场景特化](docs/SPECIALIZATION.md) · [模型选型](docs/MODELS.md) · [智能体接入说明](skills/gamecue-integrate/SKILL.md) |
| 接入其他引擎或工具 | [API](docs/API.md) · [开发接入](docs/INTEGRATION.md) · [Python 示例](examples/python/game_ai.py) · [命令行](TOOLS.md) |
| 规划离线游戏功能 | [72 项端侧用途](docs/ON-DEVICE.md) · [相关项目](docs/ALTERNATIVES.md) · [调研](docs/RESEARCH.md) · [路线与取舍](docs/INTERACTION-ROADMAP.md) |
| 查找问题或参与开发 | [常见问题](SUPPORT.md) · [已有问题](https://github.com/ehu66666y/gamecue-ai/issues) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md) |
| [报告故障](https://github.com/ehu66666y/gamecue-ai/issues/new?template=01-bug.yml) | 请附版本、复现步骤、实际回答和预期行为 |
| [运行或接入求助](https://github.com/ehu66666y/gamecue-ai/issues/new?template=02-integration.yml) | 请附平台、引擎版本和卡住的步骤 |
| [提出功能建议](https://github.com/ehu66666y/gamecue-ai/issues/new?template=03-feature.yml) | 请描述具体游戏场景和希望角色怎样回应 |

安全问题请通过[私密漏洞报告](https://github.com/ehu66666y/gamecue-ai/security/advisories/new)提交。公开日志前请移除令牌、私人路径和玩家原话。

## 致谢与许可

作者为 **[LSM](https://github.com/ehu66666y)**。开发时使用 AI 辅助优化测试流程、设计回归用例、绘制宣传插画，并协助编写场景绘图代码、部分功能代码、示例对白和文档。Godot 商店截图均来自实际运行的示例。[查看 AI 使用说明和自动回放脚本](AUTHORS.md#ai-使用说明)。

感谢 Godot、llama.cpp、PyTorch、BGE 和 Qwen 等开源项目。

版权所有 © 2026 LSM。自 0.2.1 起，GameCue AI 的原创代码、示例和文档采用 [Apache-2.0](LICENSE) 许可，可用于收费和闭源游戏，也可修改、再分发。发行时附许可原文，保留 [NOTICE](NOTICE) 中适用的署名，并标明修改过的文件。第三方模型、运行库和引擎组件沿用各自的许可。[发行核对表](docs/LICENSE-GUIDE.md) · [安全说明](SECURITY.md)
